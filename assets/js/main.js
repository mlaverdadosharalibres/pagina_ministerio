/* Mejora progresiva: el contenido y los enlaces funcionan sin JavaScript. */
"use strict";

const menuButton = document.querySelector(".menu-toggle");
const navigation = document.querySelector("#navegacion");
const desktop = window.matchMedia("(min-width: 900px)");

if (menuButton && navigation) {
  menuButton.hidden = false;
  const closeMenu = () => {
    menuButton.setAttribute("aria-expanded", "false");
    navigation.hidden = !desktop.matches;
  };
  menuButton.addEventListener("click", () => {
    const open = menuButton.getAttribute("aria-expanded") !== "true";
    menuButton.setAttribute("aria-expanded", String(open));
    navigation.hidden = !open;
  });
  navigation.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !desktop.matches) {
      closeMenu();
      menuButton.focus();
    }
  });
  desktop.addEventListener("change", closeMenu);
  closeMenu();
}

const normalize = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase("es");

document.querySelectorAll("[data-filter-group]").forEach((group) => {
  const controls = group.querySelector("[data-filter-controls]");
  const select = group.querySelector("[data-filter]");
  const search = group.querySelector("[data-search]");
  const cards = [...group.querySelectorAll("[data-filter-item]")];
  const count = group.querySelector("[data-count]");
  const empty = group.querySelector("[data-no-results]");
  if (!controls || !search || !count || !empty) return;
  controls.hidden = false;
  const update = () => {
    const query = normalize(search.value.trim());
    let visible = 0;
    cards.forEach((card) => {
      const matchesCategory = !select || !select.value || card.dataset[select.dataset.filter] === select.value;
      const matchesText = normalize(card.dataset.searchText || card.textContent).includes(query);
      card.hidden = !(matchesCategory && matchesText);
      if (!card.hidden) visible += 1;
    });
    count.textContent = `${visible} ${visible === 1 ? "resultado" : "resultados"}`;
    empty.hidden = visible !== 0 || cards.length === 0;
  };
  if (select) select.addEventListener("change", update);
  search.addEventListener("input", update);
  update();
});

// Carpetas dentro del documento: conserva enlaces directos y Atrás/Adelante.
document.querySelectorAll('[data-folder-browser]').forEach((browser) => {
  const directory = browser.querySelector('[data-folder-directory]');
  const panels = [...browser.querySelectorAll('[data-folder-panel]')];
  if (!directory || !panels.length) return;
  browser.querySelectorAll('[data-folder-back]').forEach((nav) => { nav.hidden = false; });
  const showLocation = (moveFocus = false) => {
    let id;
    try { id = decodeURIComponent(window.location.hash.slice(1)); } catch { id = ''; }
    const target = id ? document.getElementById(id) : null;
    const selected = panels.find((panel) => target && panel.contains(target));
    directory.hidden = Boolean(selected);
    panels.forEach((panel) => { panel.hidden = panel !== selected; });
    if (moveFocus) {
      const heading = (selected || directory).querySelector('h2');
      heading.focus({ preventScroll: true });
      heading.scrollIntoView({ block: 'start' });
    }
  };
  window.addEventListener('hashchange', () => showLocation(true));
  showLocation(Boolean(window.location.hash));
});

// La tarjeta sigue disponible si no carga su imagen local.
document.querySelectorAll('img[data-fallback]').forEach((img) => {
  const fallback = () => {
    const source = img.dataset.fallback;
    if (!source) return;
    delete img.dataset.fallback;
    img.classList.add('is-institutional');
    img.src = source;
  };
  img.addEventListener('error', fallback);
  img.addEventListener('load', () => {
    if (img.naturalWidth <= 120) fallback();
  });
  if (img.complete && (!img.naturalWidth || img.naturalWidth <= 120)) fallback();
});
