# Predicaciones automáticas en Hostinger

Destino: https://ministeriolaverdadosharalibres.com/

Inicio y Predicaciones muestran seis videos: tres recientes de cada canal autorizado.
Los textos de presentación son del ministerio, sin promocionar un canal particular.
Se retiró de Inicio el bloque del video de presentación. Los títulos de los videos
conservan el título que publicó su autor.

## Publicación y tarea cada hora

1. Use Hostinger Web/Cloud con PHP 8.2 o superior, cURL y SimpleXML. GitHub Pages
   y el constructor visual de Hostinger no ejecutan esta tarea PHP.
2. Suba el contenido de `dist/` a `public_html/`, incluida `.htaccess`. El paquete
   `hostinger-predicaciones.zip` contiene el sitio generado. Integre las reglas si
   el hosting ya tiene un `.htaccess`. No suba la base SQLite ni el proyecto completo.
3. En hPanel → sitio → Cron Jobs / Tareas programadas, elija PHP y el archivo:

   `/home/USUARIO/domains/ministeriolaverdadosharalibres.com/public_html/api/update-preaching.php`

   Confirme la ruta real en el administrador de archivos y sustituya `USUARIO`.
   Si hPanel ya muestra el prefijo de la ruta, no lo duplique.
4. Programe `0 * * * *`: minuto 0, cada hora, todos los días. La tarea corre en
   Hostinger aunque el PC esté apagado y no haya visitantes.
5. Ejecute una vez por SSH con `php /RUTA/COMPLETA/api/update-preaching.php` o
   espere al cron. Debe mostrar `OK: 6 predicaciones actualizadas` y la cantidad
   de análisis pendientes. Compruebe seis entradas y `schema_version: 2` en
   `/api/preaching-feed.json`. Excluya ese JSON de la caché del CDN.

En esta actualización desde cinco videos **debe actualizar también el JSON**:
ejecute el nuevo cron antes de publicar el nuevo JavaScript, o suba la captura
inicial `api/preaching-feed.json` incluida en el ZIP. El JSON antiguo de cinco
videos no es compatible con esta versión. En entregas posteriores conserve el
JSON del hosting para conservar los análisis ya realizados, y ejecute el cron.
No elimine todo `public_html` para actualizar; la carpeta `api` debe permitir
escritura al usuario del cron sin utilizar permisos 777.

## Canales y rotación

`server/preaching-channels.php`, publicado como `api/preaching-channels.php`,
contiene los dos IDs autorizados: `UCKsU3U9cozUSRlZLLAS9iTA` y
`UCLa8RPIbmwT4-lixKiM3IQA`. `PREACHING_PER_CHANNEL` vale 3.
La selección es por fecha dentro de cada canal; luego se ordenan los seis
seleccionados juntos. No se toman los seis más recientes globales, porque eso
podría dejar fuera al canal que publica con menor frecuencia.

Al llegar un video, sale el más antiguo de su mismo canal. No se borran videos
de YouTube ni datos editoriales locales. `predicaciones.ini` no controla este
catálogo. El feed puede incluir Shorts o transmisiones. Para incorporar más
canales en el futuro hay que ajustar el reparto y el límite de seis del frontend.

Si cualquiera de los feeds falla, es inválido o tiene menos de tres videos,
se conserva la lista completa anterior. La escritura es atómica y tiene bloqueo
para evitar ejecuciones simultáneas. Tras 24 horas sin actualizar, el sitio avisa
que muestra la última lista disponible.

## Resumen y citas extraídos del video con Gemini

La integración envía a Gemini la URL pública como entrada de video, para analizar
su contenido. Solicita un resumen breve y hasta cinco referencias bíblicas
explícitamente mencionadas, con segundo y frase de evidencia. No solicita una
transcripción íntegra ni inventa pasajes por asociación con el título. Cuando
hay referencias, «Escuchar mm:ss» abre el reproductor en ese instante.

Si no hay clave, conserva una presentación temática basada en el título o la
descripción, y solo extrae citas escritas explícitamente en esos metadatos.
Cuando no hay referencia confirmada se muestra «Cita bíblica pendiente de
confirmar». Si Gemini analiza el video y no encuentra una cita explícita, se
indica que no se identificó una. Los resultados de IA pueden contener errores;
use los enlaces al minuto para revisar la evidencia antes de considerarlos
referencias verificadas por una persona.

### Activar Gemini (una sola vez)

1. Cree una clave para Gemini API en [Google AI Studio](https://aistudio.google.com/apikey).
   La cuota y los posibles cargos dependen de su proyecto de Google. Compruebe
   sus límites antes de activarla. No envíe la clave por chat ni la suba a GitHub.
2. En el hosting cree, **fuera de `public_html`**, este archivo:

   `/home/USUARIO/domains/ministeriolaverdadosharalibres.com/private/preaching-gemini.php`

   Contenido, reemplazando el marcador solo dentro de ese archivo privado:

   ```php
   <?php
   return [
       'api_key' => 'SU_CLAVE_PRIVADA',
       'model' => 'gemini-3.5-flash-lite',
   ];
   ```

   Otra opción es definir `GEMINI_API_KEY` y, opcionalmente, `GEMINI_MODEL` en el
   entorno del proceso cron. No ponga claves en comandos, HTML, JavaScript ni JSON.
3. Suba también los PHP nuevos `preaching-gemini.php` y `preaching-channels.php`
   incluidos en `dist/api/`. Son código público sin claves. No confundir el
   archivo privado de configuración con la biblioteca de igual nombre en `api`.
4. Ejecute el cron. Procesa como máximo **dos videos nuevos por ejecución**;
   los seis iniciales requieren al menos tres ejecuciones correctas. Guarda los
   resultados por ID en el catálogo y no vuelve a analizar un video completado.
   Cada solicitud tiene un límite de 180 segundos. Los fallos reintentan al día
   siguiente, con un máximo de tres intentos por video. No bloquean la lista.
5. Compruebe que los análisis pendientes disminuyan. Si no, revise clave, acceso
   al modelo, cuota y disponibilidad pública de los videos. Para reintentar tras
   tres fallos, corrija primero la causa y retire `analysis_attempts` y
   `analysis_retry_after` del video afectado en el JSON del hosting.

La clave nunca se entrega al navegador. El cron consulta Google desde Hostinger,
no desde el PC. No hay una clave configurada en esta entrega: la integración se
probó con respuestas simuladas, no con un análisis real de los seis videos.

## Verificación

- `php tests/preaching_test.php`: tres por canal, seis totales, rotación, fallos,
  extracción de citas, contrato JSON de Gemini, caché y reintentos limitados.
- `python build.py --base-url https://ministeriolaverdadosharalibres.com/`: genera
  y comprueba los archivos y enlaces.
- `python tests/check_preaching_browser.py`: móvil/escritorio, seis tarjetas,
  reproducción integrada, salto al minuto, búsqueda, ausencia del video inicial
  y protección frente a texto HTML en el catálogo.

GitHub Actions publica en GitHub Pages; no instala el cron ni activa Gemini.
La activación real requiere completar y verificar los pasos de hPanel.

Fuentes: [cron de Hostinger](https://www.hostinger.com/support/1583465-how-to-set-up-a-cron-job-at-hostinger/),
[video de YouTube en Gemini](https://ai.google.dev/gemini-api/docs/video-understanding),
[salida estructurada](https://ai.google.dev/gemini-api/docs/structured-output).
