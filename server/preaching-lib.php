<?php
declare(strict_types=1);
// Biblioteca exclusiva de la tarea programada; no expone operaciones por HTTP.
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
const PREACHING_CHANNEL = 'UCKsU3U9cozUSRlZLLAS9iTA';
const PREACHING_FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id=' . PREACHING_CHANNEL;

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

function preaching_parse(string $xml): array {
    if (strlen($xml) > 2097152 || stripos($xml, '<!DOCTYPE') !== false || stripos($xml, '<!ENTITY') !== false) {
        throw new RuntimeException('Feed demasiado grande o XML no permitido.');
    }
    $before = libxml_use_internal_errors(true);
    try {
        $feed = simplexml_load_string($xml, SimpleXMLElement::class, LIBXML_NONET);
        if ($feed === false) { throw new RuntimeException('YouTube devolvió XML inválido.'); }
        $atom = $feed->children('http://www.w3.org/2005/Atom');
        if ((string)$atom->author->uri !== 'https://www.youtube.com/channel/' . PREACHING_CHANNEL) {
            throw new RuntimeException('El feed no corresponde al canal configurado.');
        }
        $videos = [];
        foreach ($atom->entry as $entry) {
            $yt = $entry->children('http://www.youtube.com/xml/schemas/2015');
            $id = (string)$yt->videoId;
            $title = trim((string)$entry->title);
            $published = (string)$entry->published;
            if ((string)$yt->channelId !== PREACHING_CHANNEL || !preg_match('/^[A-Za-z0-9_-]{11}$/D', $id) || $title === '' || !preg_match('/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$/D', $published)) {
                throw new RuntimeException('Entrada del feed incompleta o inválida.');
            }
            $date = new DateTimeImmutable($published);
            if ($date->getTimestamp() > time()) { continue; }
            $media = $entry->children('http://search.yahoo.com/mrss/');
            $videos[$id] = ['id' => $id, 'title' => $title, 'published' => $date->format(DATE_ATOM),
                'summary' => preaching_summary($id, $title, (string)$media->group->description)];
        }
        usort($videos, fn(array $a, array $b): int => strtotime($b['published']) <=> strtotime($a['published']) ?: strcmp($a['id'], $b['id']));
        if (count($videos) < 5) { throw new RuntimeException('Feed incompleto: se conserva la última lista válida.'); }
        return array_slice($videos, 0, 5);
    } finally {
        libxml_clear_errors();
        libxml_use_internal_errors($before);
    }
}

function preaching_download(): string {
    if (!function_exists('curl_init')) { throw new RuntimeException('Active la extensión PHP cURL.'); }
    $curl = curl_init(PREACHING_FEED);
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

function preaching_update(string $destination, callable $download): array {
    $lock = fopen($destination . '.lock', 'c');
    if (!$lock) { throw new RuntimeException('No se pudo abrir el bloqueo de actualización.'); }
    $temporary = null;
    try {
        if (!flock($lock, LOCK_EX | LOCK_NB)) { throw new RuntimeException('Ya hay una actualización en curso.'); }
        $result = ['channel_id' => PREACHING_CHANNEL, 'updated_at' => gmdate(DATE_ATOM), 'videos' => preaching_parse($download())];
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
