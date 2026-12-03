# Declaración de fe y contacto

**Actualización:** el correo oficial está confirmado. Para activar el envío SMTP en Hostinger, seguir [ACTIVAR_FORMULARIO_HOSTINGER.md](ACTIVAR_FORMULARIO_HOSTINGER.md). Las instrucciones mail() de abajo corresponden al transporte anterior.

Implementación local: `declaracion-de-fe.html`, generada por `python build.py`.
No se ha publicado ni enviado ningún correo real. El correo general del ministerio
no está configurado en la base actual; el envío permanece pendiente.

## Contenido y archivos

- `content/declaracion-fe.json`: única fuente de los 24 artículos, títulos,
  párrafos, categorías, introducción, compromiso y versión. Contrastada con el
  anexo aprobado y los nueve folios del PDF original v1.3. Los saltos de página
  dentro de los artículos 11, 14, 17 y 23 no crean párrafos nuevos.
- `content/contacto-fe.json`: opciones aprobadas de contacto y preferencias.
- `templates/nosotros.html`: historia y autoridades conservadas; propósito,
  misión, visión y acceso a la declaración. Se mantienen `#historia`, `#mision`,
  `#fe` y `#pastores` para conservar compatibilidad con marcadores anteriores.
- `templates/declaracion-de-fe.html`, `contacto-fe.html`, `faith-icons.html`:
  página, formulario e iconos SVG locales equivalentes a los aprobados.
- `assets/css/faith.css`, `assets/js/faith.js`: diseño adaptable, acordeón
  exclusivo, teclado, foco, validación y envío asíncrono.
- `build.py`: nueva entrada en ambos menús, generación y copia del endpoint.
  La CSP permite `fetch` solamente al mismo origen; mantiene bloqueados los
  envíos HTML directos y los servicios externos.
- `templates/base.html`, `contacto.html`: enlaces y aviso de privacidad coherente
  con el formulario. No se inventa una política legal.
- `server/contact.php`, `contact-lib.php`: validación de servidor, sesión CSRF,
  honeypot, límite de cinco intentos por IP/15 minutos, correo y deduplicación.
  El límite se guarda con HMAC de IP, sin nombres, correos ni comentarios.
  Solo `server/` y dos JSON doctrinales públicos se copian a `dist/api/`.

El PDF original no se copia a `dist/`, no se adjunta y no se envía automáticamente.
La selección de PDF constituye una solicitud que atenderá el ministerio.

## Activación pendiente en el alojamiento

El frontend funciona en alojamiento estático. El envío requiere **PHP 8.1 o
superior**, HTTPS, sesiones y la función `mail()` con un transporte de correo
operativo autorizado por el alojamiento. Se reutiliza la opción Hostinger
Apache/LiteSpeed del proyecto, sin instalar bibliotecas ni contratar un servicio.
GitHub Pages y `vista_previa.py` no ejecutan PHP: allí se muestra indisponibilidad,
nunca una confirmación falsa. No se ha cambiado el workflow de publicación.

Configure estas variables en el entorno PHP del alojamiento (configuración
privada del servidor; nunca JavaScript, un JSON público ni archivos versionados):

| Variable | Valor requerido |
|---|---|
| `CONTACT_ENABLED` | `1` solo después de configurar el servicio; ausente lo desactiva. |
| `CONTACT_TO` | Correo oficial del ministerio, pendiente de confirmación. |
| `CONTACT_FROM` | Cuenta remitente autorizada por el transporte del alojamiento. |
| `CONTACT_ORIGIN` | Origen HTTPS exacto, por ejemplo `https://su-dominio`, sin subruta. |
| `CONTACT_RATE_DIR` | Ruta absoluta de una carpeta privada escribible, fuera de la carpeta pública. |
| `CONTACT_RATE_SECRET` | Secreto aleatorio de al menos 32 caracteres, generado en el servidor. |

1. Confirmar destinatario oficial y cuenta remitente; verificar que el hosting
   permite `mail()` y que la cuenta/dominio están autorizados. No usar el correo
   del visitante como remitente: se utiliza exclusivamente en `Reply-To`.
