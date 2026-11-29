# Identidad visual — 9 de octubre de 2026

Actualización del sitio existente a **Ministerio La Verdad Os Hará Libre**.

Corrección confirmada por el usuario: este es el nombre institucional;
**evangelística pentecostal trinitaria** es su denominación, no parte del nombre.
El emblema y la cita bíblica conservan sus textos originales.
Se conservan Python, SQLite, Jinja2, Markdown, JavaScript, las diez páginas, los
filtros y las rutas. No se añadieron dependencias de ejecución ni servicios externos.

## Logotipo

- Archivo utilizado: `assets/images/identidad/logo-transparente.png`, PNG RGBA,
  1672 × 1544 px, proporciones originales, integrado en encabezado, portada y pie.
- Original intacto: `backup/identidad/logo-original.png`.
- SHA-256 del original: `FE81DC0A9583FCFA51E6CAAD96E89DA27654DCD1BF93ABCCC8C9AC22B800F270`.
- Procedimiento reproducible: `scripts/preparar_logo.ps1`, mediante System.Drawing
  de Windows, solo durante desarrollo. Una inundación desde el perímetro identifica
  blancos externos y una máscara elimina el marco rectangular del archivo.
  Se conservan los blancos interiores; únicamente se descontamina el borde externo
  contra el blanco original y se calcula alfa parcial para suavizarlo.
- Resultado: 684 574 píxeles completamente transparentes y 5 011 con alfa parcial.
  Todos los píxeles opacos conservan exactamente los RGB originales; las cuatro
  esquinas son transparentes. El dibujo llega a los límites originales: no se
  recortaron cintas ni se forzó un recorte adicional que eliminara detalles.
- Inspección en claro, oscuro y pastel: `.checks/logo-fondos-favicon.png`.
  No se usa mezcla CSS, fondo falso, sombra ni marco.
- No se vectorizó el emblema: su ilustración detallada no admite una conversión
  automática simple que garantice fidelidad. El SVG del favicon es una derivación
  simplificada, no una supuesta versión vectorial del logo completo.

Se probó la herramienta integrada de edición de imágenes en modo edición con
transparencia. Se descartó su resultado por alterar los tonos del original; no se
incluyó en los recursos publicados. La instrucción utilizada fue eliminar solo el
fondo blanco y marco externo, preservar exactamente composición, colores, textos,
Biblia, manos, cadenas, globo, cintas y blancos internos, sin redibujar ni recolorear.
La versión final procede exclusivamente del original y la máscara determinista.

## Colores

Se contaron los RGB de los píxeles opacos del original usando la máscara externa,
excluyendo el fondo retirado. El azul `#384F95` aparece 26 504 veces; también destacan
`#303E76` (20 356) y `#2F3B6B` (19 596). El dorado `#E1C88A` aparece 12 884 veces
en el original. Las variaciones pastel se eligieron a partir de estas familias.

| Uso | HEX |
| --- | --- |
| Primario azul | `#384F95` |
| Azul profundo / títulos | `#2F3B6B` |
| Secundario pastel | `#EDF0F8` |
| Acento dorado | `#E1C88A` |
| Dorado oscuro para texto | `#77602D` |
| Fondo principal | `#FDFCF9` |
| Fondo cálido alternativo | `#F7F4EB` |
| Texto principal | `#29324A` |
| Texto secundario | `#555F76` |
| Separadores | `#D5D9E3` |

Los tokens se centralizan en `assets/css/styles.css`. Los fondos claros predominan;
el azul intenso se reserva para encabezados, enlaces, botones y la franja superior.
Los pares de texto estático medidos van de 5,27:1 a 12,41:1. Se conserva foco visible.
Esta comprobación no equivale a una auditoría completa de accesibilidad y excluye
las letras incorporadas en la imagen institucional.

## Textos y vida congregacional

Se actualizaron nombre y descripción SEO en SQLite, título principal exacto,
Open Graph, navegación, encabezados, textos institucionales, enlaces y alternativas
de imágenes. Los nombres técnicos `iglesia.db`, variables y carpetas se conservan.
No se alteraron el lema bíblico, los textos doctrinales ni las letras del emblema.

