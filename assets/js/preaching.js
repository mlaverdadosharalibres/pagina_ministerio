"use strict";
// El navegador lee una lista generada por Hostinger, nunca consulta el canal.
document.querySelectorAll('[data-preaching-list]').forEach(async (section) => {
  const grid = section.querySelector('[data-preaching-grid]');
  const status = section.querySelector('[data-preaching-status]');
  const search = section.querySelector('[data-preaching-search]');
  try {
    const response = await fetch('api/preaching-feed.json', {cache: 'no-store'});
    if (!response.ok) throw new Error('Lista no disponible');
    const data = await response.json();
    if (data.channel_id !== 'UCKsU3U9cozUSRlZLLAS9iTA' || !Array.isArray(data.videos) || data.videos.length !== 5 ||
        new Set(data.videos.map(v => v.id)).size !== 5 || data.videos.some(v => !/^[\w-]{11}$/.test(v.id) || typeof v.title !== 'string' || !v.title.trim() || !Number.isFinite(Date.parse(v.published)))) throw new Error('Lista inválida');
    const fragment = document.createDocumentFragment();
    data.videos.sort((a, b) => Date.parse(b.published) - Date.parse(a.published)).forEach(video => {
      const card = document.createElement('article');
      card.className = 'predicacion-card video-card';
      card.id = `youtube-${video.id}`;
      const link = document.createElement('a');
      link.className = 'video-link';
      link.href = `https://www.youtube.com/watch?v=${video.id}`;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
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
      action.className = 'text-link'; action.textContent = 'Ver en YouTube (otra pestaña)';
      link.append(thumbnail, title, action);
      const meta = document.createElement('p'); meta.className = 'meta';
      const date = document.createElement('time'); date.dateTime = video.published;
      date.textContent = new Intl.DateTimeFormat('es-CL', {dateStyle: 'long', timeZone: 'America/Santiago'}).format(new Date(video.published));
      meta.append('HUGO ALBORNOZ PREDICAS · ', date);
      card.append(link, meta); fragment.append(card);
    });
    grid.replaceChildren(fragment);
    const checked = new Date(data.updated_at);
    const age = Date.now() - checked.getTime();
    const freshness = Number.isFinite(age) && age > 86400000 ? 'La actualización está demorada; mostramos la última lista disponible.' : 'Los cinco videos más recientes del canal.';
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
    status.textContent = 'No pudimos cargar las predicaciones. Puede ver los últimos videos en el canal de YouTube.';
  }
});

document.querySelectorAll('[data-featured-video]').forEach(button => {
  button.hidden = false;
  button.addEventListener('click', () => {
    const frame = document.createElement('iframe');
    frame.src = 'https://www.youtube-nocookie.com/embed/yueV0lV3wPA';
    frame.title = 'Video destacado del ministerio';
    frame.allow = 'encrypted-media; picture-in-picture; fullscreen';
    frame.allowFullscreen = true;
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    button.replaceWith(frame);
  }, {once: true});
});
