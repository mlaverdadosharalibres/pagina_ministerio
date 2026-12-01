# Privacidad y despliegue en Hostinger

`templates/base.html` contiene el aviso común y la CSP en meta, antes de cargar
recursos. `build.py` genera todas las páginas y `dist/.htaccess` con la misma
política más las directivas que requieren cabeceras HTTP. Los scripts y estilos se sirven desde el sitio. Las tarjetas
automáticas cargan miniaturas desde `https://i.ytimg.com`. El video destacado y cada tarjeta de predicación
crean un iframe de `https://www.youtube-nocookie.com` solo al pulsar reproducir;
la reproducción comienza tras el clic del visitante; no se carga un reproductor al abrir la página. La CSP permite únicamente ese origen para
frames. El iframe envía la referencia de origen requerida por YouTube mediante
`strict-origin-when-cross-origin`; el resto del sitio mantiene `no-referrer`.
El aviso de privacidad describe estas conexiones a YouTube.

El formulario usa fetch al mismo origen y una sesión temporal cuando está
configurado. Las predicaciones se actualizan con un cron PHP de Hostinger y el
navegador lee un JSON público del mismo sitio. Consulte
[la instalación de la automatización](AUTOMATIZACION_PREDICACIONES.md).

## Publicación

1. Ejecute `.\.venv\Scripts\python.exe build.py`.
2. En un plan Web/Cloud compatible con `.htaccess`, instale el certificado SSL
   y compruebe **Force HTTPS** en hPanel. Es la redirección del servidor la que
   protege el acceso inicial por HTTP. No se usa una redirección JavaScript.
3. Suba el contenido de `dist/` a la carpeta pública, incluido el archivo oculto
   `.htaccess`. Si ya existe uno, integre sus reglas conservando las del hosting.
   No suba SQLite, respaldos, archivos INI ni el proyecto completo.
4. Consulte **Analytics / Traffic** y **Access logs** en hPanel. Las estadísticas
   nativas se calculan a partir de solicitudes al servidor: no necesitan ninguna
   etiqueta HTML, cookie o cabecera de analítica. No agregue Google Analytics,
   píxeles ni scripts de analítica automática del proveedor.
5. Compruebe en el dominio real, con `curl.exe -I https://SU-DOMINIO/`, las
   cabeceras CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy,
   Permissions-Policy, HSTS y Cache-Control. Con `curl.exe -I http://SU-DOMINIO/`
   verifique una redirección a HTTPS. Repita para una página `.html`.
   Si usa CDN, compruebe también sus reglas de caché y cookies y purgue la caché
   tras publicar. En las herramientas del navegador revise que las cargas contacten el dominio propio y los orígenes de YouTube descritos arriba y que no haya errores CSP. La cookie temporal
   del formulario debe ser Secure, HttpOnly y SameSite=Strict.

`no-cache` permite almacenar el HTML, pero exige revalidarlo antes de reutilizarlo;
no significa `no-store`. Es adecuado para contenido público. HSTS dura un año
y exige mantener HTTPS operativo; no incluye subdominios ni preload.
`upgrade-insecure-requests` mejora solicitudes inseguras, pero no sustituye la
redirección inicial del servidor. `frame-ancestors` y X-Frame-Options impiden
incrustar el sitio y deben llegar como cabeceras, no como metas. La meta CSP
no contiene estas directivas ni HSTS o Cache-Control.

GitHub Pages y la vista previa Python no procesan `.htaccess`: allí se conserva
la protección de la meta CSP, pero estas cabeceras requieren configuración del
alojamiento. Si `mod_headers` no está disponible, el bloque se omite; la comprobación
del dominio es indispensable. No se ha modificado ni verificado un hosting remoto.

El formulario y sus requisitos se documentan en [Contacto de la declaración](CONTACTO_DECLARACION.md).
GitHub Pages no ejecuta el endpoint PHP; el envío allí permanece indisponible.

## Alcance del aviso

No se afirma que no exista tratamiento alguno de datos: Hostinger documenta
registros de IP, hora y recurso solicitado. Sin cookies no significa sin datos
personales ni una exención legal automática; tampoco permite garantizar que nunca
se requiera consentimiento. El aviso describe esta implementación. Confirme con
el alojamiento los plazos de conservación, accesos y opciones de minimización o
anonimización, y ajuste la información a la normativa aplicable. No se ha configurado
anonimización desde HTML. Los correos o mensajes enviados por enlaces externos
se gestionan fuera de este sitio. La base SQLite local contiene contenido editorial,
no cuentas de visitantes, y no se publica.

Si en el futuro añade analítica sin cookies, revise qué datos transmite y a quién,
su necesidad de consentimiento y el aviso antes de habilitarla. La CSP actual
bloquea conexiones y scripts externos deliberadamente; no deje dominios comodín.

Fuentes oficiales:
- [Hostinger: estadísticas y registros](https://support.hostinger.com/en/articles/5650167-how-to-use-the-analytics-section-on-hpanel)
- [Hostinger: activar HTTPS](https://support.hostinger.com/en/articles/1583201-how-to-enable-or-disable-https-for-your-website-at-hostinger)
- [MDN: frame-ancestors no funciona en meta](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors)
