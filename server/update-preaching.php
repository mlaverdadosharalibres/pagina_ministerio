<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
require __DIR__ . '/preaching-lib.php';
try {
    $config = preaching_gemini_config();
    $analyze = $config ? fn($video) => preaching_gemini_analyze($video, $config) : null;
    $result = preaching_update(__DIR__ . '/preaching-feed.json', 'preaching_download', $analyze);
    $pending = count(array_filter($result['videos'], fn($v) => $v['analysis_status'] !== 'complete'));
    echo $result['updated_at'] . ' OK: ' . count($result['videos']) . ' predicaciones actualizadas. Análisis pendientes: ' . $pending . PHP_EOL;
    if (!$config) { echo 'Gemini no configurado; citas sin confirmar permanecen pendientes.' . PHP_EOL; }
} catch (Throwable $error) {
    fwrite(STDERR, 'ERROR: ' . $error->getMessage() . PHP_EOL);
    exit(1);
}