`ministerios.html` se presenta como **Vida congregacional**, con tarjetas de labores
recurrentes y anclas estables por identificador. El catálogo, las fotografías
representativas y las relaciones con congregaciones continúan en SQLite.
Información complementaria, galería e historial son bloques Markdown opcionales
por ficha, cargados por `site_builder/congregational_life.py`.
Los archivos ausentes o vacíos no producen paneles vacíos.
La guía de carga está en `content/vida-congregacional/LEEME.md`.
`actividades.html` conserva los eventos especiales y su agenda; ambas secciones
se enlazan sin duplicar registros. No se inventaron reuniones, fechas ni fotografías.

## Favicon

La Biblia abierta y los eslabones rotos del emblema se simplificaron en un símbolo
sin texto ni fondo. Se reemplazó el anterior icono de cruz.

- `assets/icons/favicon.svg`
- `assets/icons/favicon.ico` (imágenes de 16 y 32 px)
- `assets/icons/favicon-16x16.png`
- `assets/icons/favicon-32x32.png`
- `assets/icons/apple-touch-icon.png` (180 px)

`scripts/preparar_favicon.py` rasteriza el SVG con el Playwright ya disponible para
pruebas. No se requiere para generar ni publicar el sitio. `templates/base.html`
incluye formatos, tamaños y versión `?v=20261009` para invalidar referencias antiguas.
El favicon se inspeccionó a 16 y 32 px; una pestaña abierta antes del cambio puede
necesitar recarga o cierre y reapertura.

## Archivos y verificaciones

Modificados: `build.py`, `data/iglesia.db`, `content/nosotros.md`,
`assets/css/styles.css`, `assets/icons/favicon.svg`, `README.md`,
`tests/check_browser.py` y las plantillas `base`, `index`, `nosotros`, `congregacion`,
`ministerios`, `actividades`, `galeria` y `contacto`.
Nuevos: PNG transparente y formatos de favicon, dos scripts de preparación gráfica,
`site_builder/congregational_life.py`, guía editorial, este informe,
`tests/test_congregational_life.py` y `tests/check_identity.py`.
Se regeneró `dist/`; no se publica la base, los respaldos ni los originales Markdown.

Antes de editar se respaldaron SQLite y los textos en
`backup/database/iglesia_20261009_223452_672356_7d521f48/`.
Las dieciséis tablas conservan todos sus registros y relaciones.

- Construcción: diez páginas generadas y enlaces locales verificados.
- Pruebas unitarias: 49 aprobadas, incluyendo bloques opcionales, visibilidad,
  Markdown, rutas seguras, migración, respaldos y conservación del sitio anterior.
- Integridad SQLite: `ok`, claves foráneas activas, cero relaciones huérfanas.
- Identidad: metadatos, título, referencias de iconos y contraste estático correctos.
- Diseño: menú adaptable, navegación de escritorio ajustada, logotipo proporcional,
  galerías fluidas y comprobación de desbordamientos de 320 a 1920 px.
- Navegadores: Chrome, Edge, Firefox y WebKit aprobaron 80 combinaciones cada uno
  (10 páginas × 8 anchos: 320, 360, 390, 768, 900, 1024, 1366 y 1920 px).
  Cero errores JavaScript/HTTP; imágenes, filtros, menú, apertura local y contenido
  sin JavaScript correctos. Informes: `.checks/navegador-*.json`.
  Firefox se ejecutó fuera del aislamiento porque dentro no podía crear una pestaña.
  En WebKit para Windows, el salto al contenido se comprobó con foco programático
  y Enter; el recorrido Tab se verificó en los otros tres. WebKit no sustituye una
  prueba en un dispositivo físico con Safari/iOS.

Comandos desde esta carpeta:

```powershell
.\.venv\Scripts\python.exe build.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scripts/verificar_db.py
.\.venv\Scripts\python.exe tests/check_identity.py
.\.venv\Scripts\python.exe tests/check_browser.py --channel chrome
```

No existe una configuración de lint independiente en este proyecto. Las fichas de
ejemplo y los pendientes oficiales se mantienen señalados. No se publicó el sitio.
