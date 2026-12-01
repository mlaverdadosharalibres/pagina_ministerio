<?php
declare(strict_types=1);
// Biblioteca exclusiva de la tarea programada; no expone operaciones por HTTP.
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
const PREACHING_PER_CHANNEL = 3;
require_once __DIR__ . '/preaching-gemini.php';

function preaching_excerpt(string $text, int $limit = 240): string {
    // PCRE trabaja en caracteres Unicode, sin exigir la extensión mbstring.
    $text = trim(preg_replace('/\s+/u', ' ', strip_tags($text)) ?? '');
    if (preg_match('/^(.{1,' . $limit . '})(?:\s|$)/us', $text, $match) && $match[1] !== $text) {
        return rtrim($match[1], ' .,;:') . '…';
    }
    if (preg_match('/^(.{' . $limit . '})./us', $text, $match)) { return $match[1] . '…'; }
    return $text;
}

function preaching_summary(string $id, string $title, string $description): string {
    static $editorial = null;
    if ($editorial === null) { $editorial = require __DIR__ . '/preaching-summaries.php'; }
    if (isset($editorial[$id])) { return preaching_excerpt($editorial[$id]); }
    $paragraphs = [];
    foreach (preg_split('/\R/u', strip_tags($description)) ?: [] as $line) {
        $line = trim($line);
        // Descarta promoción/contacto en vez de presentarlos como resumen del mensaje.
        if ($line === '' || preg_match('/https?:|www\.|@|#|\+?\d[\d\s()-]{6,}|facebook|instagram|whatsapp|tiktok|suscr[ií]b|s[uú]scr|s[ií]gu|b[uú]squen|donaci[oó]n|ofrenda|contact|llamad|redes sociales/iu', $line)) { continue; }
        if (!preg_match('/.{35}/us', $line)) { continue; }
        $paragraphs[] = $line;
    }
    $excerpt = preaching_excerpt(implode(' ', $paragraphs));
    return $excerpt !== '' ? $excerpt : preaching_excerpt('Tema del mensaje: ' . $title);
}

function preaching_references(string $text): array {
    $books = '(?:Génesis|Genesis|Éxodo|Exodo|Levítico|Levitico|Números|Numeros|Deuteronomio|Josué|Josue|Jueces|Rut|[12]\s*Samuel|[12]\s*Reyes|[12]\s*Crónicas|[12]\s*Cronicas|Esdras|Nehemías|Nehemias|Ester|Job|Salmos?|Proverbios|Eclesiastés|Eclesiastes|Cantares|Isaías|Isaias|Jeremías|Jeremias|Lamentaciones|Ezequiel|Daniel|Oseas|Joel|Amós|Amos|Abdías|Abdias|Jonás|Jonas|Miqueas|Nahúm|Nahum|Habacuc|Sofonías|Sofonias|Hageo|Zacarías|Zacarias|Malaquías|Malaquias|Mateo|Marcos|Lucas|(?:[123]\s*)?Juan|Hechos|Romanos|[12]\s*Corintios|Gálatas|Galatas|Efesios|Filipenses|Colosenses|[12]\s*Tesalonicenses|[12]\s*Timoteo|Tito|Filemón|Filemon|Hebreos|Santiago|[12]\s*Pedro|Judas|Apocalipsis)';
    preg_match_all('/(?<![\p{L}\d])' . $books . '\s+[1-9][0-9]{0,2}\s*:\s*[1-9][0-9]{0,2}(?:\s*[-–]\s*[1-9][0-9]{0,2})?(?![0-9])/iu', $text, $matches);
    return array_slice(array_values(array_unique($matches[0])), 0, 5);
}

function preaching_parse(string $xml, string $channel): array {
    if (strlen($xml) > 2097152 || stripos($xml, '<!DOCTYPE') !== false || stripos($xml, '<!ENTITY') !== false) {
        throw new RuntimeException('Feed demasiado grande o XML no permitido.');
    }
    $before = libxml_use_internal_errors(true);
    try {
        $feed = simplexml_load_string($xml, SimpleXMLElement::class, LIBXML_NONET);
        if ($feed === false) { throw new RuntimeException('YouTube devolvió XML inválido.'); }
        $atom = $feed->children('http://www.w3.org/2005/Atom');
        if ((string)$atom->author->uri !== 'https://www.youtube.com/channel/' . $channel) {
            throw new RuntimeException('El feed no corresponde al canal configurado.');
        }
        $videos = [];
        foreach ($atom->entry as $entry) {
            $yt = $entry->children('http://www.youtube.com/xml/schemas/2015');
            $id = (string)$yt->videoId;
            $title = trim((string)$entry->title);
            $published = (string)$entry->published;
            if ((string)$yt->channelId !== $channel || !preg_match('/^[A-Za-z0-9_-]{11}$/D', $id) || $title === '' || !preg_match('/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$/D', $published)) {
                throw new RuntimeException('Entrada del feed incompleta o inválida.');
            }
            $date = new DateTimeImmutable($published);
            if ($date->getTimestamp() > time()) { continue; }
            $media = $entry->children('http://search.yahoo.com/mrss/');
            $videos[$id] = ['id' => $id, 'title' => $title, 'published' => $date->format(DATE_ATOM),
                'summary' => preaching_summary($id, $title, (string)$media->group->description),
                'channel_id' => $channel, 'analysis_status' => 'pending',
                'references' => array_map(fn($ref) => ['reference' => $ref, 'source' => 'metadata'], preaching_references($title . '\n' . (string)$media->group->description))];
        }
        usort($videos, fn(array $a, array $b): int => strtotime($b['published']) <=> strtotime($a['published']) ?: strcmp($a['id'], $b['id']));
        if (count($videos) < PREACHING_PER_CHANNEL) { throw new RuntimeException('Feed incompleto: se conserva la última lista válida.'); }
        return array_slice($videos, 0, PREACHING_PER_CHANNEL);
    } finally {
        libxml_clear_errors();
        libxml_use_internal_errors($before);
    }
}

