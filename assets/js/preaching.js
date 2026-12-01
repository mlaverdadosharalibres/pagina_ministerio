"use strict";
// Solo se carga el reproductor al pulsar; al abrir otro se detiene el anterior.
let activePreachingPlayer = null;
function playPreaching(button, id, title, seconds = 0) {
  if (activePreachingPlayer?.frame.isConnected) {
    activePreachingPlayer.frame.replaceWith(activePreachingPlayer.button);
  }
  const frame = document.createElement('iframe');
  frame.src = `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0&start=${seconds}`;
  frame.title = title;
  frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
  frame.allowFullscreen = true;
  frame.referrerPolicy = 'strict-origin-when-cross-origin';
  button.replaceWith(frame);
  frame.focus();
  activePreachingPlayer = {button, frame};
}
// El navegador lee una lista generada por Hostinger, nunca consulta el canal.
document.querySelectorAll('[data-preaching-list]').forEach(async (section) => {
  const grid = section.querySelector('[data-preaching-grid]');
  const status = section.querySelector('[data-preaching-status]');
  const search = section.querySelector('[data-preaching-search]');
  try {
    const response = await fetch('api/preaching-feed.json', {cache: 'no-store'});
    if (!response.ok) throw new Error('Lista no disponible');
    const data = await response.json();
    if (data.schema_version !== 2 || !Array.isArray(data.videos) || data.videos.length !== 6 ||
        new Set(data.videos.map(v => v.id)).size !== 6 || data.videos.some(v => !/^[\w-]{11}$/.test(v.id) || typeof v.title !== 'string' || !v.title.trim() || !Number.isFinite(Date.parse(v.published)))) throw new Error('Lista inválida');
    const fragment = document.createDocumentFragment();
    data.videos.sort((a, b) => Date.parse(b.published) - Date.parse(a.published)).forEach(video => {
      const card = document.createElement('article');
      card.className = 'predicacion-card video-card';
      card.id = `youtube-${video.id}`;
      const player = document.createElement('div');
      player.className = 'preaching-player';
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'preaching-play-button';
      button.setAttribute('aria-label', `Reproducir aquí: ${video.title}`);
      button.addEventListener('click', () => playPreaching(button, video.id, video.title));
      const thumbnail = document.createElement('div');
      thumbnail.className = 'video-thumbnail';
      const img = document.createElement('img');
      img.src = `https://i.ytimg.com/vi/${video.id}/hqdefault.jpg`;
      img.alt = ''; img.width = 480; img.height = 360; img.loading = 'lazy'; img.referrerPolicy = 'no-referrer';
      img.addEventListener('error', () => { img.src = 'assets/images/identidad/logo-transparente.png'; img.classList.add('is-institutional'); }, {once: true});
      const play = document.createElement('span');
      play.className = 'video-play'; play.textContent = '▶'; play.setAttribute('aria-hidden', 'true');
      thumbnail.append(img, play);
      const title = document.createElement(section.dataset.heading || 'h2');
      title.textContent = video.title;
      const action = document.createElement('span');
      action.className = 'preaching-play-label'; action.textContent = 'Reproducir aquí';
      button.append(thumbnail, action);
      player.append(button);
      const summary = document.createElement('p');
      summary.className = 'preaching-summary';
      summary.textContent = typeof video.summary === 'string' && video.summary.trim() ? video.summary : `Tema del mensaje: ${video.title}`;
      const fallback = document.createElement('a');
      fallback.className = 'text-link';
      fallback.href = `https://www.youtube.com/watch?v=${video.id}`;
      fallback.target = '_blank'; fallback.rel = 'noopener noreferrer';
      fallback.textContent = 'Si el video no se reproduce, abrir en YouTube';
      const meta = document.createElement('p'); meta.className = 'meta';
      const date = document.createElement('time'); date.dateTime = video.published;
      date.textContent = new Intl.DateTimeFormat('es-CL', {dateStyle: 'long', timeZone: 'America/Santiago'}).format(new Date(video.published));
      meta.append(date);
      const scripture = document.createElement('p');
      scripture.className = 'preaching-scripture';
      const references = Array.isArray(video.references) ? video.references.filter(r => r && typeof r.reference === 'string') : [];
      if (references.length) {
        scripture.append('Cita bíblica: ');
        references.forEach((reference, index) => {
          if (index) scripture.append(' · ');
          scripture.append(reference.reference);
          if (reference.source === 'video' && Number.isInteger(reference.seconds) && reference.seconds >= 0) {
            const seek = document.createElement('button');
            seek.type = 'button'; seek.className = 'scripture-seek';
            seek.textContent = `Escuchar ${Math.floor(reference.seconds / 60)}:${String(reference.seconds % 60).padStart(2, '0')}`;
            seek.setAttribute('aria-label', `Escuchar ${reference.reference} en el video`);
            seek.addEventListener('click', () => {
              playPreaching(button, video.id, video.title, reference.seconds);
            });
            scripture.append(' ', seek);
          }
        });
      } else {
        scripture.textContent = video.analysis_status === 'complete' ? 'No se identificó una cita bíblica explícita en el video.' : 'Cita bíblica pendiente de confirmar.';
      }
      card.append(player, title, scripture, summary, meta, fallback); fragment.append(card);
    });
    grid.replaceChildren(fragment);
    const checked = new Date(data.updated_at);
    const age = Date.now() - checked.getTime();
    const freshness = Number.isFinite(age) && age > 86400000 ? 'La actualización está demorada; mostramos la última lista disponible.' : 'Seis predicaciones recientes del ministerio.';
    status.textContent = freshness;
    if (search) {
      section.querySelector('[data-preaching-search-controls]').hidden = false;
      search.addEventListener('input', () => {
        const normalize = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('es');
        let count = 0;
        for (const card of grid.children) {
          card.hidden = !normalize(card.querySelector('h2').textContent).includes(normalize(search.value.trim()));
          if (!card.hidden) count++;
        }
        status.textContent = search.value.trim() ? `${count} resultados` : freshness;
      });
    }
  } catch (_) {
    status.textContent = 'No pudimos cargar las predicaciones. Intente recargar la página en unos minutos.';
  }
});
