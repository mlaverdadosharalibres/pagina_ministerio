<?php
declare(strict_types=1);
require __DIR__ . '/../server/preaching-lib.php';
function check(bool $condition, string $message): void { if (!$condition) { throw new RuntimeException($message); } }
function feed(int $count = 7): string {
    $xml = '<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><author><uri>https://www.youtube.com/channel/' . PREACHING_CHANNEL . '</uri></author>';
    for ($i = 1; $i <= $count; $i++) {
        $xml .= '<entry><yt:videoId>video00000' . $i . '</yt:videoId><yt:channelId>' . PREACHING_CHANNEL . '</yt:channelId><title>Mensaje &amp; reflexión ' . $i . '</title><published>2025-01-0' . $i . 'T12:00:00Z</published></entry>';
    }
    return $xml . '</feed>';
}
check(preaching_summary('nuevo000001', 'La fe', "BÚSQUENOS EN FACEBOOK:\nhttps://example.test\nMI WHATSAPP: +56 9 1234 5678") === 'Tema del mensaje: La fe', 'No debe resumir datos de contacto.');
check(preaching_summary('nuevo000001', 'La fe', "Un mensaje sobre la fe y la esperanza en tiempos difíciles.\nSuscríbete al canal") === 'Un mensaje sobre la fe y la esperanza en tiempos difíciles.', 'Debe extraer la descripción útil.');
check(str_contains(preaching_summary('pxPhBuznvrY', 'Título', ''), 'conciencia'), 'Debe conservar el texto editorial.');
check(preg_match('/^.{1,241}$/us', preaching_excerpt(str_repeat('Reflexión bíblica. ', 100))) === 1, 'El resumen debe ser breve y Unicode válido.');
check(preaching_excerpt('<b>La fe</b>') === 'La fe', 'No debe conservar etiquetas HTML.');
$media = str_replace('<feed xmlns=', '<feed xmlns:media="http://search.yahoo.com/mrss/" xmlns=', feed());
$media = str_replace('</entry>', '<media:group><media:description>Un mensaje sobre la fe y la esperanza en tiempos difíciles.</media:description></media:group></entry>', $media);
check(preaching_parse($media)[0]['summary'] === 'Un mensaje sobre la fe y la esperanza en tiempos difíciles.', 'Debe leer la descripción media del XML.');
$directory = sys_get_temp_dir() . '/preaching-test-' . bin2hex(random_bytes(6));
mkdir($directory);
$destination = $directory . '/feed.json';
try {
    $first = preaching_update($destination, fn() => feed(6));
    check($first['videos'][0]['summary'] === 'Tema del mensaje: Mensaje & reflexión 6', 'Debe incluir un resumen en el JSON.');
    check(count($first['videos']) === 5, 'Debe conservar cinco.');
    check($first['videos'][0]['id'] === 'video000006', 'Debe ordenar por fecha descendente.');
    $next = preaching_update($destination, fn() => feed(7));
    check($next['videos'][0]['id'] === 'video000007', 'Debe entrar el video nuevo.');
    check(!in_array('video000002', array_column($next['videos'], 'id'), true), 'Debe salir el más antiguo.');
    check(str_contains($next['videos'][0]['title'], '& reflexión'), 'Debe conservar Unicode.');
    $valid = file_get_contents($destination);
    $bad = [fn() => 'error HTML', fn() => feed(3), fn() => str_replace(PREACHING_CHANNEL, 'UCotrocanal', feed()),
        fn() => '<!DOCTYPE feed [<!ENTITY test SYSTEM "file:///etc/passwd">]>' . feed(),
        fn() => str_replace('video000007', 'video000006', feed(6)),
        function () { throw new RuntimeException('Timeout'); }];
    // Una respuesta con cuatro IDs únicos tampoco sustituye el catálogo.
    $bad[4] = fn() => str_replace('video000005', 'video000004', feed(5));
    foreach ($bad as $download) {
        $failed = false;
        try { preaching_update($destination, $download); } catch (Throwable $e) { $failed = true; }
        check($failed, 'Debe rechazar una respuesta inválida.');
        check(file_get_contents($destination) === $valid, 'Debe conservar la lista anterior.');
    }
    $lock = fopen($destination . '.lock', 'c'); flock($lock, LOCK_EX);
    $failed = false;
    try { preaching_update($destination, fn() => feed()); } catch (Throwable $e) { $failed = true; }
    flock($lock, LOCK_UN); fclose($lock);
    check($failed, 'No puede ejecutar dos actualizaciones concurrentes.');
    echo "OK: cinco videos, orden, rotación, Unicode, errores, deduplicación, canal, XML seguro y bloqueo.\n";
} finally {
    foreach (glob($directory . '/*') as $file) { unlink($file); }
    rmdir($directory);
}
