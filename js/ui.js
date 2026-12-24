// Petits outils d'interface.
export const $ = (s, r = document) => r.querySelector(s);
const MAP = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
/** À utiliser sur TOUT texte saisi ou reçu avant de l'afficher. */
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => MAP[c]);
export const fr = (n, d = 0) => (Math.round((n || 0) * 10 ** d) / 10 ** d).toLocaleString('fr-FR', { maximumFractionDigits: d });
export const big = (n) => (n >= 1e6 ? fr(n / 1e6, 2) + ' M' : n >= 1e4 ? fr(n / 1e3, 1) + ' k' : fr(n));
export const date = (t, o = { weekday: 'short', day: 'numeric', month: 'short' }) => new Date(t).toLocaleDateString('fr-FR', o);
export const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
export const parse = (s) => { const v = parseFloat(String(s).replace(',', '.')); return Number.isFinite(v) && v >= 0 ? v : 0; };
export const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
let tt; export function toast(m, bad) { const t = $('#toast'); t.textContent = m; t.className = 'show' + (bad ? ' bad' : ''); clearTimeout(tt); tt = setTimeout(() => (t.className = ''), 3400); }
let back = null;
export function sheet(title, html) { back = document.activeElement; $('#layer').innerHTML = `<div class="veil" data-a="close"></div><section class="sheet" role="dialog" aria-modal="true" aria-label="${esc(title)}"><header><h2 tabindex="-1">${esc(title)}</h2><button class="ic" data-a="close" aria-label="Fermer">${I.x}</button></header><div class="in">${html}</div></section>`; document.body.classList.add('lock'); $('#layer h2').focus({ preventScroll: true }); }
export function closeLayer() { $('#layer').innerHTML = ''; document.body.classList.remove('lock'); back?.focus?.({ preventScroll: true }); back = null; }
/** Demande une confirmation avant une action qui efface. */
export const ask = (title, text, yes, act) => sheet(title, `<p>${esc(text)}</p><div class="two"><button class="bt" data-a="close">Annuler</button><button class="bt red" data-a="${act}">${esc(yes)}</button></div>`);
const i = (d) => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
export const I = {
  x: i('<path d="M6 6l12 12M18 6L6 18"/>'), home: i('<path d="M4 11l8-7 8 7v9h-6v-6h-4v6H4z"/>'), list: i('<path d="M3 9v6M6 6v12M18 6v12M21 9v6M6 12h12"/>'), plus: i('<path d="M12 5v14M5 12h14"/>'),
  chart: i('<path d="M4 20V4M4 20h16M8 15l4-5 3 3 5-7"/>'), arena: i('<path d="M5 4l14 14M19 4L5 18M4 15l5 5M20 15l-5 5"/>'), gear: i('<circle cx="12" cy="8" r="4"/><path d="M4 21c1-5 4-7 8-7s7 2 8 7"/>'), check: i('<path d="M5 12l5 5 9-11"/>'), back: i('<path d="M15 5l-7 7 7 7"/>'), up: i('<path d="M6 14l6-6 6 6"/>'), down: i('<path d="M6 10l6 6 6-6"/>'), cloud: i('<path d="M7 18a4 4 0 010-8 6 6 0 0111-1 4.500 4.500 0 010 9z"/>'),
};
