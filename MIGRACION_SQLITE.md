# Informe de migración a SQLite

Fecha: 29 de septiembre de 2026.

## Resultado

La fuente principal ahora es `data/iglesia.db`, acompañada de cinco textos Markdown en `content/`. `build.py` consulta SQLite en modo de solo lectura, mantiene las plantillas Jinja2 y publica exclusivamente `dist/`.

Se comparó la estructura completa reconstruida desde SQLite y Markdown con los **10 JSON originales**. La igualdad es exacta, incluidos textos, campos vacíos, identificadores, orden y relaciones existentes. Los archivos del respaldo también coinciden byte a byte con los originales.

No había datos nuevos reales respecto de la primera entrega: se conservaron las fichas de ejemplo y todos los marcadores pendientes. No se detectaron datos privados. No se inventaron países, personas, horarios, contactos ni publicaciones.

## Tablas y conteos finales

| Tabla | Filas | Origen o propósito |
| --- | ---: | --- |
| `configuracion` | 1 | Configuración original |
| `iglesia` | 1 | Identidad, referencias Markdown y texto de contacto general |
| `declaracion_fe` | 1 | Título y ruta del texto de fe existente |
| `paises` | 2 | Los dos países de ejemplo originales |
| `congregaciones` | 2 | Las dos fichas originales |
| `pastores` | 0 | La lista original estaba vacía |
| `pastores_congregaciones` | 0 | No se infirieron vínculos |
| `ministerios` | 1 | Ficha pendiente original |
| `ministerios_congregaciones` | 0 | No existía información de vínculos |
| `horarios` | 0 | Los horarios originales estaban vacíos |
| `contactos` | 0 | Los medios de contacto originales estaban vacíos |
| `redes_sociales` | 0 | Las listas originales estaban vacías |
| `predicaciones` | 1 | Predicación de ejemplo original |
| `actividades` | 1 | Actividad pendiente original |
| `galeria` | 0 | La galería original estaba vacía |
| `migraciones` | 1 | Control técnico de importación, no contenido inventado |

En total: **10 filas de contenido y 1 registro técnico**, más los cinco archivos Markdown. La separación relacional no corresponde uno a uno con el número de objetos JSON: el texto general de contacto se conserva en `iglesia.contacto_texto`, mientras los contactos vacíos no crean filas ficticias.

Las menciones de pastor de ambas congregaciones se conservaron íntegramente en `pastor_texto`. Son marcadores pendientes, no identificadores de personas. El migrador lo informó y dejó vacía la tabla de relaciones. Los vínculos confirmados pueden incorporarse después mediante la administración local.

## Respaldos

- Copia previa a los cambios: `backup/json_original/`.
- Originales movidos después de verificar: `backup/json_original/archivados_20260929_172109_697368_46b4ff9b/`.
- Respaldos SQLite y Markdown: `backup/database/iglesia_FECHA_HORA_IDENTIFICADOR/`.
- Documentación anterior conservada: `backup/README_json.md` y `backup/VERIFICACION_json.md`.

No se borraron JSON ni se sobrescribieron respaldos. `data/` contiene ahora la base como única fuente de datos. Los JSON que permanecen en `tests/fixtures/legacy/` son exclusivamente muestras para verificar el importador; no participan en la construcción del sitio.

## Archivos modificados

- `build.py`: carga desde SQLite y registro del filtro Markdown.
- `site_builder/data.py`: conserva validadores y separa su uso de importación legada.
- `templates/index.html` y `templates/nosotros.html`: renderizado de Markdown sin rediseño.
- `templates/congregacion.html`: sección condicional para ministerios relacionados; no aparece si no hay vínculos.
- `assets/css/styles.css`: se amplió un selector para conservar el estilo del texto de presentación.
- `requirements.txt`: se añadió Markdown, sin incluir sqlite3.
- `.github/workflows/deploy.yml`: verifica la base versionada antes de construir.
- `.gitignore`: excluye respaldos, configuración local y archivos temporales SQLite; permite `data/iglesia.db`.
- `.vscode/tasks.json`: tareas locales de administración y respaldo.
- `tests/test_content.py`: reutiliza las pruebas originales mediante importaciones de fixtures aisladas.
- `README.md` y `VERIFICACION.md`: instrucciones y evidencia actualizadas.

## Archivos nuevos principales

- `data/iglesia.db` y `content/`.
- `site_builder/schema.sql`, `database.py`, `migration.py`, `backups.py`, `admin.py` y `content.py`.
- `scripts/inicializar_db.py`, `migrar_json_a_sqlite.py`, `backup_db.py`, `verificar_db.py`, `admin.py` y `_common.py`.
- `tests/test_database.py` y fixtures de migración.
- Este informe, los respaldos y los registros de comparación en `.checks/`.

## Entorno y dependencias

Se verificaron Python 3.12.4, SQLite 3.53.4 y Jinja2 3.1.6. Se instaló **Markdown 3.11**, utilizado realmente para convertir los textos institucionales. SQLite utiliza exclusivamente `sqlite3` de Python. No se instaló motor SQL, ORM ni extensión de VS Code.

Python y Pylance ya estaban instaladas. Git y GitHub CLI no se encontraron disponibles. No se modificó ningún repositorio remoto ni se publicó el sitio durante esta migración.

## Verificación

- `PRAGMA integrity_check`: **ok**.
- `PRAGMA foreign_keys`: **1** en las conexiones de la aplicación.
- `PRAGMA foreign_key_check`: **sin filas**, ninguna relación huérfana.
- Inicialización y migración repetidas: sin duplicación ni pérdida de ediciones posteriores.
- Compilación Python y YAML del workflow: válidos.
- Generación final: **10 páginas**, con enlaces y recursos correctos, sin usar JSON en `data/`.
- **8 de las 10 páginas HTML son idénticas byte a byte** a la versión previa. Inicio y Nosotros solo cambian los contenedores necesarios para Markdown.
- JavaScript, imágenes, iconos, colores, navegación y rutas SEO conservados.
- `dist/`: 69 547 bytes; no contiene base, JSON, Markdown ni respaldos. La base fuente ocupa 147 456 bytes y no se descarga por los visitantes.

Los informes de comparación completa están en `.checks/antes_sqlite.json` y `.checks/despues_sqlite.json`. Las pruebas automatizadas y de navegador están detalladas en `VERIFICACION.md`.

## Uso y pendientes

Para editar datos: `python scripts/admin.py`. Para editar textos: abra los `.md` de `content/`. Para respaldar: `python scripts/backup_db.py`. Para generar: `python build.py`.

No quedan pasos pendientes de migración. Para el lanzamiento siguen faltando el contenido oficial y el repositorio de destino para GitHub Pages. La compatibilidad WebKit se comprobó, pero no sustituye una prueba en Safari sobre un dispositivo Apple real.
