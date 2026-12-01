<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
// Canales autorizados. Tres publicaciones recientes de cada uno.
return ['UCKsU3U9cozUSRlZLLAS9iTA', 'UCLa8RPIbmwT4-lixKiM3IQA'];
