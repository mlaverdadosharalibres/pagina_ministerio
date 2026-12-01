<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
// Presentaciones editoriales basadas en los títulos públicos, no en transcripciones.
return [
    'QR9L5pSVq0o' => 'Evangelización en las calles de Chile, compartiendo la Palabra del Señor Jesucristo.',
    'pxPhBuznvrY' => 'Estudio bíblico sobre la conciencia y lo que las Escrituras enseñan acerca de ella.',
    'aQPQXmZiYsM' => 'Mensaje sobre la muchacha cautiva que mantuvo su fe en Dios, presentado en el aniversario de Los Ángeles.',
    'GNmm881z8sM' => 'Reflexión sobre la libertad de elegir y los peligros de tomar malas decisiones, en una jornada de evangelismo en Santiago.',
    'oZbnG1_e7cI' => 'Mensaje sobre la importancia del discernimiento espiritual y los peligros de caminar sin él.',
];
