<?php
declare(strict_types=1);
require __DIR__ . '/contact-lib.php';
require __DIR__ . '/contact-config.php';
require __DIR__ . '/contact-smtp.php';
ini_set('display_errors', '0');
header('Content-Type: application/json; charset=UTF-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

function respond(int $status, array $body): never {
    http_response_code($status);
    echo json_encode($body, JSON_UNESCAPED_UNICODE);
    exit;
}
$unavailable = 'El envío está temporalmente indisponible o pendiente de configuración. Inténtalo más adelante.';
try {
    $method = $_SERVER['REQUEST_METHOD'] ?? '';
    if (!in_array($method, ['GET', 'POST'], true)) { header('Allow: GET, POST'); respond(405, ['message' => 'Método no permitido.']); }
    $publicRoot = realpath(dirname(__DIR__));
    $settings = contact_settings($publicRoot);
    $config = ['to' => $settings['to'], 'from' => $settings['from']];
    $directory = realpath($settings['directory']);
    $secret = $settings['secret'];
    $origin = $settings['origin'];
    $validEmails = true;
    foreach ($config as $email) if (!filter_var($email, FILTER_VALIDATE_EMAIL) || preg_match('/[\r\n]/', $email)) $validEmails = false;
    $ready = $settings['enabled'] && $validEmails && ($settings['smtp'] ? extension_loaded('openssl') : function_exists('mail'))
        && strlen($secret) >= 32 && $directory && is_writable($directory)
        && $directory !== $publicRoot && !str_starts_with($directory, $publicRoot . DIRECTORY_SEPARATOR)
        && preg_match('~^https://[a-zA-Z0-9.-]+(?::[0-9]+)?$~D', $origin);
    if (!$ready) respond(503, ['available' => false, 'message' => $unavailable]);
    if (isset($_SERVER['HTTP_ORIGIN']) && $_SERVER['HTTP_ORIGIN'] !== $origin) respond(403, ['message' => 'Origen no autorizado.']);
    if (($_SERVER['HTTP_SEC_FETCH_SITE'] ?? '') === 'cross-site') respond(403, ['message' => 'Origen no autorizado.']);
    if (($_SERVER['CONTENT_LENGTH'] ?? 0) > 40000) respond(413, ['message' => 'La solicitud supera el tamaño permitido.']);
    // Solo datos técnicos en sesión. Nunca se almacenan nombres, correos ni comentarios.
    session_name('faith_contact');
    session_start(['cookie_httponly' => true, 'cookie_secure' => true, 'cookie_samesite' => 'Strict', 'cookie_lifetime' => 0, 'use_strict_mode' => true]);
    if (!isset($_SESSION['token'])) $_SESSION['token'] = bin2hex(random_bytes(32));
    if ($method === 'GET') respond(200, ['available' => true, 'token' => $_SESSION['token']]);
    if (strtolower(trim(explode(';', $_SERVER['CONTENT_TYPE'] ?? '')[0])) !== 'application/json') respond(415, ['message' => 'Formato no admitido.']);
    $raw = file_get_contents('php://input', false, null, 0, 40001);
    if (strlen($raw) > 40000) respond(413, ['message' => 'La solicitud supera el tamaño permitido.']);
    try { $input = json_decode($raw, true, 64, JSON_THROW_ON_ERROR); }
    catch (JsonException $e) { respond(400, ['message' => 'Solicitud no válida.']); }
    if (!is_array($input)) respond(400, ['message' => 'Solicitud no válida.']);
    if (!is_string($input['token'] ?? null) || !hash_equals($_SESSION['token'], $input['token'])) respond(403, ['message' => 'La sesión venció. Reintenta el envío.']);
    if (!contact_rate_limit($directory, $_SERVER['REMOTE_ADDR'] ?? 'unknown', $secret, time())) { header('Retry-After: 900'); respond(429, ['message' => 'Se alcanzó el límite de intentos. Espera 15 minutos antes de reintentar.']); }
    if (($input['website'] ?? '') !== '') respond(422, ['message' => 'No se pudo validar la solicitud.']);
    $options = json_decode(file_get_contents(__DIR__ . '/options.json'), true, 512, JSON_THROW_ON_ERROR);
    $doctrine = json_decode(file_get_contents(__DIR__ . '/doctrine.json'), true, 512, JSON_THROW_ON_ERROR);
    [$data, $errors] = contact_validate($input, $options, $doctrine);
    if ($errors) respond(422, ['message' => 'Revisa los campos indicados.', 'errors' => $errors]);
    $fingerprint = hash_hmac('sha256', json_encode($data), $secret);
    if (($_SESSION['accepted_hash'] ?? '') === $fingerprint && ($_SESSION['accepted_at'] ?? 0) > time() - 900) respond(200, ['accepted' => true]);
    $accepted = $settings['smtp'] ? contact_smtp_send($data, $options, $doctrine, $settings) : contact_send($data, $options, $doctrine, $config, 'mail');
    if (!$accepted) respond(502, ['message' => 'El servicio de correo no aceptó la solicitud. Tus datos se conservan; puedes reintentar.']);
    $_SESSION['accepted_hash'] = $fingerprint;
    $_SESSION['accepted_at'] = time();
    respond(200, ['accepted' => true]);
} catch (Throwable $e) {
    // No imprimir excepciones ni datos del visitante en respuestas o logs.
    respond(503, ['available' => false, 'message' => $unavailable]);
}
