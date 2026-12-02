# Ministerio La Verdad Os Hará Libre

Sitio institucional estático en español, con Python, SQLite, Jinja2, Markdown, HTML, CSS y JavaScript mínimo. Conserva las páginas, navegación, diseño y filtros de la primera versión.

La actualización de identidad está documentada en [IDENTIDAD_VISUAL.md](IDENTIDAD_VISUAL.md).
Para ampliar las fichas de **Vida congregacional**, consulte
[la guía editorial](content/vida-congregacional/LEEME.md). Su ruta pública continúa siendo `ministerios.html`.

```text
data/iglesia.db + content/*.md → Python / build.py → Jinja2 → dist/ → GitHub Pages
```

**SQLite se usa únicamente en la construcción local o en GitHub Actions.** El navegador recibe HTML y recursos estáticos; nunca descarga ni consulta la base. No hay servidor SQL, backend permanente, login ni panel público. El alojamiento puede seguir siendo gratuito con GitHub Pages en un repositorio público.

La migración de los 10 JSON originales está realizada y se verificó la igualdad de todos sus datos. No se inventaron registros ni relaciones. Las fichas actuales siguen siendo ejemplos explícitos: faltan los datos oficiales del ministerio. Consulte [MIGRACION_SQLITE.md](MIGRACION_SQLITE.md) para conteos y decisiones, y [VERIFICACION.md](VERIFICACION.md) para las pruebas.

## Vista previa fácil, sin publicar

### Agregar fotos y actualizar el sitio alojado

Abra **ABRIR CARPETA FOTOS.cmd** y copie sus imágenes a `assets/images/fotos/`.
En `enlaces.ini`, dentro del bloque de una congregación o `[pastor_principal]`,
escriba `foto = santiago.jpg` (use el nombre y extensión exactos del archivo).
Guarde y ejecute **VER PAGINA.cmd**. La foto de la congregación aparece en el
directorio y su ficha; la del pastor aparece en Contacto. También siguen siendo
válidas las rutas completas como `assets/images/congregaciones/imagen.webp`.
Una foto vacía se oculta; un archivo inexistente detiene la actualización con
un error. Use JPG, PNG o WebP y nombres simples sin espacios. Las imágenes no
se comprimen automáticamente. Toda la carpeta se publica, incluso los archivos
sin asignar: coloque allí solo contenido destinado a ser público.

Con alojamiento propio puede mantener este mismo método: editar los archivos
en su computador, generar con **VER PAGINA.cmd**, revisar y subir **el contenido
de `dist/`** a la carpeta pública del servidor, conservando las subcarpetas.
El servidor solo necesita servir archivos estáticos; no necesita ejecutar Python
ni SQLite si genera el sitio en su computador. Guardar localmente no actualiza
Internet por sí solo. Mantenga una copia del proyecto completo para editarlo;
`dist/` es el resultado generado, no la fuente. No suba la base, los respaldos ni
el proyecto completo a la carpeta pública. El flujo GitHub Actions existente
también genera y publica en Pages cuando se configura el repositorio y se envían
los cambios a `main`. Editar desde el navegador requeriría un panel adicional.

### Cambiar ubicaciones y redes fácilmente

La sección `[pastor_principal]` de `enlaces.ini` contiene `nombre`, `descripcion`, `foto`
y las redes `youtube`, `facebook`, `tiktok`, `instagram` y `x` del pastor.
Se muestra como una sección propia en Contacto. `[ministerio]` conserva la
identidad institucional y sus redes oficiales, independientes de las del pastor.
Los datos del pastor se guardan con respaldo en la tabla auxiliar
`pastor_principal`; si falta la sección del archivo se conserva lo guardado.
Una red vacía se oculta. El nombre es obligatorio cuando se incluye la sección.

`enlaces.ini` también permite editar la información visible de las fichas:
`nombre`, `pais`, `region`, `ciudad`, `pastor`, `direccion`, `descripcion`, `foto`
y `ejemplo` (0 para datos reales, 1 para una ficha de demostración).
En `[ministerio]` puede editar `nombre` y `nombre_corto`.
Los encabezados entre corchetes son identificadores estables: cambie `nombre =`
para cambiar el nombre que aparece en la web.

