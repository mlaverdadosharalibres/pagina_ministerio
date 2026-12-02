"use strict";
// Mantiene la vigencia de un sitio estático, sin nuevas publicaciones ni cron.
function refreshActivityDates(now = new Date()) {
  document.querySelectorAll('[data-expires-on]').forEach(item => {
    const zone = item.dataset.eventTimezone || 'America/Santiago';
    const parts = new Intl.DateTimeFormat('en', {timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit'}).formatToParts(now);
    const value = type => parts.find(part => part.type === type).value;
    const today = `${value('year')}-${value('month')}-${value('day')}`;
    item.hidden = Boolean(item.dataset.expiresOn && item.dataset.expiresOn < today);
  });
  document.querySelectorAll('[data-activity-list]').forEach(list => {
    const available = [...list.querySelectorAll('[data-activity-item]')].some(item => !item.hidden);
    const empty = list.querySelector('[data-activities-empty]');
    if (empty) empty.hidden = available;
  });
}
refreshActivityDates();
setInterval(refreshActivityDates, 60000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshActivityDates(); });
window.addEventListener('pageshow', () => refreshActivityDates());
