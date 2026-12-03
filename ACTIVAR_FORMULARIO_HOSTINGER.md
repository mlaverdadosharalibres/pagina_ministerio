# Activar el formulario en Hostinger

El remitente y destinatario están configurados como contacto@ministeriolaverdadosharalibres.com.
Se utiliza SMTP autenticado de Hostinger, puerto 465 con TLS, mediante PHPMailer 7.3.0.
No necesita Python, VPS, Composer ni una tarea cron en el alojamiento.

1. Conservar `public_html`: no eliminar ninguna carpeta. Descargar antes una copia de sus archivos como respaldo. Subir la nueva versión de `hostinger-predicaciones.zip` a `public_html` y extraer reemplazando los archivos de la página. El ZIP no contiene contraseñas.
2. En el administrador de archivos, subir **un nivel**, fuera de `public_html`, a `/home/u900709980/domains/ministeriolaverdadosharalibres.com/`.
3. Crear ahí un archivo llamado exactamente `contacto-password.txt`. Escribir únicamente la contraseña del buzón contacto@ministeriolaverdadosharalibres.com, sin comillas ni texto adicional. Guardar. No es la contraseña de acceso a hPanel. Si hay opción de permisos, usar 600.
4. Visitar `https://ministeriolaverdadosharalibres.com/api/contact.php`: debe mostrar `"available":true`. Esto comprueba la configuración local; la contraseña se valida al enviar.
5. Abrir `https://ministeriolaverdadosharalibres.com/declaracion-de-fe.html#contacto-declaracion`, completar una consulta de prueba y comprobar su recepción en el webmail, incluida la carpeta spam. La confirmación del formulario significa que el servidor SMTP aceptó el mensaje; comprobar el buzón confirma su entrega.

El archivo de contraseña queda al lado de `public_html`, nunca dentro de ella. No se sube al Git ni se comparte en el chat. No hay formulario público de configuración.
La aplicación crea automáticamente `contacto-private/` también fuera de `public_html` para su clave aleatoria y límite de envíos. No almacena allí los mensajes.

Si aparece indisponible: comprobar nombre/ubicación del archivo, permisos de lectura, PHP 8.2+ con OpenSSL, HTTPS y escritura en la carpeta del dominio. Si el envío falla: comprobar la contraseña entrando al webmail y los detalles SMTP de la cuenta en hPanel. Esta configuración corresponde a Hostinger Email, no Titan. El formulario conserva los datos para reintentar.

Se mantienen como alternativa las variables CONTACT_ENABLED, CONTACT_TO, CONTACT_FROM, CONTACT_ORIGIN, CONTACT_RATE_DIR y CONTACT_RATE_SECRET. CONTACT_SMTP_PASSWORD puede sustituir al archivo privado. Sin contraseña SMTP no se activa automáticamente el formulario; el transporte mail() antiguo solo se activa explícitamente mediante las variables anteriores.

Fuentes: https://www.hostinger.com/support/1575756-how-to-get-email-account-configuration-details-for-hostinger-email/ y https://github.com/PHPMailer/PHPMailer/releases/tag/v7.3.0

## Qué reemplazar al actualizar

Extraer el ZIP **dentro de public_html** y elegir reemplazar los archivos existentes. No crear una subcarpeta dist ni hostinger-predicaciones. No eliminar public_html, api ni assets completos: pueden contener archivos de configuración o datos actualizados por el cron.

Los archivos privados (`predicaciones.ini`, `contacto-password.txt` y `contacto-private/`) se conservan fuera de public_html. El ZIP trae una copia inicial del listado de predicaciones; después de actualizar, ejecutar la tarea de predicaciones existente en hPanel o esperar su próxima ejecución para refrescarla.

Estructura final:

```text
ministeriolaverdadosharalibres.com/
  contacto-password.txt       <- solo la contraseña del buzón
  contacto-private/           <- se crea automáticamente
  predicaciones.ini           <- conservar si ya existe aquí
  public_html/
    index.html
    declaracion-de-fe.html
    .htaccess
    api/
    assets/
```

Comprobaciones locales: validación PHP, pruebas del transporte SMTP simulado (TLS, credenciales, destinatario y rechazo) y pruebas HTTP de CSRF, origen, límites y respuesta al error. No sustituyen la prueba de recepción real en Hostinger, pendiente hasta introducir la contraseña privada y subir los archivos.
