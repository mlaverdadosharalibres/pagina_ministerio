<?php
declare(strict_types=1);

function contact_validate(array $input, array $options, array $doctrine): array {
    $errors = [];
    $data = [];
    foreach (['name' => 150, 'email' => 254, 'phone' => 40, 'comments' => 5000, 'website' => 200] as $key => $limit) {
        $value = $input[$key] ?? '';
        if (!is_string($value) || !preg_match('//u', $value) || preg_match('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/', $value)) {
            $errors[$key] = 'El campo contiene un valor no válido.';
            $value = '';
        }
        $data[$key] = trim($value);
        if (preg_match_all('/./us', $data[$key]) > $limit) $errors[$key] = "Máximo $limit caracteres.";
    }
    if ($data['name'] === '') $errors['name'] = 'Ingresa tu nombre y apellido.';
    if (!filter_var($data['email'], FILTER_VALIDATE_EMAIL) || preg_match('/[\r\n]/', $data['email'])) $errors['email'] = 'Ingresa un correo electrónico válido.';
    $data['preference'] = $input['preference'] ?? null;
    if (!is_int($data['preference']) || !array_key_exists($data['preference'], $options['preferences'])) $errors['preference'] = 'Selecciona un medio de contacto válido.';
    if ($data['preference'] === 1 && $data['phone'] === '') $errors['phone'] = 'Para recibir una respuesta por WhatsApp, debes ingresar tu número de teléfono.';
    if ($data['phone'] !== '' && (!preg_match('/^\+?[0-9\s().-]+$/D', $data['phone']) || strlen(preg_replace('/\D/', '', $data['phone'])) < 7 || strlen(preg_replace('/\D/', '', $data['phone'])) > 15)) $errors['phone'] = 'Ingresa un teléfono válido de 7 a 15 dígitos, incluido el código de país.';
    $data['reasons'] = $input['reasons'] ?? [];
    if (!is_array($data['reasons']) || !array_is_list($data['reasons']) || count($data['reasons']) < 1 || count($data['reasons']) > count($options['reasons'])) {
        $errors['reasons'] = 'Selecciona al menos una opción válida.';
        $data['reasons'] = [];
    }
    foreach ($data['reasons'] as $reason) {
        if (!is_int($reason) || !array_key_exists($reason, $options['reasons'])) $errors['reasons'] = 'Selecciona opciones válidas.';
    }
    if (count(array_unique($data['reasons'], SORT_REGULAR)) !== count($data['reasons'])) $errors['reasons'] = 'No repitas las opciones.';
    // Ignorar selecciones residuales cuando se desmarca el motivo correspondiente.
    $data['articles'] = in_array(2, $data['reasons'], true) ? ($input['articles'] ?? []) : [];
    if (!is_array($data['articles']) || !array_is_list($data['articles']) || count($data['articles']) > 24) {
        $errors['articles'] = 'Selecciona artículos válidos.';
        $data['articles'] = [];
    }
    $numbers = array_column($doctrine['articles'], 'number');
    foreach ($data['articles'] as $number) {
        if (!is_int($number) || !in_array($number, $numbers, true)) $errors['articles'] = 'Selecciona artículos válidos.';
    }
    if (count(array_unique($data['articles'], SORT_REGULAR)) !== count($data['articles'])) $errors['articles'] = 'No repitas los artículos.';
    if (($input['consent'] ?? false) !== true) $errors['consent'] = 'Debes autorizar el uso de tus datos para responder a esta solicitud.';
    return [$data, $errors];
}

function contact_body(array $data, array $options, array $doctrine): string {
    $reasons = array_map(fn($id) => '- ' . $options['reasons'][$id], $data['reasons']);
    $articles = [];
    foreach ($doctrine['articles'] as $article) {
        if (in_array($article['number'], $data['articles'], true)) $articles[] = sprintf('%02d. %s', $article['number'], $article['title']);
    }
    // Texto plano UTF-8: nunca se interpreta HTML proporcionado por el visitante.
    return "Se ha recibido una nueva solicitud a través del formulario de contacto de la página web del Ministerio Evangelístico La Verdad Os Hará Libres.\n\n"
        . "Datos de contacto\nNombre: {$data['name']}\nCorreo electrónico: {$data['email']}\nTeléfono: " . ($data['phone'] ?: 'No proporcionado')
        . "\n\nMotivos de contacto\n" . implode("\n", $reasons)
        . "\n\nArtículos de interés\n" . ($articles ? implode("\n", $articles) : 'No especificados')
        . "\n\nComentarios adicionales\n" . ($data['comments'] ?: 'Sin comentarios')
        . "\n\nMedio de contacto preferido\n" . $options['preferences'][$data['preference']]
        . "\n\nSolicitud generada desde el formulario de contacto del sitio web.";
}

function contact_rate_limit(string $directory, string $ip, string $secret, int $now): bool {
    $file = fopen($directory . '/contact-rate.json', 'c+');
    if (!$file || !flock($file, LOCK_EX)) throw new RuntimeException('Rate storage unavailable');
    try {
        $raw = stream_get_contents($file);
        $entries = $raw ? json_decode($raw, true, 512, JSON_THROW_ON_ERROR) : [];
        foreach ($entries as $key => $entry) if ($entry['until'] <= $now) unset($entries[$key]);
        $key = hash_hmac('sha256', $ip, $secret);
        $entry = $entries[$key] ?? ['until' => $now + 900, 'count' => 0];
        if ($entry['count'] >= 5 || count($entries) > 10000) return false;
        $entry['count']++;
        $entries[$key] = $entry;
        $encoded = json_encode($entries, JSON_THROW_ON_ERROR);
        rewind($file);
        if (!ftruncate($file, 0) || fwrite($file, $encoded) !== strlen($encoded) || !fflush($file)) throw new RuntimeException('Rate storage unavailable');
        return true;
    } finally {
        flock($file, LOCK_UN);
        fclose($file);
    }
}

function contact_send(array $data, array $options, array $doctrine, array $config, callable $transport): bool {
    $headers = ['From' => $config['from'], 'Reply-To' => $data['email'], 'MIME-Version' => '1.0', 'Content-Type' => 'text/plain; charset=UTF-8', 'Content-Transfer-Encoding' => 'base64'];
    $subject = '=?UTF-8?B?' . base64_encode('Nueva solicitud de información – Declaración de fe') . '?=';
    return $transport($config['to'], $subject, chunk_split(base64_encode(contact_body($data, $options, $doctrine))), $headers) === true;
}