Los horarios se escriben como `horarios = Martes | 19:30 | Culto; Domingo | 11:00 | Culto`.
Esta línea reemplaza todos los horarios de esa congregación; vacía los elimina.
Omitir o comentar una clave conserva su dato. Los nombres y descripciones no
pueden quedar vacíos. `pais` renombra el país ya asociado, por lo que afecta a
todas las congregaciones que comparten ese país; no cambia la asociación.
Si tiene pastores relacionados en la tabla `pastores_congregaciones`, use el
administrador para editarlos. Para crear una nueva congregación o un país,
ejecute `scripts/admin.py` y luego agregue un bloque con el ID creado.

Edite **`enlaces.ini`** en la carpeta principal. Es un archivo de texto parecido
a un `.env`, organizado por congregación. Pegue las URL completas después de
`=` y guarde. Luego haga doble clic en **VER PAGINA.cmd**: los enlaces se guardan
en SQLite con respaldo previo y se genera la página. Guardar el archivo por sí
solo no ejecuta la importación. `python build.py` también importa los enlaces.

La sección `[ministerio]` contiene las redes generales de Contacto. Las demás
secciones usan el ID exacto de una congregación existente y admiten `mapa`,
`youtube`, `facebook`, `tiktok`, `instagram` y `x`. Para agregar una congregación
al archivo, créela primero en la base y copie un bloque con su ID.

Un valor vacío elimina el enlace. Una línea comentada con `#`, una clave ausente
o una sección ausente conserva el valor de SQLite. Si elimina todo el archivo,
se siguen usando los enlaces ya guardados. Mientras una clave esté presente,
su valor prevalece sobre los cambios hechos directamente en la base.

Use enlaces HTTPS y no escriba comentarios al final de las URL. Se permiten
comillas alrededor del valor. Un error de formato, URL o congregación cancela
la importación completa. Si no hay cambios, no se crea otro respaldo.
Este archivo contiene solo enlaces públicos y puede versionarse; no se copia
a `dist/`. Los cambios se ven en Internet después de publicar el sitio.

Abra `../Ministerio La Verdad.code-workspace` en VS Code: solo aparecerá la carpeta del ministerio.

Desde el Explorador de Windows, haga doble clic en **VER PAGINA.cmd**. Genera y verifica el sitio y abre `dist/index.html` en el navegador como archivo local, sin iniciar un servidor ni publicar en Internet. Después de guardar cambios en plantillas, contenido o datos, repita el doble clic para actualizar la página.

También puede usar **Terminal > Ejecutar tarea > Vista previa sin publicar** en VS Code. No edite `dist/` directamente: se vuelve a generar.

## Ejecutar en este equipo

Abra la carpeta `ministerio-la-verdad` en VS Code. Desde su terminal PowerShell:

