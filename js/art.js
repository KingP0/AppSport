// Aura animée, silhouette musculaire et graphiques (tout est dessiné, aucune image externe).
import { MUSCLES } from './core.js';
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
let stop = null;
export function aura(cv, color, power = 0.5) {
  stop?.(); if (!cv) return;
  const x = cv.getContext('2d'), dpr = Math.min(2, devicePixelRatio || 1), W = cv.clientWidth, H = cv.clientHeight; if (!W) return;
  cv.width = W * dpr; cv.height = H * dpr; x.scale(dpr, dpr);
  const N = Math.round(18 + power * 46), P = Array.from({ length: N }, () => spawn({}, true)); let raf = 0, last = 0;
  function spawn(p, init) { p.x = W * (0.5 + (Math.random() - 0.5) * 0.62); p.y = init ? Math.random() * H : H * (0.8 + Math.random() * 0.25); p.s = 5 + Math.random() * (10 + power * 16); p.v = 0.4 + Math.random() * (0.8 + power * 1.6); p.a = Math.random() * 6; p.l = 1; return p; }
  const draw = (t) => {
    raf = requestAnimationFrame(draw); if (t - last < 32) return; const dt = Math.min(3, (t - last) / 16 || 1); last = t;
    if (!cv.isConnected) return stop?.(); x.clearRect(0, 0, W, H); x.globalCompositeOperation = 'lighter'; x.fillStyle = color;
    for (const p of P) { p.y -= p.v * dt * 1.6; p.a += 0.05 * dt; p.l -= 0.006 * dt; if (p.y < H * 0.08 || p.l <= 0) spawn(p); const w = p.s * p.l, px = p.x + Math.sin(p.a) * 7; x.globalAlpha = 0.34 * p.l; x.beginPath(); x.moveTo(px, p.y - w * 2.7); x.quadraticCurveTo(px + w * 0.9, p.y - w * 0.2, px, p.y + w * 0.7); x.quadraticCurveTo(px - w * 0.9, p.y - w * 0.2, px, p.y - w * 2.7); x.fill(); }
  };
  const vis = () => { cancelAnimationFrame(raf); if (!document.hidden) raf = requestAnimationFrame(draw); };
  stop = () => { cancelAnimationFrame(raf); document.removeEventListener('visibilitychange', vis); stop = null; };
  document.addEventListener('visibilitychange', vis);
  raf = requestAnimationFrame(draw); if (calm()) setTimeout(() => cancelAnimationFrame(raf), 80);
}
export const stopAura = () => stop?.();

const F = { trapezes: 'M51 27 L56 28 L67 33 L51 36Z', epaules: 'M67 33 Q78 34 78 47 Q72 50 68 43 Z', pecs: 'M51 38 Q60 34 67 39 Q70 46 66 51 Q58 56 51 52Z', biceps: 'M69 49 Q77 48 78 55 Q80 66 76 70 Q70 65 69 49', avantbras: 'M76 72 Q82 68 84 79 L87 96 L82 97 Q75 85 76 72', abdos: 'M51 55 L59 57 L58 84 Q55 93 51 95Z M61 57 L67 53 Q65 70 65 86 L60 88Z', quadriceps: 'M54 101 Q64 94 69 102 Q71 122 64 144 Q58 147 56 140 Q51 118 54 101', adducteurs: 'M51 98 L53 103 Q52 118 55 134 L51.5 120Z', mollets: 'M57 152 Q65 150 65 164 Q63 180 61 189 L57 189 Q54 168 57 152' };
const B = { trapezes: 'M51 27 L56 29 L67 34 L59 44 L51 66Z', epaules: 'M67 34 Q78 34 78 47 Q72 50 66 42 Z', dos: 'M60 46 L68 45 Q71 60 64 76 L52 81 L52 67Z', triceps: 'M69 49 Q77 48 78 55 Q80 66 76 70 Q70 65 69 49', avantbras: F.avantbras, lombaires: 'M51 83 L63 78 L64 90 L51 95Z', fessiers: 'M51 97 Q67 90 69 103 Q69 115 59 117 Q51 115 51 108Z', ischios: 'M52 119 Q62 119 69 114 Q70 132 63 147 L56 147 Q51 132 52 119', mollets: 'M55 151 Q66 147 67 162 Q65 177 61 188 L57 188 Q53 168 55 151' };
const BODY = 'M50 5 C58 5 60 11 59 17 C58 23 56 25 56 27 L68 32 C80 33 80 46 80 54 C82 66 85 74 87 84 L90 102 L83 103 L75 78 L70 58 L67 88 C72 98 73 120 66 146 C69 160 66 180 63 194 L68 201 L54 201 L53 160 L50 108Z';
/** val : {muscle: 0..1} ; label(m) donne le texte lu et affiché au toucher. */
export function bodyMap(val, label, sel) {
  const half = (S) => Object.entries(S).map(([m, d]) => `<path class="mu${sel === m ? ' on' : ''}" data-a="muscle" data-x="${m}" d="${d}" style="--v:${Math.round((val[m] || 0) * 100)}%"><title>${MUSCLES[m]} : ${label(m)}</title></path>`).join('');
  const fig = (S, x) => `<g transform="translate(${x} 0)"><path class="bd" d="${BODY}"/><path class="bd" transform="matrix(-1 0 0 1 100 0)" d="${BODY}"/>${half(S)}<g transform="matrix(-1 0 0 1 100 0)">${half(S)}</g></g>`;
  return `<svg class="body" viewBox="4 0 192 206" role="img" aria-label="Carte des muscles, face et dos">${fig(F, 0)}${fig(B, 100)}</svg>`;
}

