<?php
declare(strict_types=1);

function contact_settings(string $publicRoot): array {
    $privateRoot = dirname($publicRoot);
    $passwordFile = $privateRoot . '/contacto-password.txt';
    $password = getenv('CONTACT_SMTP_PASSWORD') ?: '';
    if ($password === '' && is_file($passwordFile) && is_readable($passwordFile)) {
        $password = rtrim((string) file_get_contents($passwordFile), "\r\n");
    }
    $smtp = $password !== '';
    $value = static function(string $key, string $default): string {
        $env = getenv($key);
        return $env === false ? $default : $env;
    };
    $settings = [
        'enabled' => $value('CONTACT_ENABLED', $smtp ? '1' : '0') === '1',
        'to' => $value('CONTACT_TO', 'contacto@ministeriolaverdadosharalibres.com'),
        'from' => $value('CONTACT_FROM', 'contacto@ministeriolaverdadosharalibres.com'),
        'origin' => rtrim($value('CONTACT_ORIGIN', 'https://ministeriolaverdadosharalibres.com'), '/'),
        'directory' => $value('CONTACT_RATE_DIR', $privateRoot . '/contacto-private'),
        'secret' => $value('CONTACT_RATE_SECRET', ''),
        'smtp' => $smtp, 'password' => $password,
    ];
    if (!$settings['enabled']) return $settings;
    $directory = $settings['directory'];
    if (!is_dir($directory) && !mkdir($directory, 0700, true)) throw new RuntimeException('Private storage unavailable');
    $directory = realpath($directory);
    $root = realpath($publicRoot);
    // Verificar la ruta resuelta antes de escribir secretos (incluidos enlaces simbólicos).
    if (!$directory || !$root || $directory === $root || str_starts_with($directory, $root . DIRECTORY_SEPARATOR)) {
        throw new RuntimeException('Private storage must be outside public root');
    }
    $settings['directory'] = $directory;
    if ($settings['secret'] === '') {
        $file = fopen($directory . '/secret.key', 'c+');
        if (!$file) throw new RuntimeException('Private key unavailable');
        try {
            if (!flock($file, LOCK_EX)) throw new RuntimeException('Private key lock unavailable');
            $secret = stream_get_contents($file);
            if ($secret === '') {
                $secret = bin2hex(random_bytes(32));
                if (fwrite($file, $secret) !== strlen($secret) || !fflush($file)) throw new RuntimeException('Private key write failed');
                chmod($directory . '/secret.key', 0600);
            }
            if (strlen($secret) < 32) throw new RuntimeException('Invalid private key');
            $settings['secret'] = $secret;
        } finally { flock($file, LOCK_UN); fclose($file); }
    }
    return $settings;
}