```powershell
.\.venv\Scripts\python.exe build.py
.\.venv\Scripts\python.exe -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Abra <http://localhost:8000>. Si el servidor ya está funcionando, basta con recargar la página después del build. Para detener un servidor iniciado en su terminal, pulse Ctrl+C. También puede abrir `dist/index.html` directamente; no se usa `fetch`.

El intérprete de este equipo está en `C:\ProgramData\anaconda3\python.exe`. El alias `python` de Windows no funcionaba al inspeccionarlo, por lo que los comandos anteriores utilizan el entorno virtual que ya está instalado.

## Instalación en otro equipo

Requiere Python 3.10 o superior; se probó con Python 3.12. SQLite viene incluido en Python. No instale un motor SQL ni agregue `sqlite3` a requirements.txt.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/verificar_db.py
python build.py
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Si PowerShell bloquea la activación, use `.\.venv\Scripts\python.exe` en lugar de `python`, sin cambiar las políticas del sistema. En Linux/macOS: `python3 -m venv .venv` y `source .venv/bin/activate`.

Las únicas dependencias directas son **Jinja2** y **Markdown**. MarkupSafe es una dependencia de Jinja2. No se usa ORM, npm ni un servicio de base de datos externo.

## Archivos importantes

| Ubicación | Función |
| --- | --- |
| `data/iglesia.db` | Fuente principal de datos públicos; se versiona |
| `content/nosotros.md` | Presentación institucional |
| `content/historia.md` | Historia |
| `content/mision.md`, `content/vision.md` | Misión y visión |
| `content/fe/*.md` | Textos de la declaración de fe |
| `site_builder/schema.sql` | Esquema relacional |
| `site_builder/database.py` | Conexiones, consultas y adaptación a las plantillas |
| `site_builder/migration.py` | Importación inicial de JSON, con comprobación completa |
| `site_builder/data.py` | Validación compartida y lector legado para migración |
| `templates/` | Plantillas existentes |
| `assets/` | CSS, JavaScript, imágenes, audio e iconos |
| `scripts/` | Herramientas locales de mantenimiento |
| `backup/json_original/` | JSON previos y originales archivados; no se publica |
| `backup/database/` | Copias SQLite y Markdown con fecha; no se publica |
| `tests/fixtures/legacy/` | Ejemplos exclusivos para probar el migrador; no alimentan el sitio |
| `dist/` | Sitio generado; es lo único que se despliega |

No edite `dist/`: se reemplaza al generar. Los archivos iniciales `pagina.py`, `paginadata.sql`, `debug.log` y la configuración anterior de VS Code se conservaron en `backup/archivos_iniciales/`. Finanzas y sus herramientas están separados en `../finanzas/`.

## Qué contiene SQLite

SQLite es una base de datos guardada en un solo archivo. Se abre directamente con Python, sin instalar ni encender un servidor.

| Tablas | Información |
| --- | --- |
| `configuracion`, `iglesia` | Identidad, SEO, publicación, texto de contacto y rutas Markdown |
| `declaracion_fe` | Títulos y orden de los textos de fe |
| `paises`, `congregaciones` | Directorio: país → región → ciudad → congregación |
| `pastores`, `pastores_congregaciones` | Autoridades y vínculos con una o varias congregaciones |
| `ministerios`, `ministerios_congregaciones` | Ministerios y sus vínculos locales |
| `horarios` | Días, horas y nombres de cultos |
| `predicaciones`, `actividades`, `galeria` | Publicaciones y referencias multimedia |
| `contactos`, `redes_sociales` | Medios generales o de una congregación |
| `migraciones` | Registro técnico que evita repetir o sobrescribir la importación |

Los identificadores de países, congregaciones, pastores, ministerios y publicaciones son textos únicos sin tildes: minúsculas, números y guiones. Se conservaron los identificadores originales y las URL de las páginas. Las tablas de relación utilizan dos identificadores como clave. Otras tablas, como `horarios`, utilizan un número `id` automático.

Los estados `activo`, `activa`, `publicado` y `publicada` aceptan 0 o 1. Ocultar un país también retira de la web sus congregaciones y publicaciones dependientes, sin borrar registros. **Estos estados no convierten los datos en privados:** la base versionada sigue siendo pública. `ejemplo = 1` mantiene la etiqueta de demostración.

## Editar datos desde ahora

La forma recomendada es la herramienta local, que valida, respalda y guarda los cambios mediante transacciones:

```powershell
.\.venv\Scripts\python.exe scripts/admin.py
```

El menú permite ver tablas, consultar registros, agregar, modificar, inspeccionar campos y crear respaldos. Al editar muestra los cambios antes de guardarlos. Los campos que no complete en una edición conservan su valor anterior. En una inserción se aplican los valores por defecto cuando existen; los campos obligatorios deben completarse.

También puede usar comandos desde la terminal:

```powershell
.\.venv\Scripts\python.exe scripts/admin.py listar congregaciones
.\.venv\Scripts\python.exe scripts/admin.py estructura congregaciones
.\.venv\Scripts\python.exe scripts/admin.py editar congregaciones --clave id santiago-chile --campo ciudad "NOMBRE REAL DE LA CIUDAD"
```

El último comando es **ilustrativo**: reemplace el texto por información real aprobada antes de ejecutarlo. `--campo NOMBRE VALOR` se puede repetir. `--clave` debe identificar exactamente un registro; en relaciones se necesitan sus dos claves. Una columna desconocida o un registro inexistente produce un error y no se guarda.

Use `NULL` solo para campos que admiten ausencia, como `congregacion_id` en contactos generales o `pastor_id` en predicaciones. Los textos opcionales desconocidos, como `foto`, `audio`, `mapa` o `fecha`, usan una cadena vacía. En el menú puede dejar vacío el valor para guardar esa cadena; no equivale a `NULL`.

Después de editar:

```powershell
.\.venv\Scripts\python.exe scripts/verificar_db.py
.\.venv\Scripts\python.exe build.py
```

No vuelva a editar los JSON de respaldo para actualizar el sitio. El generador ya no los consulta.

### Agregar un país y una congregación

1. En el menú, agregue un registro a `paises`: `id`, `nombre`, `ejemplo` (0 para datos oficiales). `activo` vale 1 por defecto.
2. Agregue un registro a `congregaciones`: `id`, `nombre`, `pais_id`, `descripcion`, `region`, `ciudad` y `direccion`. `pais_id` debe coincidir con un país existente.
3. Puede completar `foto` con una ruta local y `mapa` con un enlace HTTPS. Mantenga vacíos los datos desconocidos.
4. Para un pastor confirmado, cree su registro en `pastores` y después el vínculo en `pastores_congregaciones` con `pastor_id` y `congregacion_id`. `cargo_local` es opcional. El nombre relacionado aparece en la ficha; un pastor puede servir en varias congregaciones.
5. `pastor_texto` conserva el texto anterior de la ficha como alternativa cuando no hay una relación confirmada. La migración no intentó deducir personas a partir de ese texto.
6. Cree contactos, horarios y vínculos de ministerios según corresponda. Genere de nuevo el sitio: aparecerá la página `congregacion-ID.html`.

### Contactos, redes y horarios

- `contactos`: `congregacion_id`, `tipo` (`correo`, `telefono` o `whatsapp`) y `valor`. Para el contacto general, use `NULL` como congregación. Se admite un valor por tipo y destinatario.
- Teléfonos: código de país y dígitos sin espacios. WhatsApp lleva el número, no un enlace `wa.me`. No cree una fila mientras el valor sea desconocido.
- `redes_sociales`: `nombre`, `url` HTTPS y `congregacion_id`; `NULL` significa red general.
- `horarios`: `congregacion_id`, `dia`, `hora` y `nombre`. La hora es local y usa `HH:MM` (24 horas). `activo = 0` retira el horario de la web.
- El texto introductorio de Contacto se modifica en `iglesia.contacto_texto`, con `--clave id 1`.

### Predicaciones, actividades y fotografías

**Carga sencilla de videos:** edite `predicaciones.ini` junto a `enlaces.ini`.
Es contenido público organizado por fichas, no un `.env` de credenciales. No requiere
clave de YouTube ni servicios de pago. Copie el bloque comentado del archivo y
complete un identificador único, `titulo` y `youtube`; después ejecute **VER PAGINA.cmd**.
Use el enlace de un video (Compartir), no el de un canal o una lista.

```ini
[identificador-unico]
titulo = Título real de la predicación
youtube = PEGUE_AQUI_EL_ENLACE_REAL_DEL_VIDEO
```

El identificador entre corchetes permanece estable al editar. `[ajustes]` indica
la congregación por defecto, y cada ficha puede establecer `congregacion` si es otra.
Los campos `predicador`, `texto_biblico`, `descripcion` y `fecha` son opcionales.
La fecha admite `DD-MM-AAAA` o `AAAA-MM-DD`. La congregación admite su ID técnico
o su nombre exacto, siempre que no esté duplicado. Los espacios al inicio de las
líneas se ignoran; cada campo debe ocupar una línea. El nombre de `imagen` debe
coincidir con el archivo real, incluida su extensión (`.png`, `.jpg`, etc.).
No se infieren autores ni referencias a partir del enlace. `publicado = 0` oculta
una ficha y `publicado = 1` la muestra. Quitar un bloque no borra la publicación
de SQLite. Un archivo inválido revierte todos sus cambios; los cambios válidos
se respaldan y guardan en una sola transacción. Repetir la construcción no duplica fichas.

Se muestra una tarjeta con imagen, título y un enlace que abre YouTube en otra
pestaña, sin reproductor incrustado ni audio en esta sección. El buscador filtra
exclusivamente por título y no distingue tildes ni mayúsculas.
Las miniaturas son locales para evitar conexiones automáticas a YouTube.
Por defecto se muestra el emblema institucional. Para usar otra imagen,
copie una foto a `assets/images/fotos/` y agregue `imagen = nombre.jpg` a la ficha.
También se acepta una ruta relativa dentro de `assets/`. Esta preferencia de imagen
se conserva en el INI; quitarla vuelve al emblema institucional. Las fotos no se
copian ni borran automáticamente. El archivo INI no se incluye en `dist/`.

Consulte [Privacidad y seguridad en Hostinger](PRIVACIDAD_Y_SEGURIDAD.md) para
el aviso, la analítica del servidor y las cabeceras HTTP generadas en `.htaccess`.

La [declaración de fe y su formulario](CONTACTO_DECLARACION.md) tienen página
independiente. El contenido doctrinal procede de `content/declaracion-fe.json`.
El envío requiere configurar el backend PHP y el correo oficial en el alojamiento;
en la vista previa estática y GitHub Pages permanece indisponible.

La sección se abre en `predicaciones.html`. El catálogo SQLite utiliza la tabla
`predicaciones` (esquema 2). Si restaura una base del esquema 1, ejecute primero
`python scripts/inicializar_db.py`: crea un respaldo y migra la tabla y sus
identificadores en una transacción, sin eliminar publicaciones. Los respaldos
históricos conservan sus nombres originales.

Para una predicación, complete en `predicaciones`: `id`, `titulo`, `predicador`, `congregacion_id`, `texto_biblico`, `descripcion` y `categoria`. Opcionalmente agregue `fecha`, `audio`, `youtube` y un `pastor_id` confirmado. El país se obtiene de la congregación, sin duplicarlo. `publicado = 0` oculta la predicación. El nombre del pastor relacionado prevalece sobre el texto de predicador cuando está activo.

Para una actividad, complete `id`, `titulo`, `congregacion_id` y `descripcion`; añada `fecha`, `hora` y `foto` cuando existan. Se ordenan por fecha; Inicio muestra próximas actividades o las que esperan confirmación. La selección se actualiza al ejecutar el build.

Las fechas usan **`YYYY-MM-DD`**, con validación de fechas reales. Las horas usan **`HH:MM`**. Los campos vacíos indican información pendiente, sin insertar fechas ficticias.

Las imágenes y audios se conservan físicamente en `assets/`, nunca dentro de SQLite como BLOB:

- Congregaciones: `assets/images/congregaciones/`.
- Pastores: `assets/images/pastores/`.
- Actividades: `assets/images/actividades/`.
- Galería: `assets/images/galeria/`.
- Audios: `assets/audio/`.

En `galeria`, complete `id`, `titulo`, `congregacion_id`, `foto`, `alt` y `descripcion`. `foto` debe apuntar a un archivo que exista, por ejemplo `assets/images/galeria/fotografia.webp`. `alt` describe la imagen para quienes no pueden verla. Use imágenes autorizadas, preferiblemente WebP optimizado. Un clic abre la imagen completa.

Un audio puede ser una ruta local MP3 o una URL HTTPS directa a una grabación. YouTube se abre mediante enlace, sin reproductores incrustados. Si no hay audio o enlace no se presenta un reproductor falso. No se publicaron nuevas fotos ni grabaciones en esta migración.

### Ministerios y autoridades

`ministerios` necesita `id`, `nombre` y `descripcion`; la foto es opcional. `ministerios_congregaciones` vincula `ministerio_id` con `congregacion_id`; un ministerio puede estar en varias congregaciones. Los ministerios vinculados aparecen en la ficha local.

`pastores` necesita `id`, `nombre`, `cargo` y `descripcion`, con foto opcional. No complete estas tablas con personas inventadas. Los textos pendientes existentes quedaron intactos.

## Editar textos Markdown

Abra los `.md` de `content/`, guarde en UTF-8 y vuelva a generar. Puede usar párrafos, listas, **negrita**, *cursiva*, encabezados y enlaces. No necesita modificar SQLite para cambiar el texto de un archivo ya registrado.

Los títulos de los puntos de fe y sus rutas se editan en `declaracion_fe`. Para agregar otro punto, cree primero su `.md` en `content/fe/` y agregue una fila con `titulo`, `archivo` y `orden`.

El renderizador escapa HTML crudo, rechaza enlaces inseguros y limita las imágenes a recursos locales. Los encabezados se ajustan para conservar un único H1 por página. Si agrega enlaces internos, use rutas relativas, por ejemplo `congregaciones.html`; el build revisa que existan.

## Crear un respaldo

Antes de modificar información importante o editar archivos Markdown:

```powershell
.\.venv\Scripts\python.exe scripts/backup_db.py
```

Cada copia queda en una carpeta única:

```text
backup/database/iglesia_FECHA_HORA_IDENTIFICADOR/
    iglesia.db
    content/
    respaldo.json
```

Se utiliza la API de backup de SQLite, no una copia de un archivo abierto a mitad de una escritura. Se comprueba la integridad de la copia y se incluyen los textos Markdown. Los archivos multimedia se conservan por separado en `assets/`; respáldelos también mediante Git o una copia externa.

`admin.py` crea un respaldo antes de cada modificación. Si la validación falla, revierte la transacción y conserva los datos anteriores. Los respaldos no se sobrescriben. Para restaurar, cierre los editores de la base, respalde primero el estado actual y copie la base y los textos del respaldo elegido a sus ubicaciones correspondientes. Después ejecute verificación y build.

## Inicialización y migración histórica

Estos pasos **ya fueron ejecutados**. No se necesita migrar al actualizar contenido.

```powershell
python scripts/inicializar_db.py
python scripts/migrar_json_a_sqlite.py
```

El inicializador crea la carpeta, el esquema y los índices si faltan; no borra ni reemplaza registros. Una base vacía contiene solo el esquema, no inventa información institucional. Para recuperar este proyecto en otro equipo, conserve la base pública versionada o restaure un respaldo.

El migrador valida los JSON, conserva una copia versionada y usa una transacción. Antes del commit reconstruye la estructura completa y la compara con los originales. Registra una huella de importación para evitar duplicados. Repetirlo no reemplaza ediciones posteriores de SQLite. Si cambian los JSON después de migrar, se detiene en lugar de pisar la base.

Los JSON originales se movieron a `backup/json_original/archivados_FECHA_IDENTIFICADOR/` tras verificar la igualdad completa. La copia previa sigue en `backup/json_original/`. No se eliminó ninguno. Para una importación inicial desde ese respaldo a una base vacía:

```powershell
python scripts/migrar_json_a_sqlite.py --origen backup/json_original
```

La opción `--archivar` mueve los JSON de `data/` al respaldo únicamente después de volver a comprobar igualdad. Si la base ya contiene datos ajenos a la migración, el script exige conciliación manual y no intenta combinarlos automáticamente.

## Verificación y pruebas

```powershell
.\.venv\Scripts\python.exe scripts/verificar_db.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe build.py
```

La verificación exige `PRAGMA integrity_check = ok`, `foreign_keys = 1`, ninguna violación de `foreign_key_check`, el esquema esperado, datos válidos y archivos existentes. Las consultas de lectura del generador abren SQLite en modo de solo lectura. Las herramientas locales activan claves foráneas y parametrizan los valores de las consultas.

El build valida enlaces internos, fragmentos, imágenes, CSS/JS, idioma y encabezados antes de reemplazar `dist/`. Si hay un error de datos o plantilla, el sitio anterior se conserva. No copia la base, JSON, Markdown, scripts ni respaldos a `dist/`.

Pruebas opcionales de navegador, sin añadir dependencias al sitio publicado:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-checks.txt
.\.venv\Scripts\python.exe tests/check_browser.py --channel chrome
.\.venv\Scripts\python.exe tests/check_browser.py --channel msedge
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.checks\browsers"
# Si faltan los navegadores de prueba:
.\.venv\Scripts\python.exe -m playwright install firefox webkit
.\.venv\Scripts\python.exe tests/check_browser.py --channel firefox
.\.venv\Scripts\python.exe tests/check_browser.py --channel webkit
```

Se recorren las páginas a 360, 390, 768, 1366 y 1920 px, bajo una subruta de repositorio. Las selecciones de los filtros se basan en las fichas actuales de ejemplo: adapte esa prueba cuando las sustituya por datos reales. WebKit no sustituye una prueba en Safari sobre un dispositivo Apple real. Informes y capturas se guardan en `.checks/`.

## GitHub Pages y actualizaciones

Publique el contenido de **`ministerio-la-verdad` como raíz de un repositorio público**. En GitHub, seleccione **Settings → Pages → Source → GitHub Actions**. No necesita un dominio pagado ni servicios externos. Consulte la [guía oficial de GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

El workflow existente ahora verifica `data/iglesia.db` antes de probar y generar. Obtiene la URL real de Pages y publica exclusivamente `dist/`.

**Deben versionarse** `data/iglesia.db`, `content/`, `assets/`, plantillas, código, pruebas y workflow. La base no está ignorada. `backup/`, `.venv/`, `.checks/`, `.vscode/`, cachés, archivos temporales SQLite y `dist/` se excluyen. Cierre los editores SQLite antes de versionar; mantenga el modo de diario por defecto de las herramientas del proyecto, sin activar WAL para esta base compartida como archivo.

Flujo habitual, con Git instalado y remoto configurado:

```powershell
python scripts/backup_db.py
# Editar con admin.py y/o modificar Markdown; luego:
python scripts/verificar_db.py
python build.py
git add data/iglesia.db content assets
git status
git commit -m "Actualizar contenido público"
git push
```

Incluya también código o plantillas si los modificó. GitHub Actions instalará dependencias, verificará la base, ejecutará pruebas y generará el sitio. No reinicializa ni remigra datos en cada despliegue. Los cambios de SQLite son binarios: evite editar simultáneamente la base en ramas distintas; coordine esas ediciones y conserve respaldos.

La rama del workflow es `main`. No se encontró Git ni GitHub CLI en este equipo y todavía no se proporcionó un repositorio de destino; por ello no se ha publicado en Internet. Cuando Git esté disponible, inicialice el repositorio desde esta carpeta, revise `git status`, cree el commit inicial y configure su remoto.

Para activar indexación y quitar el aviso de preparación, edite la fila `id = 1` de `configuracion`: `url_sitio` debe ser la URL real HTTPS y `publicado` debe valer 1. Manténgalo en 0 mientras falte contenido oficial. Canonical, Open Graph, sitemap y robots se conservan. Sin URL pública, la vista previa no inventa canonical ni entradas de sitemap. Las rutas relativas siguen funcionando en `https://usuario.github.io/nombre-repositorio/`.

## Privacidad y extensiones

La base del repositorio debe contener **exclusivamente información apta para publicación**, aunque algunos registros estén inactivos. No almacene credenciales, teléfonos privados, listas de miembros, datos financieros ni información de menores. Si aparecen necesidades administrativas, use una base separada fuera de este repositorio y fuera del generador público.

La migración encontró solo ejemplos, textos pendientes y configuración pública. No se detectó información privada. Los datos técnicos de migración incluyen huellas y rutas relativas de respaldo, sin credenciales.

Se revisaron las extensiones: Python y Pylance ya están instaladas. No se instaló ninguna extensión adicional. Un visor SQLite no es obligatorio porque `admin.py` permite revisar y modificar datos. Live Server tampoco es necesario; se utiliza `http.server` de Python.

Pendiente antes del lanzamiento: aportar contenido aprobado, sustituir los ejemplos, configurar el repositorio y comprobar el despliegue real y Safari en un dispositivo Apple.

## Actualización automática en Hostinger

Inicio y Predicaciones muestran seis videos del ministerio: tres recientes de cada canal configurado.
La tarea PHP del hosting sustituye los anteriores cada hora cuando hay novedades.
Consulte [instalación y comprobación](AUTOMATIZACION_PREDICACIONES.md).
Se retiró el bloque del video de presentación de Inicio. Cada predicación se reproduce dentro de la página.
Los resúmenes del contenido y las citas con minuto requieren configurar Gemini como indica la guía.

### Abrir la vista previa con videos

Haga doble clic en `VER PAGINA.cmd` y mantenga su ventana abierta. El navegador
abrirá una dirección `http://127.0.0.1:…/index.html`. No abra `dist/index.html`
con doble clic: `file://` bloquea la lectura de la lista de predicaciones.
Pulse Ctrl+C en la ventana de la vista previa para detenerla.
El servidor solo escucha en su equipo y sirve la carpeta `dist/`; no ejecuta PHP.
La renovación automática de los canales requiere el cron de Hostinger.

## Actividades vigentes y congregaciones

Las actividades con fecha se muestran hasta terminar ese día en la zona horaria
de la congregación (Chile o Ecuador). Las futuras permanecen visibles. El navegador
revisa el vencimiento al abrir la página, cada minuto y al regresar a la pestaña;
no requiere republicar el sitio ni ejecutar un cron. El generador también omite
las actividades que ya vencieron. Los registros se conservan en SQLite.
Las predicaciones, las fotografías y los cultos semanales sin fecha de término
no caducan. Para una serie temporal en `agenda_semanal.ini`, use
`hasta = AAAA-MM-DD`; el estudio de octubre a diciembre vence el 31-12-2026.

Para importar datos públicos del Excel, ejecute:
`python scripts/importar_congregaciones_excel.py --archivo Congregaciones/INFO_CONGREGACIONES.xlsx`.
Lee congregaciones y horarios, crea respaldo y busca las imágenes `Interior…`
y `Encargados…` en la carpeta de cada ciudad. Conserva retratos ya configurados.
Después genere el sitio con `VER PAGINA.cmd` o `python build.py`.
Los nombres de encargado y esposa aparecen bajo el retrato como pie de foto.