function preaching_download(string $channel): string {
    if (!preg_match('/^UC[A-Za-z0-9_-]{22}$/D', $channel)) { throw new RuntimeException('Canal inválido.'); }
    if (!function_exists('curl_init')) { throw new RuntimeException('Active la extensión PHP cURL.'); }
    $curl = curl_init('https://www.youtube.com/feeds/videos.xml?channel_id=' . $channel);
    $body = '';
    curl_setopt_array($curl, [CURLOPT_FOLLOWLOCATION => false, CURLOPT_CONNECTTIMEOUT => 10,
        CURLOPT_TIMEOUT => 30, CURLOPT_PROTOCOLS => CURLPROTO_HTTPS,
        CURLOPT_SSL_VERIFYPEER => true, CURLOPT_SSL_VERIFYHOST => 2,
        CURLOPT_USERAGENT => 'MinisterioPredicaciones/1.0',
        CURLOPT_WRITEFUNCTION => function ($handle, string $chunk) use (&$body): int {
            if (strlen($body) + strlen($chunk) > 2097152) { return 0; }
            $body .= $chunk;
            return strlen($chunk);
        }]);
    try {
        if (curl_exec($curl) === false || curl_getinfo($curl, CURLINFO_HTTP_CODE) !== 200) {
            throw new RuntimeException('No se pudo consultar YouTube. Se conserva la última lista válida.');
        }
        return $body;
    } finally { curl_close($curl); }
}

function preaching_update(string $destination, callable $download, ?callable $analyze = null): array {
    $lock = fopen($destination . '.lock', 'c');
    if (!$lock) { throw new RuntimeException('No se pudo abrir el bloqueo de actualización.'); }
    $temporary = null;
    try {
        if (!flock($lock, LOCK_EX | LOCK_NB)) { throw new RuntimeException('Ya hay una actualización en curso.'); }
        $channels = require __DIR__ . '/preaching-channels.php';
        if (!$channels || count($channels) !== count(array_unique($channels))) { throw new RuntimeException('Configuración de canales inválida.'); }
        $videos = [];
        foreach ($channels as $channel) {
            foreach (preaching_parse($download($channel), $channel) as $video) { $videos[$video['id']] = $video; }
        }
        if (count($videos) !== count($channels) * PREACHING_PER_CHANNEL) { throw new RuntimeException('Catálogo incompleto o videos duplicados entre canales.'); }
        $old = is_file($destination) ? json_decode(file_get_contents($destination), true) : [];
        $previous = array_column($old['videos'] ?? [], null, 'id');
        $attempts = 0;
        foreach ($videos as $id => &$video) {
            if (($previous[$id]['analysis_status'] ?? '') === 'complete') {
                $video['summary'] = $previous[$id]['summary'];
                $video['references'] = $previous[$id]['references'];
                $video['analysis_status'] = 'complete';
            } elseif ($analyze && $attempts < 2 && ($previous[$id]['analysis_attempts'] ?? 0) < 3 && ($previous[$id]['analysis_retry_after'] ?? 0) <= time()) {
                $attempts++;
                $video['analysis_attempts'] = ($previous[$id]['analysis_attempts'] ?? 0) + 1;
                try {
                    $analysis = preaching_validate_analysis($analyze($video));
                    $video['summary'] = $analysis['summary'];
                    $video['references'] = $analysis['references'];
                    $video['analysis_status'] = 'complete';
                } catch (Throwable $error) {
                    // No exponer respuestas del proveedor ni claves en el catálogo/log.
                    $video['analysis_status'] = 'pending';
                    $video['analysis_retry_after'] = time() + 86400;
                }
            } else {
                $video['analysis_attempts'] = $previous[$id]['analysis_attempts'] ?? 0;
                $video['analysis_retry_after'] = $previous[$id]['analysis_retry_after'] ?? 0;
            }
        }
        unset($video);
        $videos = array_values($videos);
        usort($videos, fn($a, $b) => strtotime($b['published']) <=> strtotime($a['published']) ?: strcmp($a['id'], $b['id']));
        $result = ['schema_version' => 2, 'channel_ids' => $channels, 'updated_at' => gmdate(DATE_ATOM), 'videos' => $videos];
        $json = json_encode($result, JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
        $temporary = tempnam(dirname($destination), '.preaching-');
        if ($temporary === false || file_put_contents($temporary, $json) !== strlen($json)) {
            throw new RuntimeException('No se pudo guardar la lista nueva.');
        }
        chmod($temporary, 0644);
        if (!rename($temporary, $destination)) { throw new RuntimeException('No se pudo reemplazar la lista.'); }
        $temporary = null;
        return $result;
    } finally {
        if ($temporary && is_file($temporary)) { unlink($temporary); }
        flock($lock, LOCK_UN);
        fclose($lock);
    }
}
