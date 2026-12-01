<?php
declare(strict_types=1);
require __DIR__ . '/../server/preaching-lib.php';
function check(bool $condition, string $message): void { if (!$condition) { throw new RuntimeException($message); } }
function feed(string $channel, int $count = 7): string {
    $prefix = $channel === 'UCKsU3U9cozUSRlZLLAS9iTA' ? 'video00000' : 'caleb00000';
    $xml = '<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/"><author><uri>https://www.youtube.com/channel/' . $channel . '</uri></author>';
    for ($i = 1; $i <= $count; $i++) {
        $xml .= '<entry><yt:videoId>' . $prefix . $i . '</yt:videoId><yt:channelId>' . $channel . '</yt:channelId><title>Mensaje &amp; reflexión ' . $i . '</title><published>2025-01-0' . $i . 'T12:00:00Z</published><media:group><media:description>Leemos Juan 3:16 para compartir la esperanza del evangelio.</media:description></media:group></entry>';
    }
    return $xml . '</feed>';
}
$channels = require __DIR__ . '/../server/preaching-channels.php';
check(preaching_summary('nuevo000001', 'La fe', "BÚSQUENOS EN FACEBOOK:\nhttps://example.test\nMI WHATSAPP: +56 9 1234 5678") === 'Tema del mensaje: La fe', 'No debe resumir contactos.');
check(str_contains(preaching_summary('pxPhBuznvrY', 'Título', ''), 'conciencia'), 'Conservar texto editorial.');
check(preg_match('/^.{1,241}$/us', preaching_excerpt(str_repeat('Reflexión bíblica. ', 100))) === 1, 'Resumen breve y Unicode.');
check(preaching_references('Juan 3:16; 2 Reyes 5:2-4 y Hebreos 12:14') === ['Juan 3:16', '2 Reyes 5:2-4', 'Hebreos 12:14'], 'Extraer referencias explícitas.');
check(preaching_references('La santidad y el cielo') === [], 'No inventar citas a partir del tema.');
$parsed = preaching_parse(feed($channels[0]), $channels[0]);
check(count($parsed) === 3 && $parsed[0]['id'] === 'video000007', 'Tres recientes por canal.');
check($parsed[0]['references'][0]['reference'] === 'Juan 3:16', 'Cita del feed.');
$analysis = ['accessible' => true, 'summary' => 'Resumen basado en el contenido escuchado.', 'references' => [['reference' => 'Juan 3:16', 'seconds' => 75, 'evidence' => 'Leemos Juan tres dieciséis.']]];
$request = preaching_gemini_request('abcdefghijk', 'gemini-3.5-flash-lite');
check($request['input'][0]['uri'] === 'https://www.youtube.com/watch?v=abcdefghijk', 'Video enviado como video, no enlace de texto.');
check(preaching_gemini_decode(json_encode(['output_text' => json_encode($analysis)])) === $analysis, 'Decodificar respuesta directa.');
check(preaching_gemini_decode(json_encode(['steps' => [['type' => 'model_output', 'content' => [['type' => 'text', 'text' => json_encode($analysis)]]]]])) === $analysis, 'Decodificar respuesta REST.');
foreach ([['accessible' => false, 'summary' => '', 'references' => []], array_replace($analysis, ['references' => [['reference' => 'pasaje inventado', 'seconds' => 1, 'evidence' => 'x']]])] as $invalid) {
    $failed = false; try { preaching_validate_analysis($invalid); } catch (Throwable $e) { $failed = true; }
    check($failed, 'Rechazar análisis sin acceso o referencia inválida.');
}
$directory = sys_get_temp_dir() . '/preaching-test-' . bin2hex(random_bytes(6)); mkdir($directory);
$destination = $directory . '/feed.json';
try {
    $first = preaching_update($destination, fn($channel) => feed($channel, 6));
    check(count($first['videos']) === 6, 'Seis videos.');
    check(array_values(array_count_values(array_column($first['videos'], 'channel_id'))) === [3, 3], 'Tres de cada canal.');
    $next = preaching_update($destination, fn($channel) => feed($channel, 7));
    check(in_array('video000007', array_column($next['videos'], 'id'), true), 'Entra video nuevo.');
    check(!in_array('video000004', array_column($next['videos'], 'id'), true), 'Sale antiguo por canal.');
    $valid = file_get_contents($destination);
    foreach ([fn($channel) => 'error HTML', fn($channel) => feed($channel, 2), fn($channel) => feed('UCotrocanal'), fn($channel) => '<!DOCTYPE feed [<!ENTITY test SYSTEM "file:///etc/passwd">]>' . feed($channel), fn($channel) => $channel === $channels[1] ? 'fallo segundo canal' : feed($channel)] as $download) {
        $failed = false; try { preaching_update($destination, $download); } catch (Throwable $e) { $failed = true; }
        check($failed && file_get_contents($destination) === $valid, 'Fallo de cualquier canal conserva catálogo completo.');
    }
    $calls = 0;
    $analyze = function ($video) use (&$calls, $analysis) { $calls++; return $analysis; };
    $enriched = preaching_update($destination, fn($channel) => feed($channel), $analyze);
    check($calls === 2, 'Límite dos análisis por ejecución.');
    check(count(array_filter($enriched['videos'], fn($v) => $v['analysis_status'] === 'complete')) === 2, 'Análisis incorporado.');
    preaching_update($destination, fn($channel) => feed($channel), $analyze);
    preaching_update($destination, fn($channel) => feed($channel), $analyze);
    preaching_update($destination, fn($channel) => feed($channel), $analyze);
    check($calls === 6, 'No volver a analizar videos completados.');
    // Probar fallo de IA por separado: el catálogo sigue publicado con cita pendiente.
    unlink($destination);
    $failCalls = 0;
    $unavailable = function ($video) use (&$failCalls) { $failCalls++; throw new RuntimeException('Proveedor caído'); };
    $pending = preaching_update($destination, fn($channel) => feed($channel), $unavailable);
    check(count($pending['videos']) === 6 && $failCalls === 2, 'Error de IA no oculta videos.');
    preaching_update($destination, fn($channel) => feed($channel), $unavailable);
    preaching_update($destination, fn($channel) => feed($channel), $unavailable);
    preaching_update($destination, fn($channel) => feed($channel), $unavailable);
    check($failCalls === 6, 'Reintento de errores diferido 24 horas.');
    $lock = fopen($destination . '.lock', 'c'); flock($lock, LOCK_EX);
    $failed = false; try { preaching_update($destination, fn($channel) => feed($channel)); } catch (Throwable $e) { $failed = true; }
    flock($lock, LOCK_UN); fclose($lock); check($failed, 'Bloqueo concurrente.');
    echo "OK: seis videos, tres por canal, rotación, errores, citas, Gemini simulado, caché y reintentos limitados.\n";
} finally { foreach (glob($directory . '/*') as $file) { unlink($file); } rmdir($directory); }
