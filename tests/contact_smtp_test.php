<?php
declare(strict_types=1);
require __DIR__ . '/contact_test.php';
require dirname(__DIR__) . '/server/contact-config.php';
require dirname(__DIR__) . '/server/contact-smtp.php';

// Solo configuración y transporte en memoria; nunca conecta ni envía correo real.
class MemorySMTP extends \PHPMailer\PHPMailer\SMTP {
    public bool $open = false;
    public bool $reject = false;
    public string $message = '';
    public function connect($host, $port = null, $timeout = 30, $options = []) {
        check($host === 'ssl://smtp.hostinger.com' && $port === 465, 'SMTP debe usar TLS implícito y puerto 465.');
        $this->open = true; return true;
    }
    public function connected() { return $this->open; }
    public function hello($host = '') { return true; }
    public function authenticate($username, $password, $authtype = null, $OAuth = null) {
        check($username === 'contacto@ministeriolaverdadosharalibres.com', 'Usuario oficial.');
        check($password === 'test-only-password', 'Contraseña privada sin modificaciones.');
        return !$this->reject;
    }
    public function mail($from) { check($from === 'contacto@ministeriolaverdadosharalibres.com', 'Remitente oficial.'); return true; }
    public function recipient($address, $dsn = '') { check($address === 'contacto@ministeriolaverdadosharalibres.com', 'Destinatario oficial.'); return true; }
    public function data($msg_data) { $this->message = $msg_data; return true; }
    public function quit($close_on_error = true) { $this->open = false; return true; }
    public function close() { $this->open = false; }
}

$base = sys_get_temp_dir() . '/contact-test-' . bin2hex(random_bytes(6));
mkdir($base); mkdir($base . '/public_html');
try {
    $settings = contact_settings($base . '/public_html');
    check(!$settings['enabled'], 'Sin contraseña debe permanecer desactivado.');
    file_put_contents($base . '/contacto-password.txt', "test-only-password\r\n");
    $settings = contact_settings($base . '/public_html');
    check($settings['enabled'] && $settings['smtp'], 'Activación SMTP por archivo privado.');
    check(strlen($settings['secret']) === 64, 'Clave aleatoria generada.');
    check(contact_settings($base . '/public_html')['secret'] === $settings['secret'], 'Clave estable entre solicitudes.');
    check(!file_exists($base . '/public_html/contacto-private'), 'Nada privado dentro del sitio.');
    [$data, $errors] = contact_validate($input, $options, $doctrine);
    $mail = contact_smtp_message($data, $options, $doctrine, $settings);
    $smtp = new MemorySMTP(); $mail->setSMTPInstance($smtp);
    check($mail->send(), 'Aceptación SMTP simulada.');
    check(str_contains($smtp->message, 'Reply-To: prueba@example.test'), 'Respuesta al visitante.');
    check(str_contains($smtp->message, 'Content-Type: text/plain; charset=UTF-8'), 'Correo de texto UTF-8.');
    check(!str_contains($smtp->message, 'test-only-password'), 'No filtrar contraseña al correo.');
    $smtp->reject = true;
    try { $mail->send(); throw new RuntimeException('No rechazó credenciales erróneas.'); }
    catch (\PHPMailer\PHPMailer\Exception $e) { /* esperado */ }
    putenv('CONTACT_ENABLED=0');
    check(!contact_settings($base . '/public_html')['enabled'], 'Permitir desactivación explícita.');
    putenv('CONTACT_ENABLED');
    putenv('CONTACT_RATE_DIR=' . $base . '/public_html');
    try { contact_settings($base . '/public_html'); throw new LogicException('Aceptó almacenamiento público.'); }
    catch (RuntimeException $e) { check(!($e instanceof LogicException), 'Rechazar directorio público.'); }
    putenv('CONTACT_RATE_DIR');
    echo "OK: SMTP autenticado/TLS, aceptación y rechazo simulados, Reply-To, configuración privada, clave persistente y desactivación. Sin correo real.\n";
} finally {
    foreach (['contacto-private/secret.key', 'contacto-password.txt'] as $file) if (is_file($base . '/' . $file)) unlink($base . '/' . $file);
    if (is_dir($base . '/contacto-private')) rmdir($base . '/contacto-private');
    rmdir($base . '/public_html'); rmdir($base);
}
