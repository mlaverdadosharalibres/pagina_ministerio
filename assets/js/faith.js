"use strict";

const articleButtons = [...document.querySelectorAll('.article-toggle')];
function setArticle(button, open) {
  button.setAttribute('aria-expanded', String(open));
  document.getElementById(button.getAttribute('aria-controls')).hidden = !open;
  button.querySelector('.article-plus').hidden = open;
  button.querySelector('.article-minus').hidden = !open;
}
articleButtons.forEach(button => button.addEventListener('click', () => {
  const open = button.getAttribute('aria-expanded') !== 'true';
  articleButtons.forEach(other => setArticle(other, other === button && open));
  button.focus({ preventScroll: true });
  if (button.getBoundingClientRect().top < 0) button.scrollIntoView({ block: 'start' });
}));
document.querySelectorAll('.article-close').forEach(button => button.addEventListener('click', () => {
  const trigger = document.getElementById(`article-button-${button.dataset.article}`);
  setArticle(trigger, false);
  trigger.focus();
}));

const form = document.getElementById('faith-contact-form');
const panel = document.getElementById('faith-form-panel');
const opener = document.getElementById('open-faith-form');
const submit = document.getElementById('faith-submit');
const submitError = document.getElementById('faith-submit-error');
const availability = document.getElementById('faith-availability');
const success = document.getElementById('faith-success');
const content = document.getElementById('faith-form-content');
const unavailable = 'El envío está temporalmente indisponible o pendiente de configuración. Tus datos se conservan en este formulario; puedes reintentar más adelante.';
let token = '';
let pending = false;
let statusRequest;

async function request(payload) {
  const response = await fetch(form.dataset.endpoint, {
    method: payload ? 'POST' : 'GET', credentials: 'same-origin', cache: 'no-store',
    headers: payload ? { 'Content-Type': 'application/json', 'Accept': 'application/json' } : { 'Accept': 'application/json' },
    body: payload ? JSON.stringify(payload) : undefined,
    signal: AbortSignal.timeout(20000)
  });
  if (!(response.headers.get('content-type') || '').includes('application/json')) throw new Error(unavailable);
  const data = await response.json();
  return { response, data };
}
async function checkAvailability() {
  try {
    const { response, data } = await request();
    if (!response.ok || data.available !== true || typeof data.token !== 'string') throw new Error(unavailable);
    token = data.token;
    availability.textContent = '';
    return true;
  } catch {
    token = '';
    availability.textContent = unavailable;
    return false;
  }
}
opener.addEventListener('click', () => {
  panel.hidden = false;
  opener.setAttribute('aria-expanded', 'true');
  const heading = success.hidden ? document.getElementById('faith-form-title') : success;
  heading.focus({ preventScroll: true });
  const rect = heading.getBoundingClientRect();
  if (rect.top < 0 || rect.bottom > innerHeight) heading.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
  statusRequest = checkAvailability();
});
function closeForm() {
  panel.hidden = true;
  opener.setAttribute('aria-expanded', 'false');
  opener.focus();
}
document.getElementById('close-faith-form').addEventListener('click', closeForm);
function updateConditional() {
  const show = form.querySelector('[name="reasons"][value="2"]').checked;
  document.getElementById('faith-article-select').hidden = !show;
  form.querySelectorAll('[name="articles"]').forEach(input => { input.disabled = !show; });
  const whatsapp = form.querySelector('[name="preference"]:checked').value === '1';
  form.elements.phone.required = whatsapp;
  document.getElementById('phone-requirement').textContent = whatsapp ? '*' : '(opcional)';
}
form.addEventListener('change', updateConditional);
function showErrors(errors) {
  form.querySelectorAll('.field-error').forEach(el => { el.textContent = ''; });
  form.querySelectorAll('[aria-invalid]').forEach(el => el.removeAttribute('aria-invalid'));
  let first;
  Object.entries(errors).forEach(([name, message]) => {
    const error = document.getElementById(`error-${name}`);
    if (error) error.textContent = message;
    const input = form.querySelector(`[name="${name}"]`);
    if (input) {
      input.setAttribute('aria-invalid', 'true');
      input.setAttribute('aria-describedby', `error-${name}`);
      first ||= input;
    }
  });
  first?.focus();
}
form.addEventListener('submit', async event => {
  event.preventDefault();
  if (pending) return;
  const values = new FormData(form);
  const data = {
    name: values.get('name').trim(), email: values.get('email').trim(), phone: values.get('phone').trim(),
    reasons: values.getAll('reasons').map(Number), articles: values.getAll('articles').map(Number),
    comments: values.get('comments').trim(), preference: Number(values.get('preference')),
    consent: values.get('consent') === 'on', website: values.get('website')
  };
  const errors = {};
  if (!data.name || data.name.length > 150) errors.name = 'Ingresa tu nombre y apellido (máximo 150 caracteres).';
  if (!data.email || data.email.length > 254 || !form.elements.email.validity.valid || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email)) errors.email = 'Ingresa un correo electrónico válido.';
  if (data.preference === 1 && !data.phone) errors.phone = 'Para recibir una respuesta por WhatsApp, debes ingresar tu número de teléfono.';
  else if (data.phone && (!/^\+?[\d\s().-]+$/.test(data.phone) || data.phone.replace(/\D/g, '').length < 7 || data.phone.replace(/\D/g, '').length > 15 || data.phone.length > 40)) errors.phone = 'Ingresa un teléfono válido de 7 a 15 dígitos, incluido el código de país.';
  if (!data.reasons.length) errors.reasons = 'Selecciona al menos una opción.';
  if (data.comments.length > 5000) errors.comments = 'Los comentarios admiten hasta 5000 caracteres.';
  if (!data.consent) errors.consent = 'Debes autorizar el uso de tus datos para responder a esta solicitud.';
  showErrors(errors);
  submitError.textContent = '';
  if (Object.keys(errors).length) return;
  pending = true;
  submit.disabled = true;
  form.setAttribute('aria-busy', 'true');
  try {
    if (statusRequest) await statusRequest;
    if (!token && !await checkAvailability()) throw new Error(unavailable);
    const { response, data: result } = await request({ ...data, token });
    if (!response.ok || result.accepted !== true) {
      if (result.errors) showErrors(result.errors);
      if (response.status === 403) token = '';
      throw new Error(result.message || 'No se pudo enviar la solicitud. Inténtalo nuevamente.');
    }
    content.hidden = true;
    success.hidden = false;
    success.focus();
  } catch (error) {
    submitError.textContent = error.name === 'TimeoutError'
      ? 'No se pudo confirmar el envío. Tus datos se conservan; espera antes de reintentar para evitar duplicados.'
      : (error.message === 'Failed to fetch' ? unavailable : error.message);
  } finally {
    pending = false;
    submit.disabled = false;
    form.removeAttribute('aria-busy');
  }
});
document.getElementById('faith-return').addEventListener('click', () => {
  form.reset();
  updateConditional();
  showErrors({});
  success.hidden = true;
  content.hidden = false;
  closeForm();
  document.getElementById('contacto-declaracion').focus();
});
