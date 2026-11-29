<?php
declare(strict_types=1);
require dirname(__DIR__) . '/server/contact-lib.php';
function check(bool $condition, string $message): void {
    if (!$condition) throw new RuntimeException($message);
}
$options = json_decode(file_get_contents(dirname(__DIR__) . '/content/contacto-fe.json'), true);
$doctrine = json_decode(file_get_contents(dirname(__DIR__) . '/content/declaracion-fe.json'), true);
$input = ['name' => 'Prueba', 'email' => 'prueba@example.test', 'phone' => '', 'comments' => '', 'preference' => 0, 'reasons' => [0, 2], 'articles' => [1, 24], 'consent' => true];
[$data, $errors] = contact_validate($input, $options, $doctrine);
check(!$errors, 'Debe admitir una solicitud sin comentarios ni teléfono.');
check(str_contains(contact_body($data, $options, $doctrine), '24. Los cielos nuevos y la tierra nueva'), 'Título exacto.');
check(str_contains(contact_body($data, $options, $doctrine), 'Sin comentarios'), 'Comentarios opcionales.');
foreach ([['email', "x@example.test\r\nBcc: x@example.test"], ['name', ''], ['comments', str_repeat('a', 5001)], ['reasons', [99]], ['reasons', []], ['articles', [25]], ['articles', [1, 1]], ['consent', false], ['preference', 3], ['phone', '+12']] as [$field, $value]) {
    $invalid = array_replace($input, [$field => $value]);
    check(isset(contact_validate($invalid, $options, $doctrine)[1][$field]), "Debe rechazar $field");
}
check(isset(contact_validate(array_replace($input, ['preference' => 1]), $options, $doctrine)[1]['phone']), 'WhatsApp exige teléfono.');
check(!contact_validate(array_replace($input, ['preference' => 2]), $options, $doctrine)[1], 'Cualquiera admite solo correo.');
check(contact_validate(array_replace($input, ['reasons' => [6]]), $options, $doctrine)[0]['articles'] === [], 'Ignorar artículos residuales.');
$sent = 0;
$config = ['to' => 'ministerio@example.test', 'from' => 'sitio@example.test'];
$transport = function($to, $subject, $body, $headers) use (&$sent): bool {
    $sent++;
    check($headers['From'] === 'sitio@example.test', 'Remitente autorizado.');
    check($headers['Reply-To'] === 'prueba@example.test', 'Reply-To del visitante.');
    check(str_contains(base64_decode($body), 'Sin comentarios'), 'Cuerpo UTF-8.');
    return true;
};
check(contact_send($data, $options, $doctrine, $config, $transport), 'Aceptación simulada.');
check($sent === 1, 'Un solo envío.');
check(!contact_send($data, $options, $doctrine, $config, fn() => false), 'Fallo del proveedor no es éxito.');
$directory = sys_get_temp_dir() . '/faith-test-' . bin2hex(random_bytes(8));
mkdir($directory, 0700);
try {
    for ($i = 0; $i < 5; $i++) check(contact_rate_limit($directory, '127.0.0.1', 'test-secret', 1000), 'Permitir cinco intentos.');
    check(!contact_rate_limit($directory, '127.0.0.1', 'test-secret', 1001), 'Bloquear el sexto intento.');
    check(contact_rate_limit($directory, '127.0.0.1', 'test-secret', 1901), 'Vencimiento del límite.');
    check(!str_contains(file_get_contents($directory . '/contact-rate.json'), '127.0.0.1'), 'No guardar IP en claro.');
} finally {
    unlink($directory . '/contact-rate.json');
    rmdir($directory);
}
echo "OK: validación servidor, contenido del correo, transporte simulado, fallos y límite de frecuencia. Sin correos reales.\n";
