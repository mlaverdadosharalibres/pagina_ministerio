# Información pendiente para completar la página

Revisión del 28 de octubre de 2026, basada en SQLite, los archivos INI y los textos
del proyecto. Esta lista no cambia los datos ni publica el sitio.
Las redes, fotografías y actividades se incorporan si existen; no es necesario
crear perfiles ni inventar información para completar casillas.

## 1. Textos institucionales — prioridad alta

- [ ] Historia oficial: inicio del ministerio, lugar de origen, fundadores y
  acontecimientos importantes, con las fechas que se conozcan.
- [ ] Misión: texto aprobado sobre el propósito del ministerio.
- [ ] Visión: texto aprobado sobre sus objetivos y dirección futura.
- [ ] Declaración de fe oficial, correspondiente a su identidad evangelística
  pentecostal trinitaria.
- [ ] Ampliar, si se desea, la presentación de bienvenida: actualmente es una frase genérica.

Dónde se incorpora: `content/historia.md`, `content/mision.md`,
`content/vision.md`, `content/fe/001.md` y `content/nosotros.md`.

## 2. Contacto general del ministerio — prioridad alta

- [ ] Al menos un medio oficial de contacto para consultas: correo, teléfono o WhatsApp.
- [ ] En los números, incluir el código del país.
- [ ] Breve texto de contacto: a quién dirigirse o qué consultas se reciben.
- [ ] Redes institucionales generales, si existen y son distintas de las del pastor
  y de la congregación de Santiago.

Actualmente no hay correo, teléfono ni WhatsApp general. Las redes personales del
pastor ya están identificadas por separado y no se deben presentar como redes
institucionales sin confirmación.

Dónde se incorpora: contactos generales en SQLite; redes institucionales en
`enlaces.ini`, bloque `[ministerio]`. El INI actual no ofrece campos para correo,
teléfono ni WhatsApp: esos valores se cargan en la tabla `contactos` mediante el
administrador local.

## 3. Congregación de Quito — prioridad alta

- [ ] Nombre del pastor o encargado.
- [ ] Dirección escrita completa, aunque ya haya enlace al mapa.
- [ ] Provincia o región para completar la ubicación.
- [ ] Días, horas y nombre de cada culto o reunión.
- [ ] Un medio de contacto oficial disponible.
- [ ] Fotografía representativa, si se dispone de ella.
- [ ] Redes sociales propias, si existen.
- [ ] Presentación más detallada de la congregación, si se desea.

Ya están cargados: nombre, país, ciudad, descripción básica y enlace a Google Maps.
Dónde se incorpora: bloque `[ecuador]` de `enlaces.ini`; contactos
en SQLite. El identificador técnico se conserva aunque contenga la palabra «ejemplo».

## 4. Congregación de Santiago — completar contacto

- [ ] Correo, teléfono o WhatsApp de atención, según los medios disponibles.
- [ ] Otras redes propias, únicamente si existen.
- [ ] Presentación ampliada, opcional.

Ya están cargados: Pastor Hugo Albornoz, Roberto Espinoza 1385, región Metropolitana,
ciudad y país, mapa, fotografía y Facebook. Horarios registrados: martes y jueves
a las 19:30; domingo a las 11:00. No hace falta volver a entregar estos datos salvo
que deban corregirse.

Dónde se incorpora: bloque `[santiago-chile]` de `enlaces.ini`; contactos
en SQLite.

## 5. Pastores y autoridades

- [ ] Fotografía de presentación del Pastor Hugo Albornoz.
- [ ] Breve reseña de su labor o trayectoria para ampliar la presentación actual.
- [ ] Si existen otras autoridades que deban figurar: nombre, cargo,
  congregación o responsabilidad y breve presentación; foto opcional.
- [ ] Incorporar la presentación pastoral también en «Nosotros»: esa sección
  todavía está vacía aunque el pastor principal ya aparezca en «Contacto».

Ya están cargados el nombre y cargo del pastor principal, una descripción breve
y sus enlaces de YouTube y Facebook. No se necesitan nuevamente.
Dónde se incorpora: `[pastor_principal]` en `enlaces.ini` para Contacto; tabla
`pastores` y sus relaciones para la sección Nosotros.

