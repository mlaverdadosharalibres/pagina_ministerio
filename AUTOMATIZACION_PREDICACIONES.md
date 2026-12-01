# Predicaciones automáticas en Hostinger

Destino: https://ministeriolaverdadosharalibres.com/

La portada y `predicaciones.html` muestran los mismos cinco videos más recientes
del canal https://www.youtube.com/@HUGOALBORNOZPREDICAS (ID comprobado:
`UCKsU3U9cozUSRlZLLAS9iTA`). La portada incluye además un mensaje fijo:
https://youtu.be/yueV0lV3wPA. Este video no forma parte de la rotación.

## Activación en hPanel (una sola vez)

1. Use un alojamiento Web/Cloud con PHP 8.2 o superior, cURL y SimpleXML.
   No funciona en GitHub Pages ni en el constructor visual de Hostinger.
2. Suba el **contenido de `dist/`** a `public_html/`, incluida `.htaccess`.
   El ZIP `hostinger-predicaciones.zip` contiene esos archivos, sin el código
   fuente Python, la base SQLite ni contraseñas. Si el sitio ya tiene reglas en
   `.htaccess`, integre ambos archivos. El ZIP es una entrega del sitio completo.
3. En hPanel, abra el sitio → **Cron Jobs / Tareas programadas** y elija **PHP**.
   Seleccione PHP 8.2 o superior e indique el archivo:

   `/home/USUARIO/domains/ministeriolaverdadosharalibres.com/public_html/api/update-preaching.php`

   Sustituya `USUARIO` por el usuario real de su alojamiento. Si hPanel ya muestra
   un prefijo de ruta, complete solamente la parte restante. Compruebe la ruta
   absoluta en el administrador de archivos; algunos planes usan otra estructura.
4. Programe **minuto 0, cada hora, todos los días, meses y días de la semana**:
   `0 * * * *`. Al ser cada hora no requiere ajustar el huso horario.
5. Ejecute una vez por SSH con `php /RUTA/COMPLETA/api/update-preaching.php`,
   o espere la primera ejecución del cron. Debe registrar
   `OK: 5 predicaciones actualizadas.` Revise la salida en hPanel.
6. Abra `/api/preaching-feed.json` y compruebe que `updated_at` cambió y hay cinco
   videos. Luego abra portada y predicaciones. Excluya este JSON de la caché del
   CDN/Hostinger si usa una y purgue la caché al instalar la nueva página.

La tarea consulta YouTube desde **Hostinger**, aunque el PC esté apagado y nadie
visite la web. No se necesita clave API. Abrir el PHP desde el navegador devuelve
404 deliberadamente: solo se ejecuta desde cron/SSH.

## Reemplazo de videos y fallos

Cada ejecución ordena el feed público por fecha de publicación, elimina IDs
duplicados y reemplaza la lista con los cinco más recientes. Incluye los tipos
de publicación que YouTube incluya en su feed, también Shorts o transmisiones.
Un video permanece mientras esté entre esos cinco; no caduca por un número
fijo de días. No se borra ningún video de YouTube ni de la base editorial local.
El archivo `predicaciones.ini` deja de controlar esta lista automática.

Si hay un timeout, error HTTP, canal incorrecto, XML inválido o menos de cinco
videos válidos, conserva el último catálogo y el cron termina con error. Revise
la salida de hPanel. Tras 24 horas sin actualizar, la página avisa que muestra
la última lista disponible. El reemplazo es atómico y se impiden ejecuciones
simultáneas. Si YouTube cambia su feed público, habrá que adaptar la integración.

El paquete contiene una captura inicial real del canal para mostrar videos
desde el primer despliegue. En despliegues posteriores **conserve el archivo
`public_html/api/preaching-feed.json` existente** o ejecute inmediatamente el
cron, para no reemplazar una lista nueva por la captura inicial del paquete.
No elimine todo `public_html` para actualizar. La carpeta `api` debe permitir
escritura al usuario del cron; no use permisos 777.

## Verificación realizada en desarrollo

`php tests/preaching_test.php` prueba orden, límite de cinco, sustitución al
llegar nuevos videos, conservación ante fallos y bloqueo concurrente.
`python build.py --base-url https://ministeriolaverdadosharalibres.com/` genera
y verifica los archivos y enlaces. La prueba de navegador comprueba portada,
lista, búsqueda, pantalla móvil y el reproductor activado por clic.

El cron no se considera activo hasta verificar su creación y ejecución en
Hostinger. La configuración de GitHub Actions existente publica en GitHub
Pages, no instala esta tarea ni ejecuta PHP en Hostinger.

Referencia oficial: [Configurar cron en Hostinger](https://www.hostinger.com/support/1583465-how-to-set-up-a-cron-job-at-hostinger/).

## Resúmenes y reproducción dentro de la página

Cada tarjeta permite reproducir el video con YouTube dentro de la página. El
reproductor se carga después del clic y al abrir otro video se detiene el anterior.
Se conserva un enlace alternativo para los casos en que YouTube o el propietario
restrinjan la reproducción integrada. El visitante no necesita salir del sitio
para los videos que admiten reproducción integrada.

El cron incluye `summary` en cada video. Los cinco videos iniciales tienen
presentaciones editoriales breves basadas en sus títulos públicos, guardadas en
`server/preaching-summaries.php` (en Hostinger: `api/preaching-summaries.php`).
Para los videos nuevos extrae un fragmento de la descripción publicada por el
canal, omitiendo líneas de contacto, enlaces y promoción. Si no hay descripción
útil, muestra «Tema del mensaje» y el título. No transcribe el audio ni genera
resúmenes del contenido que no se haya consultado. Las presentaciones editoriales
pueden ampliarse por ID de video; el cron las conserva en actualizaciones futuras.

Suba también `api/preaching-summaries.php` al actualizar y ejecute una vez el cron
para incorporar los resúmenes al JSON existente. El navegador sigue funcionando
con el formato anterior mientras llega la primera actualización.