/** Courbe à une seule série. pts : [{t, v, l}] triés. Toucher un point affiche sa valeur sous le graphique. */
export function lineChart(pts, fmt, id) {
  if (pts.length < 2) return '<p class="mut">Encore une séance et la courbe apparaît ici.</p>';
  const W = 320, H = 150, l = 38, r = 12, t = 12, b = 22, x0 = pts[0].t, x1 = pts.at(-1).t; let lo = Math.min(...pts.map((p) => p.v)), hi = Math.max(...pts.map((p) => p.v)); const pad = (hi - lo) * 0.15 || hi * 0.05 || 1; lo -= pad; hi += pad;
  const X = (v) => l + ((v - x0) / (x1 - x0 || 1)) * (W - l - r), Y = (v) => t + (1 - (v - lo) / (hi - lo)) * (H - t - b), d = (v) => new Date(v).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });
  const path = pts.map((p, i) => `${i ? 'L' : 'M'}${X(p.t).toFixed(1)} ${Y(p.v).toFixed(1)}`).join(''), last = pts.at(-1), grid = [0.1, 0.5, 0.9].map((k) => lo + (hi - lo) * k);
  return `<figure class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Évolution, de ${fmt(pts[0].v)} à ${fmt(last.v)}">${grid.map((g) => `<line class="gr" x1="${l}" x2="${W - r}" y1="${Y(g)}" y2="${Y(g)}"/><text x="${l - 6}" y="${Y(g) + 3}" text-anchor="end">${Math.round(g)}</text>`).join('')}<text x="${l}" y="${H - 6}">${d(x0)}</text><text x="${W - r}" y="${H - 6}" text-anchor="end">${d(x1)}</text><path class="ln" d="${path}"/>${pts.map((p) => `<g class="pt" data-a="point" data-x="${d(p.t)} : ${fmt(p.v)}${p.l ? ' (' + p.l + ')' : ''}" data-id="${id}"><circle cx="${X(p.t)}" cy="${Y(p.v)}" r="${pts.length > 25 ? 2 : 4}"/><circle class="hit" cx="${X(p.t)}" cy="${Y(p.v)}" r="${Math.max(6, Math.min(16, 140 / pts.length))}"/></g>`).join('')}</svg><figcaption id="cap-${id}">${d(last.t)} : <b>${fmt(last.v)}</b>${last.l ? ' (' + last.l + ')' : ''}</figcaption></figure>`;
}
export function barChart(rows, fmt, id) {
  const W = 320, H = 130, l = 6, b = 20, t = 18, hi = Math.max(1, ...rows.map((r) => r.v)), bw = (W - 2 * l) / rows.length, top = Math.max(...rows.map((r) => r.v));
  return `<figure class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Par semaine">${rows.map((r, i) => { const h = (r.v / hi) * (H - t - b), x = l + i * bw + 3, w = Math.min(24, bw - 6), cx = l + i * bw + bw / 2, X = cx - w / 2; return `<g class="pt" data-a="point" data-id="${id}" data-x="Semaine du ${r.l} : ${fmt(r.v)}">${r.v ? `<path class="br${i === rows.length - 1 ? ' now' : ''}" d="M${X} ${H - b}v${-Math.max(2, h - 4)}q0 -4 4 -4h${w - 8}q4 0 4 4v${Math.max(2, h - 4)}z"/>` : ''}<rect class="hit" x="${x - 3}" y="0" width="${bw}" height="${H}"/>${i % 2 === (rows.length - 1) % 2 ? `<text x="${cx}" y="${H - 6}" text-anchor="middle">${r.l}</text>` : ''}${r.v === top && top ? `<text x="${cx}" y="${H - b - h - 5}" text-anchor="middle" class="vl">${fmt(r.v)}</text>` : ''}</g>`; }).join('')}<line class="gr" x1="0" x2="${W}" y1="${H - b}" y2="${H - b}"/></svg><figcaption id="cap-${id}">Semaine en cours : <b>${fmt(rows.at(-1).v)}</b></figcaption></figure>`;
}