## 6. Vida congregacional

Actualmente solo hay una ficha de ejemplo. Para cada labor recurrente que exista:

- [ ] Nombre de la labor o reunión.
- [ ] Descripción breve de lo que se hace y a quién está dirigida.
- [ ] Congregación o congregaciones donde se realiza.
- [ ] Días, horarios y responsable público, si corresponde.
- [ ] Fotografía representativa, opcional.
- [ ] Para ampliar después: galería, relatos de encuentros realizados e información complementaria.

Jóvenes, Dorcas, Escuela Dominical, visitas hospitalarias y formación bíblica son
posibilidades, no actividades confirmadas del ministerio. Solo incluir las que
realmente se desarrollen.
Dónde se incorpora: catálogo en SQLite y ampliaciones en
`content/vida-congregacional/<identificador>/`, según su `LEEME.md`.

## 7. Actividades especiales

Actualmente solo hay un evento de ejemplo. Si hay un evento confirmado, reunir:

- [ ] Nombre del encuentro.
- [ ] Fecha y hora local.
- [ ] Congregación organizadora y lugar; indicar dirección si difiere del templo.
- [ ] Descripción, destinatarios e indicaciones necesarias para asistir.
- [ ] Afiche o fotografía, si existe.

Si aún no hay eventos confirmados, no falta una fecha que deba inventarse:
corresponde mostrar la sección sin anuncios. Se carga en la tabla `actividades`.

## 8. Galería — ampliación opcional

- [ ] Fotografías seleccionadas para mostrar públicamente.
- [ ] Título y breve descripción de cada foto.
- [ ] Congregación a la que pertenece.
- [ ] Texto alternativo: una frase que explique qué se ve.

La galería general está vacía. La foto de Santiago y la portada del video ya
existen, pero no están registradas como entradas de esta galería.
Dónde se incorpora: archivos dentro de `assets/` y fichas en la tabla `galeria`.

## 9. Predicaciones — ya hay una ficha real completa

Ya está cargada «¡Tú debes decidir: seguir en el pecado o volverte a Dios!», del
Pastor Hugo Albornoz, del 23 de octubre de 2026, con referencia bíblica, descripción,
congregación, enlace a YouTube e imagen propia. No requiere datos adicionales.

Para agregar más videos, reunir:

- [ ] Título y enlace al video individual de YouTube.
- [ ] Congregación, si difiere de la predeterminada en el archivo.
- [ ] Opcionales: predicador, referencia bíblica, fecha y descripción.
- [ ] Imagen propia solo si se prefiere a la miniatura automática.

Se cargan en `predicaciones.ini`. No se necesita categoría, archivo de audio ni
clave API. Sigue activa una ficha de ejemplo independiente: retirarla de la vista
es una tarea de limpieza, no información pendiente.

## 10. Coherencia y preparación para publicar

- [ ] Unificar el nombre escrito del ministerio. La indicación anterior fue
  «Ministerio La Verdad Os Hará Libre», pero el INI actual dice
  «Ministerio Evangelístico la Verdad Os Hará Libres»; el texto SEO conserva
  la primera variante. Revisar esta diferencia antes de uniformar los textos.
- [ ] Ocultar o sustituir las fichas de ejemplo de predicaciones, vida congregacional
  y actividades. No se necesita completar contenido ficticio.
- [ ] Cuando se vaya a publicar, definir la dirección pública final del sitio.
  Puede ser una dirección gratuita; no exige comprar un dominio.
- [ ] Revisar los contenidos finales y después cambiar el estado de preparación.

El logo y el favicon ya están incorporados. La URL pública aún está vacía y el
sitio está marcado como no publicado. Estos son pasos de preparación, no datos
necesarios para seguir revisando la página localmente.

## Orden sugerido para recopilar

1. Historia, misión, visión y declaración de fe.
2. Contacto general y datos faltantes de Quito.
3. Contacto de Santiago y presentación pastoral.
4. Labores recurrentes y eventos confirmados.
5. Fotografías y nuevas predicaciones, cuando haya material.
6. Unificación del nombre, limpieza de ejemplos y preparación de publicación.
