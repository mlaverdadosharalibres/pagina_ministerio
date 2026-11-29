# Verificación de la entrega

Fecha: 29 de septiembre de 2026. Verificación posterior a la migración. Entorno: Windows, Python 3.12.4, SQLite 3.53.4, Jinja2 3.1.6 y Markdown 3.11.

## Resultado generado

- 10 páginas: 8 secciones principales y 2 fichas de congregación de ejemplo.
- 17 archivos publicados, menos de 70 KB en total, sin comprimir.
- `dist/` contiene exclusivamente HTML, recursos públicos y archivos SEO; no incluye SQLite, JSON, Markdown, plantillas, pruebas, entornos ni credenciales.
- Generación correcta con `python build.py`, usando SQLite y Markdown; caracteres españoles conservados.
- Enlaces internos, fragmentos, CSS, JavaScript, imágenes, idioma y encabezado principal verificados automáticamente.
- Servidor local comprobado mediante HTTP 200 para Inicio y la hoja de estilos.
- Permisos de Windows corregidos y comprobados: `dist/` hereda los permisos normales del proyecto y puede leerse desde el usuario fuera del entorno de trabajo restringido.

## Pruebas del generador

**45 pruebas aprobadas** con `python -m unittest discover -s tests -v`. Se conservan las 20 pruebas originales y se añaden 25 de SQLite, migración, administración y Markdown:

- JSON incorrecto, archivo ausente, campos obligatorios y tipos incorrectos.
- Título de predicación y nombre de congregación obligatorios.
- Referencias a países y congregaciones inexistentes; identificadores duplicados.
- Fechas incorrectas, imágenes ausentes, rutas fuera de assets y esquemas de URL inseguros.
- Escape de HTML incluido en textos editoriales.
- Construcción con todas las listas vacías.
- Incorporación de otro país y congregación modificando únicamente JSON.
- Renderizado de fotos, autoridades, galería, horarios, contactos, audio y YouTube.
- Canonical y sitemap bajo `https://usuario.github.io/nombre-repositorio/`.
- Conservación del sitio previo al fallar la validación.
- Eliminación de páginas obsoletas al retirar una congregación.
- Detección de enlaces a archivos inexistentes.

Las pruebas adicionales comprueban igualdad completa con los JSON, copias exactas, inicialización e importación idempotentes, preservación de ediciones posteriores, rechazo de JSON desconocidos o modificados, reversión de migraciones incompletas, claves foráneas, fechas y horas, imágenes, claves de edición, parametrización de SQL, conexiones de solo lectura, respaldos consistentes únicos con Markdown, archivado seguro, build sin JSON, ausencia de base, filtrado de registros inactivos, pastores y ministerios compartidos, consultas temporales, altas directamente en SQLite, escape de Markdown, actualización de textos sin reimportación y conservación exacta de Unicode y saltos de línea.

## Integridad y preservación

La comparación campo por campo entre los originales y SQLite + Markdown fue exacta. `PRAGMA integrity_check` devuelve `ok`, `foreign_keys` devuelve 1 y `foreign_key_check` no devuelve violaciones. Las 16 tablas esperadas existen. No se detectó información privada ni se crearon relaciones a partir de textos ambiguos.

Los 10 JSON originales están respaldados y archivados. La generación final se ejecutó sin ningún JSON dentro de `data/`. Ocho páginas HTML permanecen idénticas byte a byte; dos incorporan contenedores Markdown. Los conteos y archivos modificados se detallan en [MIGRACION_SQLITE.md](MIGRACION_SQLITE.md).

## Pruebas de navegador

El servidor de pruebas publica deliberadamente bajo `/nombre-repositorio/` para comprobar la ruta de GitHub Pages. Después de la migración se repitieron las pruebas: cada navegador recorre las 10 páginas a **360, 390, 768, 1366 y 1920 px**.

| Navegador | Páginas × tamaños | Resultado |
| --- | --- | --- |
| Chrome instalado | 50 | Aprobado |
| Edge instalado | 50 | Aprobado |
| Firefox de Playwright | 50 | Aprobado |
| WebKit de Playwright | 50 | Aprobado con la salvedad de teclado indicada abajo |

Total: **200 comprobaciones de página y tamaño**. Firefox se ejecutó fuera del entorno restringido, donde su proceso de navegador pudo iniciarse correctamente.

Se comprobó ausencia de scroll horizontal accidental, un H1 por página, carga de CSS e imágenes, menú móvil y cierre con Escape, filtros de país/categoría, búsqueda tolerante a tildes, mensaje sin resultados, navegación sin JavaScript y apertura directa de `index.html` mediante `file://`. No se detectaron errores de JavaScript ni respuestas HTTP de error durante estas pruebas.

Se inspeccionaron visualmente las capturas de Inicio en escritorio y móvil. Informes JSON y capturas están en `.checks/`, excluidos del repositorio y de la publicación.

### Alcance de accesibilidad y Safari

Chrome, Edge y Firefox verificaron el salto al contenido con **Tab → Enter**. En el WebKit de pruebas para Windows, Tab sintético no avanzó a los enlaces; se verificó el mismo enlace con foco programático y Enter. No se cambió el sitio para interceptar Tab ni alterar el comportamiento nativo del navegador.

WebKit ofrece una comprobación adicional del motor de Safari, pero **no equivale a una prueba en un iPhone/iPad real**. Sigue siendo recomendable comprobarlo en esos dispositivos antes del lanzamiento. Estas pruebas tampoco sustituyen una auditoría completa con lector de pantalla.

## Publicación y contenido

El workflow de GitHub Actions verifica la base pública versionada, ejecuta pruebas y genera/publica `dist/`. Su YAML se validó localmente. El despliegue real no se ejecutó porque no se proporcionaron cuenta y repositorio de destino. No se encontró Git instalado localmente y no se creó un remoto.

Las autoridades, historia oficial, misión, visión, declaración de fe, ubicaciones, horarios, fotografías, grabaciones y contactos deben ser aportados y aprobados por el ministerio. Los ejemplos están identificados. `publicado` permanece en `false`; no se anuncian datos ficticios como oficiales.

La vista previa no inventa una URL pública: el canonical y las entradas del sitemap se completan al configurar `url_sitio`, pasar `--base-url` o desplegar mediante Actions. La prueba con una URL de repositorio confirmó esa generación.

No se probó la reproducción de una predicación real ni la entrega a un contacto real, porque no existen esos materiales o datos en la solicitud. La estructura y el renderizado de esas funciones sí se comprobaron con fixtures aislados.
