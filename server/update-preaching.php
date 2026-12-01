<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
require __DIR__ . '/preaching-lib.php';
try {
    $result = preaching_update(__DIR__ . '/preaching-feed.json', 'preaching_download');
    echo $result['updated_at'] . ' OK: 5 predicaciones actualizadas.' . PHP_EOL;
} catch (Throwable $error) {
    fwrite(STDERR, 'ERROR: ' . $error->getMessage() . PHP_EOL);
    exit(1);
}
