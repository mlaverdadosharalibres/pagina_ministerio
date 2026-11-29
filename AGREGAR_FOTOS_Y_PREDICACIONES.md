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
