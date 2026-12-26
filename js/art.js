// Aura animée, carte des muscles et graphiques.
import { MUSCLES } from './core.js';
import { CARTE } from './carte.js';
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

// Carte des muscles : la même figure sert à la carte interactive (intensité par muscle) et aux muscles sollicités par un exercice.
const vue = (v, dx, f) => `<g transform="translate(${dx} 0) scale(.1)"><path class="bd" d="${CARTE[v].sil}"/>${Object.entries(CARTE[v].m).map(([m, d]) => (m === 'n' ? `<path class="n" d="${d}"/>` : f(m, d))).join('')}</g>`;
const carte = (f, label, cls) => `<svg class="body ${cls}" viewBox="13 5 354 371" role="img" aria-label="${label}">${vue('face', 0, f)}${vue('dos', 180, f)}</svg>`;
/** val : {muscle: 0..1} ; label(m) donne le texte lu et affiché au toucher. */
export const bodyMap = (val, label, sel) => carte((m, d) => `<path class="mu${sel === m ? ' on' : ''}" data-a="muscle" data-x="${m}" d="${d}" style="--v:${Math.round((val[m] || 0) * 100)}%"><title>${MUSCLES[m]} : ${label(m)}</title></path>`, 'Carte des muscles, face et dos', '');
/** Muscles principaux et muscles qui aident. */
export const muscleMap = (main, help) => carte((m, d) => `<path class="${main.includes(m) ? 'm1' : help.includes(m) ? 'm2' : 'n'}" d="${d}"/>`, `Muscles sollicités, de face et de dos : ${main.map((m) => MUSCLES[m]).join(', ')}`, 'mini');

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
