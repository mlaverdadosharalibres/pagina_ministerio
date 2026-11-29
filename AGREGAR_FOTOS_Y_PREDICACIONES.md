# Encargado y esposa de cada congregación

Los nombres de los encargados se mantienen en la ficha de cada congregación.
El nombre de su esposa y la fotografía se configuran en `content/encargados.json`,
usando como clave el identificador de la congregación (`ID_IGLESIA` del Excel).
Ambato usa `1`; las congregaciones anteriores conservan `santiago-chile` y `ecuador`.

1. Copie la foto a `assets/images/encargados/`, por ejemplo `1.jpeg`.
2. Agregue o edite la entrada correspondiente en `content/encargados.json`:

```json
{
  "1": {
    "esposa": "Marcia Yolanda Chadan Vilañas",
    "foto": "assets/images/encargados/1.jpeg"
  }
}
```

Para otra congregación, agregue una entrada con su propio identificador, separada
por una coma. Use `""` si falta el nombre o la fotografía: los campos vacíos no se
muestran. La fotografía es independiente de la imagen del templo y se presenta
completa, sin recortes. Guarde los cambios y ejecute `VER PAGINA.cmd`.

Ambato utiliza actualmente `assets/images/encargados/1-profesional.png`, una versión
retocada con IA a partir de `1.jpeg` (el original se conserva). La portada del
templo es `assets/images/congregaciones/ambato-interior.jpeg`, tomada de
`INTERIOR-1.jpeg`. Para volver al retrato original, cambie el campo `foto` a
`assets/images/encargados/1.jpeg`.

El Excel original no se publica ni se importa automáticamente al abrir la página.
Sus cambios deben incorporarse a la base del proyecto; `DIRECCION` contiene la
dirección escrita y `LINK_MAPS` puede contener una URL HTTPS o el texto para buscar
en Maps. Los horarios se relacionan mediante `ID_IGLESIA`.

# Fotos del servicio en hospitales

1. Copie las fotos a `assets/images/fotos`. Use nombres sencillos, por ejemplo `hospitales-01.jpg` y `hospitales-02.jpg`.
2. Abra `content/vida-congregacional/misericordia-hospitales/galeria.md`.
3. Agregue una línea por foto con este formato, usando el nombre y la extensión reales:

```markdown
![Servicio del Cuerpo de Misericordia en hospitales](assets/images/fotos/hospitales-01.jpg)

![Compartiendo el mensaje de salvación](assets/images/fotos/hospitales-02.jpg)
```

Agregue las líneas después de copiar las imágenes: la construcción comprueba que existan. Puede escribir una descripción debajo de cada foto. La sección Galería aparece cuando este archivo contiene información.

# Más predicaciones

En `predicaciones.ini` hay tres bloques comentados listos para completar. Quite el `# ` de las líneas de un bloque cuando tenga el título y el enlace del video; complete sus datos reales. No quite el `#` de las instrucciones.

- `titulo` y `youtube` son obligatorios. Pegue el enlace de un video, no del canal.
- `predicador`, `texto_biblico`, `descripcion` y `fecha` son opcionales. La fecha admite DD-MM-AAAA.
- Deje `imagen` vacío para usar el logotipo institucional sin conexiones a YouTube. Para una imagen propia, cópiela a `assets/images/fotos` y escriba su nombre con extensión.
- Cada bloque debe tener un identificador distinto entre corchetes.
- Un bloque incompleto debe seguir comentado, incluso si tiene `publicado = 0`.

# Agenda semanal

Edite `agenda_semanal.ini` para cambiar las reuniones. Allí están los dos estudios bíblicos, el evangelismo y la oración. El período octubre–diciembre de 2026 corresponde únicamente al estudio de los sábados. Los servicios de Vida congregacional se administran por separado.

# Ver y compartir los cambios

Guarde los archivos y ejecute `VER PAGINA.cmd`. Después suba la carpeta `dist` al apartado Deploys del mismo proyecto de Netlify para actualizar el enlace existente.
