<?php
declare(strict_types=1);
// Biblioteca exclusiva de la tarea programada; no expone operaciones por HTTP.
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
const PREACHING_CHANNEL = 'UCKsU3U9cozUSRlZLLAS9iTA';
const PREACHING_FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id=' . PREACHING_CHANNEL;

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
            $videos[$id] = ['id' => $id, 'title' => $title, 'published' => $date->format(DATE_ATOM)];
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