2. Crear la carpeta privada para el límite de frecuencia con permisos exclusivos
   del usuario PHP. Configurar allí las variables mediante el mecanismo admitido
   por el hosting; si hPanel no permite variables, solicitar su configuración al
   soporte. No colocar secretos en `dist/`.
3. Activar HTTPS forzado, sesiones PHP y cookies seguras. El endpoint usa una cookie
   temporal `HttpOnly`, `Secure`, `SameSite=Strict` solo al abrir el contacto.
4. Tras autorización de despliegue, subir el contenido generado de `dist/`,
   incluidos `api/` y `.htaccess`; comprobar que `api/contact.php` devuelve JSON,
   no código fuente. Sin configuración debe devolver HTTP 503.
5. Con configuración completa, al abrir el formulario el GET debe devolver
   `available: true` y un token. El POST solo declara aceptación cuando `mail()`
   retorna `true`. Esto confirma aceptación por el transporte, no entrega al buzón.
   Revisar recepción real y autenticación del dominio con un envío autorizado.

No hay almacenamiento de solicitudes ni comentarios en SQLite, analítica o logs
de aplicación. El correo aceptado queda bajo la administración del ministerio y
su proveedor. El archivo de límite purga las entradas vencidas en el siguiente
intento; el hosting administra la caducidad de las sesiones. No configurar logs
del proxy/servidor que capturen cuerpos de solicitudes.

## Repetir las comprobaciones

```powershell
.venv\Scripts\python.exe build.py
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe tests/check_browser.py --channel chrome
.venv\Scripts\python.exe tests/check_faith.py
php -l server/contact.php
php -l server/contact-lib.php
php tests/contact_test.php
.venv\Scripts\python.exe tests/check_contact_server.py --php php
.venv\Scripts\python.exe scripts/verificar_declaracion.py RUTA_AL_ANEXO.md --pdf RUTA_AL_ORIGINAL.pdf
```

Las pruebas HTTP deshabilitan la función nativa `mail()` y la reemplazan por un
mock exclusivo de `tests/`. Ninguna prueba envía correos. Las pruebas de navegador
requieren las dependencias existentes de `requirements-checks.txt` y Chrome.
La comparación PDF requiere `pypdf` y `cryptography` solo en el entorno de pruebas;
no se agregan a las dependencias del sitio. Para esta revisión se utilizó PHP
portable de la [distribución oficial](https://www.php.net/downloads.php?os=windows),
guardado en `.checks/`, sin instalación global.

Los tests existentes de generación se ajustan a la página adicional y a las dos
fuentes doctrinales públicas. La prueba de predicaciones calcula las coincidencias
del catálogo real en lugar de asumir una sola; la prueba de identidad consulta el
nombre institucional de SQLite. Se actualizaron `tests/test_content.py`,
`test_database.py`, `test_preaching.py`, `check_browser.py` y `check_identity.py`.
No existe un comando de lint
general configurado; se comprueba la sintaxis PHP y se ejecutan las pruebas Python
y JavaScript en navegador. Las capturas y resultados locales están en `.checks/`.

## Resultados de la revisión local — 28 de noviembre de 2026

- Construcción: 11 páginas y enlaces/anclas locales verificados.
- Suite Python: 70 pruebas aprobadas.
- Chrome: 88 visitas (11 páginas × 8 anchos entre 320 y 1920 px), sin errores
  JavaScript/HTTP ni desplazamiento horizontal; menú, filtros y teclado aprobados.
- Declaración: seis tamaños, los 24 títulos y cuerpos renderizados exactos,
  iconos/categorías, apertura exclusiva y cierre por teclado aprobados.
- Contacto: selección múltiple y condicional, campos obligatorios, envío sin
  comentarios, WhatsApp, conservación de datos, errores y éxito simulado aprobados.
- PHP: sintaxis, validaciones, correo con transporte simulado, sesión, CSRF,
  honeypot, origen, límite, deduplicación y respuestas HTTP aprobados.
- Identidad/contraste y navegación de carpetas: aprobados.
- Contenido: anexo y PDF v1.3 coinciden, normalizando solo espacios; misión y
  visión publicadas coinciden literalmente con las instrucciones aprobadas.

Pendiente: configurar el correo oficial y el transporte en el alojamiento,
comprobar recepción real con autorización y desplegar únicamente cuando se autorice.
