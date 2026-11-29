# Incorporar información real

El catálogo permanece en la tabla `ministerios` de `data/iglesia.db`: nombre,
descripción, foto representativa, orden y visibilidad. No cambie los identificadores
existentes. La dirección pública sigue siendo `ministerios.html#identificador`.

Para ampliar una ficha, cree una carpeta con su identificador y añada únicamente
los archivos que tengan contenido autorizado:

- `informacion.md`: información complementaria de la labor recurrente.
- `galeria.md`: fotografías locales con texto alternativo y descripción.
  Cada fotografía debe ir en un párrafo separado: `![Descripción real](assets/images/...)`.
- `historial.md`: encabezados y relatos de actividades ya realizadas, con fechas
  solo cuando estén confirmadas. No es la agenda de eventos futuros.

Los archivos son opcionales. Las secciones vacías no se muestran. No use HTML:
se aplica el mismo Markdown seguro que a los textos institucionales. Las imágenes
se guardan dentro de `assets/`; el generador verifica su existencia y los enlaces.
Los originales Markdown no se publican, solo su HTML generado.

Cultos de jóvenes, Dorcas, Escuela Dominical, visitas hospitalarias, predicaciones
al aire libre, formación bíblica y acompañamiento espiritual son posibles áreas
editoriales; incorpórelas solo cuando el ministerio confirme que corresponden.
Los eventos especiales con fecha continúan en la tabla `actividades`.
