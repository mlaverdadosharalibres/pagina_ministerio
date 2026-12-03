<?php
declare(strict_types=1);
require_once __DIR__ . '/vendor/phpmailer/Exception.php';
require_once __DIR__ . '/vendor/phpmailer/PHPMailer.php';
require_once __DIR__ . '/vendor/phpmailer/SMTP.php';

function contact_smtp_message(array $data, array $options, array $doctrine, array $settings): \PHPMailer\PHPMailer\PHPMailer {
    $mail = new \PHPMailer\PHPMailer\PHPMailer(true);
    $mail->isSMTP();
    $mail->Host = 'smtp.hostinger.com';
    $mail->Port = 465;
    $mail->SMTPSecure = \PHPMailer\PHPMailer\PHPMailer::ENCRYPTION_SMTPS;
    $mail->SMTPAuth = true;
    $mail->Username = $settings['from'];
    $mail->Password = $settings['password'];
    $mail->SMTPDebug = 0;
    $mail->Timeout = 15;
    $mail->getSMTPInstance()->Timelimit = 20;
    $mail->CharSet = 'UTF-8';
    $mail->Encoding = 'base64';
    $mail->setFrom($settings['from'], 'Ministerio La Verdad Os Hará Libres');
    $mail->addAddress($settings['to']);
    $mail->addReplyTo($data['email']);
    $mail->Subject = 'Nueva solicitud de información – Declaración de fe';
    $mail->Body = contact_body($data, $options, $doctrine);
    $mail->isHTML(false);
    return $mail;
}

function contact_smtp_send(array $data, array $options, array $doctrine, array $settings): bool {
    try { return contact_smtp_message($data, $options, $doctrine, $settings)->send(); }
    catch (Throwable $e) { return false; } // Nunca exponer credenciales ni datos del visitante.
}
