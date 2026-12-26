// Règles du jeu et calculs. Aucun accès à l'écran ici : tout est testable avec `node tests/core.test.mjs`.

export const RANKS = ['E', 'D', 'C', 'B', 'A', 'S', 'SS', 'SSS'];
export const RANK_MIN = [0, 20, 35, 50, 65, 80, 95, 110]; // puissance minimale de chaque rang
export const RANK_NAME = ['Novice', 'Éveillé', 'Combattant', 'Vétéran', 'Élite', 'Champion', 'Titan', 'Légende'];
const RANK_NAME_F = ['Novice', 'Éveillée', 'Combattante', 'Vétérane', 'Élite', 'Championne', 'Titane', 'Légende'];
export const rankName = (r, kind) => (kind === 'f' ? RANK_NAME_F : RANK_NAME)[r];
export const RANK_COLOR = ['#9aa8cf', '#4fd18b', '#35c9ff', '#6f98ff', '#b57bff', '#ffb52e', '#ff6b86', '#f5e6ff'];

// ---------- Équilibrage : tout se règle ici ----------
export const REG = {
  // Dégâts
  reps: 12, // au-delà, une répétition compte pour moitié
  corps: 0.7, // part du poids du corps comptée sur les exercices faciles à répéter (pompes, squats) ; tractions et dips comptent en entier
  sport: { run: 600, bike: 220, swim: 2400, walk: 250, row: 500 }, minute: 40, // par km ; « autre » : par minute
  // XP
  serie: 8, parDegats: 120, record: 30, records: 4, plafond: 600, // séance : par série, dégâts / 120, par record (4 au plus), maximum par activité
  minutes: { walk: 2, other: 3 }, minuteXp: 4, // endurance, par minute
  quete: 25, queteLibre: 10, bonus: 20, bonusLibre: 10, examen: 250, // queteLibre : à cocher soi-même ; bonus : les trois quêtes du jour
  // Boss du mois
  ref: [45e3, 58e3, 72e3, 85e3, 104e3, 124e3, 143e3, 163e3], // dégâts d'un mois attendus par rang, pour un nouveau joueur
  mois: [0.5, 0.3, 0.2], // poids des 3 derniers mois dans sa performance
  dur: 1.02, durRang: 0.015, // vie = performance x (1,02 + 0,015 par rang)
  bas: 0.35, // jamais moins que cette part de la référence du rang
  bossXp: 300, bossRang: 60, bonusMax: 0.5, // XP, plus par rang, et jusqu'à +50 % si on dépasse sa vie
  // Raid
  raidDur: 1.25, min: 0.2, max: 1.5, faible: 1.5, equipe: 2, // part = boss x 1,25 ; minimum pour compter ; plafond par joueur ; bonus de la faiblesse ; joueurs actifs nécessaires
  raidXp: 1000, raidRang: 150, parJoueur: 0.05, joueurs: 5, // XP, plus par rang, +5 % par joueur au-delà de 2 (5 au plus)
};

export const MUSCLES = {
  pecs: 'Pectoraux', dos: 'Dos', epaules: 'Épaules', trapezes: 'Trapèzes', biceps: 'Biceps', triceps: 'Triceps',
  avantbras: 'Avant-bras', abdos: 'Abdos', lombaires: 'Lombaires', quadriceps: 'Quadriceps', ischios: 'Ischios',
  fessiers: 'Fessiers', adducteurs: 'Adducteurs', mollets: 'Mollets',
};
// Heures pour récupérer complètement
const RECOVERY_H = { pecs: 60, dos: 72, quadriceps: 72, ischios: 72, fessiers: 72, lombaires: 72 };

export const SPORTS = {
  run: { n: 'Course', unit: 'min/km' }, bike: { n: 'Vélo', unit: 'km/h' },
  swim: { n: 'Natation', unit: 'min/100 m' }, walk: { n: 'Marche', unit: 'min/km' },
  row: { n: 'Rameur', unit: 'min/500 m' }, other: { n: 'Autre', unit: '' },
};

export const DAY = 864e5;
const pad = (n) => String(n).padStart(2, '0');
export const dayKey = (t) => { const d = new Date(t); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };
export const monthKey = (t) => dayKey(t).slice(0, 7);
export const parseDay = (k) => { const [y, m, d] = k.split('-').map(Number); return new Date(y, m - 1, d || 1, 12).getTime(); };
export const dow = (t) => (new Date(t).getDay() + 6) % 7; // 0 = lundi
export const weekKey = (t) => { const d = new Date(t); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() - dow(d)); return dayKey(d); };
const shiftWeek = (k, n) => { const d = new Date(parseDay(k)); d.setDate(d.getDate() + 7 * n); return dayKey(d); };
export const prevMonth = (k) => { const [y, m] = k.split('-').map(Number); return monthKey(new Date(y, m - 2, 1, 12)); };
export const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
// ---------- Forme du personnage ----------
/** Niveaux à gagner depuis l'arrivée au rang pour que le corps évolue encore, avant le rang suivant. */
export const FORM_STEP = [2, 3, 4, 4, 5, 5, 6];
/** Nom de fichier de la forme. b : départ mince (1) ou en surpoids (2), les deux se rejoignent au rang C. */
export const formOf = (r, plus, b) => RANKS[r].toLowerCase() + (r < 2 ? (b === 2 ? 2 : 1) : '') + (plus && r < 7 ? 'p' : '');
export const rankOf = (score) => { let r = 0; for (let i = 0; i < 8; i++) if (score >= RANK_MIN[i]) r = i; return r; };

// ---------- Force ----------
export const loadOf = (ex, k, bw) => (ex.b ? bw * ex.b : 0) + (k || 0);
/** Charge maximale estimée (formule d'Epley). Fiable jusqu'à ~12 reps, donc plafonnée. */
export function e1rm(ex, set, bw) {
  if (ex.t || !set.r) return 0;
  const load = loadOf(ex, set.k, bw);
  const reps = Math.min(set.r, ex.b ? 40 : 15);
  return load * (reps === 1 ? 1 : 1 + reps / 30);
}
export function volumeOf(ex, set, bw) {
  if (ex.t) return (set.r || 0) * (4 + (set.k || 0) * 0.15);
  const r = set.r || 0, corps = bw * (ex.b || 0) * (ex.b < 0.9 ? REG.corps : 1);
  return (corps + (set.k || 0) * (ex.d ? 2 : 1)) * (r > REG.reps ? REG.reps + (r - REG.reps) / 2 : r);
}
const LOWER = new Set(['quadriceps', 'ischios', 'fessiers', 'adducteurs', 'mollets', 'lombaires']);
/** Score 0-120 par rapport au poids du corps ; l'exposant 0,67 évite de favoriser les gabarits légers ou lourds. */
export function strengthScore(ex, best, bw, scale) {
  if (!ex.r || !best) return 0;
  const f = scale === 'f' ? (LOWER.has(ex.m[0]) ? 0.77 : 0.63) : 1;
  return clamp((best / (ex.r * f * 75 * Math.pow(bw / 75, 0.67))) * 100, 0, 120);
}

// ---------- Endurance ----------
const interp = (pts, x) => {
  if (x <= pts[0][0]) return Math.max(0, (pts[0][1] * x) / pts[0][0]);
  for (let i = 1; i < pts.length; i++) if (x <= pts[i][0]) { const [a, b] = pts[i - 1], [c, d] = pts[i]; return b + ((d - b) * (x - a)) / (c - a); }
  return Math.min(120, pts.at(-1)[1] + (x - pts.at(-1)[0]) * 6);
};
const ENDU = { // [vitesse km/h équivalente, score]
  run: { ref: 10, min: 2, pts: [[8.57, 20], [10, 35], [12, 58], [13.3, 72], [15, 88], [17.1, 108]] },
  bike: { ref: 40, min: 10, pts: [[20, 20], [25, 40], [30, 62], [35, 82], [40, 105]] },
  swim: { ref: 1.5, min: 0.2, pts: [[2, 20], [2.4, 35], [3, 55], [3.43, 70], [4, 88], [4.8, 108]] },
};
export function enduranceScore(c, scale) {
  const e = ENDU[c.sport];
  if (!e || !c.km || !c.min || c.km < e.min) return 0;
  const t = c.min * Math.pow(e.ref / c.km, 1.06); // formule de Riegel
  return clamp(interp(e.pts, (e.ref / (t / 60)) * (scale === 'f' ? 1.11 : 1)), 0, 120);
}
export function paceText(c) {
  if (!c.km || !c.min) return '';
  const mmss = (m) => { const s = Math.round(m * 60); return `${Math.floor(s / 60)}:${pad(s % 60)}`; };
  if (c.sport === 'bike') return `${(c.km / (c.min / 60)).toFixed(1).replace('.', ',')} km/h`;
  if (c.sport === 'swim') return `${mmss(c.min / c.km / 10)} /100 m`;
  if (c.sport === 'row') return `${mmss(c.min / c.km / 2)} /500 m`;
  return c.sport === 'other' ? '' : `${mmss(c.min / c.km)} /km`;
}
export const ZONES = ['Z1 Récupération', 'Z2 Endurance', 'Z3 Tempo', 'Z4 Seuil', 'Z5 Intensité'];
export const maxHr = (p, now) => p.hrmax || (p.birth ? Math.round(208 - 0.7 * (new Date(now).getFullYear() - p.birth)) : 0);
export const zoneOf = (hr, max) => (!hr || !max ? -1 : clamp(Math.floor((hr / max - 0.5) * 10), 0, 4));
const cardioDmg = (c) => (c.km && REG.sport[c.sport] ? c.km * REG.sport[c.sport] : (c.min || 0) * REG.minute);

// ---------- Bilan complet ----------
export const levelFromXp = (xp) => Math.floor(Math.pow(Math.max(0, xp) / 250, 1 / 1.5)) + 1;
export const xpForLevel = (l) => Math.ceil(250 * Math.pow(l - 1, 1.5));
export const doneSets = (e) => e.sets.filter((s) => s.done && s.r > 0);

/** Recalcule tout à partir de l'historique : rien n'est stocké en double, donc rien ne peut se désynchroniser. */
export function derive(state, exo, now = Date.now()) {
  const p = state.profile, scale = p.scale || p.kind || 'm';
  const D = { best: {}, prs: [], sess: {}, card: {}, dmgMonth: {}, raidMonth: {}, exams: state.game.exams || [], rank: state.game.rank, days: {}, weeks: {}, sets: 0, dmg: 0, km: { run: 0, bike: 0, swim: 0, walk: 0, row: 0 }, cardioBest: {}, questXp: 0, hist: {} };
  const items = [...state.sessions.map((s) => ({ t: s.start, s })), ...state.cardio.map((c) => ({ t: c.date, c }))].sort((a, b) => a.t - b.t);
  const bws = [...state.measures].filter((m) => m.bw).sort((a, b) => a.date - b.date);
  let xp = 0, xpRank = 0; D.first = items[0]?.t || 0;
  const lastExam = Math.max(0, ...(state.game.exams || []).map((x) => x.t || 0));
  const pr = (o) => { D.prs.push(o); };
  for (const { t, s, c } of items) {
    const dk = dayKey(t), wk = weekKey(t);
    let dmg = 0, gain = 0, nset = 0, prs = 0, raid = 0; const weak = weakOf(t), hit = (d, k) => { dmg += d; raid += d * (k === weak ? REG.faible : 1); };
    if (s) {
      const bw = s.bw || p.bw || 75;
      for (const e of s.ex) {
        const ex = exo(e.id); if (!ex) continue;
        let top = 0, topSet = null;
        for (const st of doneSets(e)) {
          nset++; hit(volumeOf(ex, st, bw), LOWER.has(ex.m[0]) ? 'bas' : 'haut');
          const v = ex.t ? st.r : e1rm(ex, st, bw);
          if (v > top) { top = v; topSet = st; }
        }
        if (!top) continue;
        const b = D.best[e.id];
        (D.hist[e.id] ||= []).push({ t, v: top, k: topSet.k, r: topSet.r });
        const sc = strengthScore(ex, top, bw, scale);
        if (!b) D.best[e.id] = { v: top, t, k: topSet.k, r: topSet.r, sc };
        else {
          if (top > b.v * 1.001) { pr({ t, id: e.id, v: top, prev: b.v, k: topSet.k, r: topSet.r, sid: s.id }); prs++; Object.assign(b, { v: top, t, k: topSet.k, r: topSet.r }); }
          b.sc = Math.max(b.sc, sc);
        }
      }
      gain = nset * REG.serie + dmg / REG.parDegats;
      D.sets += nset;
    } else {
      hit(cardioDmg(c), 'endu'); gain = Math.min(c.min || 0, 240) * (REG.minutes[c.sport] || REG.minuteXp);
      if (c.km && c.sport in D.km) D.km[c.sport] += c.km;
      const sc = enduranceScore(c, scale), cb = (D.cardioBest[c.sport] ||= { sc: 0, km: 0, n: 0 });
      if (cb.n && sc > cb.sc * 1.001 && sc) { pr({ t, sport: c.sport, v: sc, prev: cb.sc, cid: c.id, km: c.km, min: c.min }); prs++; }
      else if (cb.n && c.km > cb.km) { pr({ t, sport: c.sport, dist: 1, v: c.km, prev: cb.km, cid: c.id, km: c.km, min: c.min }); prs++; }
      cb.sc = Math.max(cb.sc, sc); cb.km = Math.max(cb.km, c.km || 0); cb.n++;
    }
    gain = Math.round(Math.min(gain + Math.min(prs, REG.records) * REG.record, REG.plafond)); xp += gain; if (t <= lastExam) xpRank += gain;
    const info = { xp: gain, dmg: Math.round(dmg), sets: nset, prs };
    if (s) D.sess[s.id] = info; else D.card[c.id] = info;
    D.dmg += dmg; { const m = monthKey(t); D.dmgMonth[m] = (D.dmgMonth[m] || 0) + dmg; D.raidMonth[m] = (D.raidMonth[m] || 0) + raid; }
    const dd = (D.days[dk] ||= { dmg: 0, xp: 0, sets: 0, n: 0, min: 0, run: 0 });
    dd.dmg += dmg; dd.xp += gain; dd.sets += nset; dd.n++; dd.min += c ? c.min || 0 : s.end ? Math.min(240, (s.end - s.start) / 6e4) : 0; if (c) dd.cardio = (dd.cardio || 0) + (c.min || 0);
    (D.weeks[wk] ||= new Set()).add(dk);
  }
  for (const [d, q] of Object.entries(state.quests)) { const n = q.q.filter((x) => x.done).length, g = q.q.reduce((a, x) => a + (x.done ? questXp(x) : 0), 0) + (n === q.q.length && n ? questBonus(q) : 0); D.questXp += g; if (lastExam && d <= dayKey(lastExam)) xpRank += g; }
  // Boss mensuels vaincus
  D.bossWins = Object.keys(D.dmgMonth).filter((m) => D.dmgMonth[m] >= bossHp(D, m));
  D.raidWins = Object.entries(state.raid || {}).filter(([m, r]) => r.won && (D.raidMonth[m] || 0) >= REG.min * raidShare(D, m)).map(([m]) => m);
  const combat = (ok) => D.bossWins.filter(ok).reduce((a, m) => a + bossXp(D, m), 0) + D.raidWins.filter(ok).reduce((a, m) => a + raidXp(D, m, state.raid[m].n), 0);
  xp += D.questXp + combat(() => true) + D.exams.length * REG.examen;
  D.xp = Math.round(xp); D.level = levelFromXp(xp);
  // Le corps évolue à chaque rang, puis encore une fois au bout de quelques niveaux dans ce rang
  if (lastExam) xpRank += combat((m) => m < monthKey(lastExam)) + D.exams.length * REG.examen;
  const rk = state.game.rank; D.nextForm = rk < 7 ? levelFromXp(xpRank) + FORM_STEP[rk] : 0; D.plus = rk < 7 && D.level >= D.nextForm;
  D.xpIn = D.xp - xpForLevel(D.level); D.xpNeed = xpForLevel(D.level + 1) - xpForLevel(D.level);
  // Muscles
  D.muscle = Object.fromEntries(Object.keys(MUSCLES).map((m) => [m, 0]));
  for (const [id, b] of Object.entries(D.best)) {
    const ex = exo(id); if (!ex) continue;
    for (const m of ex.m) D.muscle[m] = Math.max(D.muscle[m], b.sc);
    for (const m of ex.s || []) D.muscle[m] = Math.max(D.muscle[m], b.sc * 0.6);
  }
  const vals = Object.values(D.muscle).sort((a, b) => b - a);
  D.strength = vals.slice(0, 8).reduce((a, b) => a + b, 0) / 8;
  D.endurance = Math.max(0, ...Object.values(D.cardioBest).map((c) => c.sc));
  // Régularité sur 28 jours
  const target = p.target || 3; let act = 0;
  for (let i = 0; i < 4; i++) { let n = 0; for (let j = 0; j < 7; j++) if (D.days[dayKey(parseDay(dayKey(now)) - (i * 7 + j) * DAY)]) n++; act += Math.min(n, target); }
  D.regularity = (act / (4 * target)) * 100;
  D.power = Math.round(0.8 * Math.max(D.strength, D.endurance) + 0.1 * Math.min(D.strength, D.endurance) + 0.1 * D.regularity);
  D.eligible = rankOf(D.power);
  // Série de semaines : les jours de repos ne cassent rien, seul l'objectif hebdo compte
  const wk = weekKey(now); D.thisWeek = D.weeks[wk]?.size || 0;
  let k = shiftWeek(wk, -1), n = 0; while ((D.weeks[k]?.size || 0) >= target) { n++; k = shiftWeek(k, -1); }
  D.streak = n + (D.thisWeek >= target ? 1 : 0);
  D.bwNow = bws.length ? bws.at(-1).bw : p.bw || 75;
  D.now = now;
  return D;
}

// ---------- Suggestion de charge ----------
/** Double progression : on monte d'abord les reps, puis la charge. */
export function suggest(last, ex, lo = 8, hi = 12) {
  if (!last || !last.length || ex.t) return null;
  const work = last.filter((s) => s.done && s.r > 0); if (!work.length) return null;
  const k = Math.max(...work.map((s) => s.k || 0)), top = work.filter((s) => (s.k || 0) === k);
  const minR = Math.min(...top.map((s) => s.r)), rpe = Math.max(0, ...top.map((s) => s.w || 0));
  const step = ex.d ? 2 : LOWER.has(ex.m[0]) ? 5 : 2.5;
  if (ex.b && !k) return minR >= Math.max(hi, 15) ? { k: 0, r: minR + 1, why: 'Ajoute une rep, ou un peu de lest' } : { k: 0, r: minR + 1, why: 'Une rep de plus que la dernière fois' };
  if (minR >= hi && rpe < 9.5) return { k: k + step, r: lo, why: `Haut de fourchette atteint : +${String(step).replace('.', ',')} kg` };
  if (minR < lo && rpe >= 9.5) return { k: Math.max(0, Math.round((k * 0.95) / step) * step), r: lo, why: 'Dernière séance très dure : allège un peu' };
  return { k, r: Math.min(hi, minR + 1), why: 'Même charge, une rep de plus' };
}

// ---------- Récupération et volume par muscle ----------
export function recovery(state, exo, now = Date.now()) {
  const f = Object.fromEntries(Object.keys(MUSCLES).map((m) => [m, 0]));
  const add = (m, amount, t) => { const h = (now - t) / 36e5, R = RECOVERY_H[m] || 48; if (h >= 0 && h < R) f[m] += amount * (1 - h / R); };
  for (const s of state.sessions) {
    if (now - s.start > 4 * DAY) continue;
    for (const e of s.ex) { const ex = exo(e.id); if (!ex || ex.st) continue; const n = doneSets(e).length; ex.m.forEach((m) => add(m, n * 12, s.start)); (ex.s || []).forEach((m) => add(m, n * 5, s.start)); }
  }
  for (const c of state.cardio) {
    if (now - c.date > 4 * DAY) continue; const a = Math.min(70, (c.min || 0) * 0.7);
    if (['run', 'bike', 'walk'].includes(c.sport)) ['quadriceps', 'ischios', 'mollets', 'fessiers'].forEach((m) => add(m, c.sport === 'walk' ? a * 0.3 : a, c.date));
    if (c.sport === 'swim' || c.sport === 'row') ['dos', 'epaules'].forEach((m) => add(m, a, c.date));
  }
  return Object.fromEntries(Object.entries(f).map(([m, v]) => [m, Math.round(100 - clamp(v, 0, 100))]));
}
export function weekSets(state, exo, now = Date.now()) {
  const f = Object.fromEntries(Object.keys(MUSCLES).map((m) => [m, 0]));
  for (const s of state.sessions) if (now - s.start < 7 * DAY) for (const e of s.ex) { const ex = exo(e.id); if (!ex || ex.st) continue; const n = doneSets(e).length; ex.m.forEach((m) => (f[m] += n)); (ex.s || []).forEach((m) => (f[m] += n * 0.5)); }
  return f;
}

// ---------- Boss, raid, ombre ----------
// dx : décalage du dessin sur la carte de l'accueil
export const BOSSES = [
  { id: 'ignar', n: 'Ignar', t: 'le Cornu', c: '#ff7a2e', dx: -62 }, { id: 'roghal', n: 'Roghal', t: 'le Golem fendu', c: '#ffc23d', dx: -8 },
  { id: 'givrax', n: 'Givrax', t: 'le Colosse de glace', c: '#7df0ff', dx: -44 }, { id: 'umbrok', n: 'Umbrok', t: 'la Couronne noire', c: '#e05bff', dx: -30 },
];
const monthIdx = (m) => { const [y, k] = m.split('-').map(Number); return y * 12 + k - 1; };
export const bossOf = (m) => monthIdx(m) % 4;
/** Rang au premier jour du mois : passer un rang en plein combat ne change pas la vie du boss. */
export function rankAt(D, m) {
  if (!D.exams.length) return D.rank; const t = parseDay(m + '-01') - DAY / 2, L = [...D.exams].sort((a, b) => a.t - b.t), past = L.filter((x) => x.t < t);
  return past.length ? past.at(-1).r : Math.max(0, L[0].r - 1);
}
/** Part du mois jouée par quelqu'un qui débute : un premier mois commencé le 20 ne vaut pas un mois plein. */
const jours = (m) => { const [y, k] = m.split('-').map(Number); return new Date(y, k, 0).getDate(); };
const firstPart = (D, m) => { const n = jours(m); return Math.max(0.25, (n - new Date(D.first || D.now).getDate() + 1) / n); };
/** Dégâts mensuels habituels : moyenne pondérée des 3 derniers mois, ou référence du rang pour un nouveau. */
export function monthRef(D, m) {
  const f = monthKey(D.first || D.now), ref = REG.ref[rankAt(D, m)]; if (m <= f) return ref * firstPart(D, m);
  let k = m, sum = 0, w = 0; for (const x of REG.mois) { k = prevMonth(k); if (k < f) break; sum += (x * (D.dmgMonth[k] || 0)) / (k === f ? firstPart(D, k) : 1) * (jours(m) / jours(k)); w += x; }
  return Math.max(sum / w, ref * REG.bas);
}
const mille = (x) => Math.round(x / 1000) * 1000;
/** La vie du boss suit les habitudes du joueur ; elle grimpe un peu plus vite aux rangs élevés. */
export const bossHp = (D, m) => mille(monthRef(D, m) * (REG.dur + REG.durRang * rankAt(D, m)));
export const bossXp = (D, m) => Math.round((REG.bossXp + REG.bossRang * rankAt(D, m)) * (1 + clamp((D.dmgMonth[m] || 0) / bossHp(D, m) - 1, 0, REG.bonusMax)));
export const questXp = (q) => (q.manual ? REG.queteLibre : REG.quete);
export const questBonus = (d) => (d.q.every((x) => x.manual) ? REG.bonusLibre : REG.bonus);

// Raid : chaque inscrit apporte une part de vie à son niveau. Il ne compte (vie et dégâts) qu'après en avoir retiré 20 %.
export const WEAK = { haut: 'Haut du corps', bas: 'Jambes', endu: 'Endurance' };
/** Faiblesse du boss de raid : change chaque lundi, la même pour tout le monde. */
export const weakOf = (t) => Object.keys(WEAK)[Math.round(parseDay(weekKey(t)) / (7 * DAY)) % 3];
export const raidShare = (D, m) => mille(bossHp(D, m) * REG.raidDur);
export const raidXp = (D, m, n) => Math.round((REG.raidXp + REG.raidRang * rankAt(D, m)) * clamp((D.raidMonth[m] || 0) / raidShare(D, m), 0, REG.max) * (1 + REG.parJoueur * clamp((n || 2) - 2, 0, REG.joueurs)));
/** Mes lignes de raid pour les amis : [mois, part, dégâts], ce mois-ci et le précédent, qui peut se finir après le 1er. */
const raidLines = (D, state) => { const m = monthKey(D.now); return [m, prevMonth(m)].filter((k) => state.raid?.[k]).map((k) => [k, raidShare(D, k), Math.round(D.raidMonth[k] || 0)]); };
export function raidOf(D, state, cards, m) {
  const line = (c, me) => { const q = c.q?.find((x) => x[0] === m); return q && { n: c.n, me, share: q[1], d: q[2], min: Math.ceil(q[1] * REG.min), on: q[2] >= q[1] * REG.min }; };
  const L = [line({ n: state.profile.name || 'Toi', q: raidLines(D, state) }, 1), ...cards.map((c) => line(c, 0))].filter(Boolean).sort((a, b) => b.d - a.d), A = L.filter((x) => x.on);
  const hp = A.reduce((a, x) => a + x.share, 0), dmg = A.reduce((a, x) => a + Math.min(x.d, x.share * REG.max), 0), mine = L.find((x) => x.me);
  return { L, n: A.length, hp, left: Math.max(0, hp - dmg), mine, won: A.length >= REG.equipe && dmg >= hp && !!mine?.on };
}
export function shadow(D, state, exo) {
  const now = D.now, noon = parseDay(dayKey(now)), win = (a, b) => { const o = { sess: 0, dmg: 0, sets: 0, min: 0 }; for (const [k, d] of Object.entries(D.days)) { const age = Math.round((noon - parseDay(k)) / DAY); if (age >= a && age < b) { o.sess++; o.dmg += d.dmg; o.sets += d.sets; o.min += d.cardio || 0; } } return o; };
  const me = win(0, 30), sh = win(30, 60);
  let up = 0, base = 0;
  for (const h of Object.values(D.hist)) { const a = h.filter((x) => now - x.t < 30 * DAY), b = h.filter((x) => now - x.t >= 30 * DAY && now - x.t < 90 * DAY); if (a.length && b.length) { base += 100; up += (100 * Math.max(...a.map((x) => x.v))) / Math.max(...b.map((x) => x.v)); } }
  const n = base / 100;
  const rounds = [
    { n: 'Jours actifs', a: me.sess, b: sh.sess }, { n: 'Dégâts', a: Math.round(me.dmg), b: Math.round(sh.dmg) },
    { n: 'Séries validées', a: me.sets, b: sh.sets }, { n: 'Minutes d\'endurance', a: Math.round(me.min), b: Math.round(sh.min) },
    { n: 'Force moyenne', a: n ? Math.round((up / n) * 10) / 10 : 0, b: n ? 100 : 0, pct: 1 },
  ].filter((r) => r.a || r.b);
  const w = rounds.filter((r) => r.a > r.b).length, l = rounds.filter((r) => r.a < r.b).length;
  return { rounds, w, l, ready: sh.sess > 0 };
}

// ---------- Examen de rang ----------
export const examOpen = (state, D) => D.eligible > state.game.rank;
/** Un effort sérieux mais pas un max : 90 % du record estimé suffit, atteignable avec plusieurs reps. */
export function examCheck(D0, item, exo, profile) {
  if (item.ex) {
    const sets = item.ex.reduce((a, e) => a + doneSets(e).length, 0); const ok90 = new Set();
    for (const e of item.ex) { const ex = exo(e.id), b = D0.best[e.id]; if (!ex || !b) continue; const v = Math.max(0, ...doneSets(e).map((s) => (ex.t ? s.r : e1rm(ex, s, item.bw || profile.bw)))); if (v >= b.v * 0.9) ok90.add(e.id); }
    const strong = ok90.size;
    return { ok: sets >= 10 && strong >= 2, sets, strong };
  }
  const b = D0.cardioBest[item.sport], sc = enduranceScore(item, profile.scale || profile.kind);
  return { ok: !!b && sc > 0 && sc >= b.sc * 0.9, cardio: 1 };
}

// ---------- Quêtes ----------
const rng = (str) => { let h = 2166136261; for (const c of str) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h ^= h << 13; h ^= h >>> 17; h ^= h << 5; return ((h >>> 0) % 1e6) / 1e6; }; };
export const isRestDay = (state, t) => { const vals = Object.values(state.plan).flat(); return vals.length > 0 && !(state.plan[dow(t)] || []).length; };
export function makeQuests(state, D, exo, t) {
  const r = rng(dayKey(t) + (state.profile.name || '')), pick = (a) => a[Math.floor(r() * a.length)];
  if (isRestDay(state, t)) {
    const pool = [['stretch', 'Étire-toi 10 minutes'], ['walk', 'Marche 20 minutes'], ['sleep', 'Couche-toi à temps pour 8 h de sommeil'], ['mobility', 'Fais 5 minutes de mobilité hanches et épaules'], ['water', 'Bois un verre d\'eau à chaque repas']];
    const a = pool.splice(Math.floor(r() * pool.length), 1)[0], b = pool.splice(Math.floor(r() * pool.length), 1)[0], c = pool.splice(Math.floor(r() * pool.length), 1)[0];
    return { rest: true, q: [a, b, c].map(([k, n]) => ({ k, n, manual: true })) };
  }
  const plan = state.plan[dow(t)] || [], endu = plan.length && plan.every((x) => SPORTS[x]);
  const days = Object.values(D.days), avg = days.length ? days.reduce((a, d) => a + d.dmg, 0) / days.length : 0;
  const goal = Math.round(clamp(avg * (1 + r() * 0.1), 2000, 40000) / 500) * 500;
  if (endu) return { q: [{ k: 'cardio', goal: 20, n: 'Bouge 20 minutes en endurance' }, { k: 'dmg', goal, n: `Inflige ${goal.toLocaleString('fr-FR')} dégâts` }, { k: 'stretch', n: 'Étire-toi 5 minutes après l\'effort', manual: true }] };
  const rec = recovery(state, exo, t), weak = Object.keys(MUSCLES).filter((m) => !['trapezes', 'adducteurs', 'avantbras', 'lombaires'].includes(m) && rec[m] > 70).sort((a, b) => D.muscle[a] - D.muscle[b]).slice(0, 4);
  const m = pick(weak.length ? weak : ['pecs', 'dos', 'quadriceps']);
  return { q: [{ k: 'sets', goal: 10, n: 'Valide 10 séries' }, { k: 'muscle', m, goal: 3, n: `Travaille ce muscle, 3 séries : ${MUSCLES[m].toLowerCase()}` }, { k: 'dmg', goal, n: `Inflige ${goal.toLocaleString('fr-FR')} dégâts` }] };
}
export function questProgress(state, D, exo, key, q) {
  const d = D.days[key]; if (q.done) return 1; if (q.manual || !d) return 0;
  if (q.k === 'sets') return clamp(d.sets / q.goal, 0, 1);
  if (q.k === 'dmg') return clamp(d.dmg / q.goal, 0, 1);
  if (q.k === 'cardio') return clamp((d.cardio || 0) / q.goal, 0, 1);
  if (q.k === 'muscle') { let n = 0; for (const s of state.sessions) if (dayKey(s.start) === key) for (const e of s.ex) if (exo(e.id)?.m.includes(q.m)) n += doneSets(e).length; return clamp(n / q.goal, 0, 1); }
  return 0;
}

// ---------- Succès (chacun débloque un titre) ----------
export const FEATS = [
  ['first', 'Premier pas', 'Termine une séance', (D) => D.n >= 1], ['s10', 'Lancé', 'Termine 10 séances', (D) => D.n >= 10],
  ['s50', 'Acharné', 'Termine 50 séances', (D) => D.n >= 50], ['s100', 'Centurion', 'Termine 100 séances', (D) => D.n >= 100],
  ['pr1', 'Briseur de limites', 'Bats un record', (D) => D.prs.length >= 1], ['pr25', 'Hors norme', 'Bats 25 records', (D) => D.prs.length >= 25],
  ['w2', 'Régulier', 'Tiens ton objectif 2 semaines de suite', (D) => D.streak >= 2], ['w8', 'Inarrêtable', 'Tiens ton objectif 8 semaines de suite', (D) => D.streak >= 8],
  ['w26', 'Volonté de fer', 'Tiens ton objectif 26 semaines de suite', (D) => D.streak >= 26],
  ['t100', 'Porteur de monde', 'Cumule 100 000 dégâts', (D) => D.dmg >= 1e5], ['t1000', 'Force de la nature', 'Cumule 1 000 000 de dégâts', (D) => D.dmg >= 1e6],
  ['bench', 'Corps et barre', 'Développé couché à ton poids de corps', (D) => (D.best['Barbell_Bench_Press_-_Medium_Grip']?.v || 0) >= D.bwNow],
  ['squat', 'Jambes de titan', 'Squat à 1,5 fois ton poids de corps', (D) => (D.best.Barbell_Squat?.v || 0) >= D.bwNow * 1.5],
  ['dead', 'Arracheur de terre', 'Soulevé de terre à 2 fois ton poids de corps', (D) => (D.best.Barbell_Deadlift?.v || 0) >= D.bwNow * 2],
  ['pull', 'Au-dessus de la barre', 'Fais 10 tractions d\'affilée', (D) => (D.hist.Pullups || []).concat(D.hist['Chin-Up'] || []).some((h) => h.r >= 10)],
  ['r10', 'Coureur', 'Cours 10 km d\'une traite', (D) => (D.cardioBest.run?.km || 0) >= 10], ['r100', 'Avaleur de bitume', 'Cumule 100 km de course', (D) => D.km.run >= 100],
  ['b100', 'Rouleur', 'Cumule 100 km de vélo', (D) => D.km.bike >= 100], ['sw1', 'Nageur', 'Nage 1 km d\'une traite', (D) => (D.cardioBest.swim?.km || 0) >= 1],
  ['hyb', 'Hybride', '50 de force et 50 d\'endurance', (D) => D.strength >= 50 && D.endurance >= 50],
  ['boss1', 'Tueur de boss', 'Vaincs un boss mensuel', (D) => D.bossWins.length >= 1], ['boss6', 'Fléau des colosses', 'Vaincs 6 boss mensuels', (D) => D.bossWins.length >= 6], ['raid1', 'Frères d\'armes', 'Gagne un raid entre amis', (D) => D.raidWins.length >= 1],
  ['rC', 'Rang C', 'Atteins le rang C', (D, s) => s.game.rank >= 2], ['rA', 'Rang A', 'Atteins le rang A', (D, s) => s.game.rank >= 4], ['rS', 'Rang S', 'Atteins le rang S', (D, s) => s.game.rank >= 5],
].map(([id, n, d, f]) => ({ id, n, d, f }));
export const featsOf = (D, state) => { D.n = state.sessions.length + state.cardio.length; return FEATS.filter((f) => f.f(D, state)).map((f) => f.id); };

// ---------- Classement entre amis ----------
/** 0-1000 : force ou endurance relative (400), progression (300), régularité (300). */
export function leagueScore(D) {
  let up = 0, n = 0;
  for (const h of Object.values(D.hist)) { const a = h.filter((x) => D.now - x.t < 28 * DAY), b = h.filter((x) => D.now - x.t >= 28 * DAY && D.now - x.t < 120 * DAY); if (a.length && b.length) { up += Math.max(...a.map((x) => x.v)) / Math.max(...b.map((x) => x.v)) - 1; n++; } }
  const prog = clamp((n ? (up / n) * 100 : 0) / 6, 0, 1) * 0.7 + clamp(D.prs.filter((p) => D.now - p.t < 28 * DAY).length / 8, 0, 1) * 0.3;
  const base = Math.max(D.strength, D.endurance);
  return { base: Math.round((base / 120) * 400), prog: Math.round(prog * 300), reg: Math.round(D.regularity * 3), get total() { return this.base + this.prog + this.reg; } };
}
/** Seules ces données sont partagées avec les amis : ni poids, ni séances, ni mensurations. */
export function publicCard(state, D) {
  const l = leagueScore(D), m = monthKey(D.now);
  return { v: 1, i: state.profile.pid, n: (state.profile.name || 'Anonyme').slice(0, 20), k: state.profile.kind, r: state.game.rank, l: D.level, b: state.profile.start === 2 ? 2 : 1, f: D.plus ? 1 : 0, t: state.profile.title || '', s: [l.base, l.prog, l.reg], w: D.streak, m, d: Math.round(D.dmgMonth[m] || 0), q: raidLines(D, state), at: D.now };
}
/** Les cartes viennent d'autres personnes : on n'accepte que des types et des bornes connus. */
export function cleanCard(c) {
  if (!c || typeof c !== 'object' || c.v !== 1 || !/^[a-z0-9]{6,24}$/.test(c.i)) return null;
  const num = (x, max) => (Number.isFinite(x) ? clamp(Math.round(x), 0, max) : 0);
  const s = Array.isArray(c.s) ? c.s : [];
  return { v: 1, i: c.i, n: String(c.n || 'Anonyme').slice(0, 20), k: c.k === 'f' ? 'f' : 'm', r: num(c.r, 7), l: num(c.l, 999), b: c.b === 2 ? 2 : 1, f: c.f === 1 ? 1 : 0, t: FEATS.some((f) => f.id === c.t) ? c.t : '', s: [num(s[0], 400), num(s[1], 300), num(s[2], 300)], w: num(c.w, 999), m: /^\d{4}-\d\d$/.test(c.m) ? c.m : '', d: num(c.d, 1e8), q: (Array.isArray(c.q) ? c.q : []).filter((x) => Array.isArray(x) && /^\d{4}-\d\d$/.test(x[0])).slice(0, 2).map((x) => [x[0], Math.max(1e4, num(x[1], 3e6)), num(x[2], 1e8)]), at: num(c.at, 4e12) };
}

// ---------- Programmes ----------
const x = (id, sets, lo, hi) => ({ id, sets, lo, hi });
export const PROGRAMS = [
  { id: 'full', n: 'Full body', lvl: 'Débutant', d: '3 séances par semaine, tout le corps à chaque fois. Le meilleur point de départ.', plan: { 0: ['A'], 2: ['B'], 4: ['A'] }, r: {
    A: { n: 'Full body A', ex: [x('Goblet_Squat', 3, 8, 12), x('Dumbbell_Bench_Press', 3, 8, 12), x('Wide-Grip_Lat_Pulldown', 3, 8, 12), x('Dumbbell_Shoulder_Press', 2, 8, 12), x('Lying_Leg_Curls', 2, 10, 15), x('Plank', 3, 30, 60)] },
    B: { n: 'Full body B', ex: [x('Leg_Press', 3, 8, 12), x('Pushups', 3, 8, 20), x('Seated_Cable_Rows', 3, 8, 12), x('Romanian_Deadlift', 3, 8, 12), x('Dumbbell_Bicep_Curl', 2, 10, 15), x('Triceps_Pushdown_-_Rope_Attachment', 2, 10, 15)] } } },
  { id: 'ul', n: 'Haut / Bas', lvl: 'Intermédiaire', d: '4 séances par semaine, chaque muscle travaillé deux fois.', plan: { 0: ['H1'], 1: ['B1'], 3: ['H2'], 4: ['B2'] }, r: {
    H1: { n: 'Haut du corps 1', ex: [x('Barbell_Bench_Press_-_Medium_Grip', 4, 6, 8), x('Bent_Over_Barbell_Row', 4, 6, 10), x('Dumbbell_Shoulder_Press', 3, 8, 12), x('Wide-Grip_Lat_Pulldown', 3, 8, 12), x('Side_Lateral_Raise', 3, 12, 20), x('Barbell_Curl', 3, 8, 12)] },
    B1: { n: 'Bas du corps 1', ex: [x('Barbell_Squat', 4, 6, 8), x('Romanian_Deadlift', 3, 8, 10), x('Leg_Press', 3, 10, 12), x('Lying_Leg_Curls', 3, 10, 15), x('Standing_Calf_Raises', 4, 10, 15)] },
    H2: { n: 'Haut du corps 2', ex: [x('Incline_Dumbbell_Press', 4, 8, 12), x('Pullups', 4, 5, 10), x('Cable_Crossover', 3, 12, 15), x('Seated_Cable_Rows', 3, 8, 12), x('Face_Pull', 3, 12, 20), x('EZ-Bar_Skullcrusher', 3, 8, 12)] },
    B2: { n: 'Bas du corps 2', ex: [x('Barbell_Deadlift', 3, 4, 6), x('Split_Squat_with_Dumbbells', 3, 8, 12), x('Barbell_Hip_Thrust', 3, 8, 12), x('Leg_Extensions', 3, 12, 15), x('Seated_Calf_Raise', 4, 12, 20)] } } },
  { id: 'ppl', n: 'Push / Pull / Legs', lvl: 'Intermédiaire', d: '3 séances par semaine : pousser, tirer, jambes. À doubler si tu es très régulier.', plan: { 0: ['P'], 2: ['T'], 4: ['J'] }, r: {
    P: { n: 'Push', ex: [x('Barbell_Bench_Press_-_Medium_Grip', 4, 6, 10), x('Standing_Military_Press', 3, 6, 10), x('Incline_Dumbbell_Press', 3, 8, 12), x('Side_Lateral_Raise', 4, 12, 20), x('Triceps_Pushdown', 3, 10, 15)] },
    T: { n: 'Pull', ex: [x('Pullups', 4, 5, 10), x('Bent_Over_Barbell_Row', 4, 6, 10), x('Close-Grip_Front_Lat_Pulldown', 3, 8, 12), x('Face_Pull', 3, 12, 20), x('EZ-Bar_Curl', 3, 8, 12), x('Hammer_Curls', 3, 10, 15)] },
    J: { n: 'Legs', ex: [x('Barbell_Squat', 4, 6, 10), x('Romanian_Deadlift', 3, 8, 12), x('Leg_Press', 3, 10, 15), x('Seated_Leg_Curl', 3, 10, 15), x('Standing_Calf_Raises', 4, 10, 15)] } } },
  { id: 'five', n: 'Force 5×5', lvl: 'Tous niveaux', d: '3 séances courtes sur les grands mouvements, pour faire grimper tes maxis.', plan: { 0: ['A'], 2: ['B'], 4: ['A'] }, r: {
    A: { n: 'Force A', ex: [x('Barbell_Squat', 5, 5, 5), x('Barbell_Bench_Press_-_Medium_Grip', 5, 5, 5), x('Bent_Over_Barbell_Row', 5, 5, 5)] },
    B: { n: 'Force B', ex: [x('Barbell_Squat', 5, 5, 5), x('Standing_Military_Press', 5, 5, 5), x('Barbell_Deadlift', 2, 5, 5)] } } },
  { id: 'home', n: 'Poids du corps', lvl: 'Débutant', d: '3 séances chez toi, sans matériel.', plan: { 0: ['A'], 2: ['B'], 4: ['A'] }, r: {
    A: { n: 'Maison A', ex: [x('Pushups', 4, 8, 20), x('Bodyweight_Squat', 4, 15, 30), x('Butt_Lift_Bridge', 3, 15, 25), x('Bench_Dips', 3, 8, 15), x('Plank', 3, 30, 60)] },
    B: { n: 'Maison B', ex: [x('Bodyweight_Walking_Lunge', 4, 12, 24), x('Incline_Push-Up', 3, 12, 25), x('Single_Leg_Glute_Bridge', 3, 10, 20), x('Superman', 3, 20, 40), x('Mountain_Climbers', 3, 30, 60)] } } },
  { id: 'hybrid', n: 'Hybride force + endurance', lvl: 'Intermédiaire', d: '2 séances de muscu, 1 course, 1 vélo et 1 natation par semaine. Le chemin vers le rang SSS.', plan: { 0: ['A'], 1: ['run'], 3: ['B'], 4: ['swim'], 5: ['bike'] }, r: {
    A: { n: 'Hybride A', ex: [x('Barbell_Squat', 4, 5, 8), x('Barbell_Bench_Press_-_Medium_Grip', 4, 6, 10), x('Pullups', 4, 5, 10), x('Plank', 3, 40, 60)] },
    B: { n: 'Hybride B', ex: [x('Romanian_Deadlift', 4, 6, 10), x('Dumbbell_Shoulder_Press', 3, 8, 12), x('One-Arm_Dumbbell_Row', 3, 8, 12), x('Split_Squat_with_Dumbbells', 3, 8, 12), x('Standing_Calf_Raises', 3, 12, 15)] } } },
];

const newPid = () => Array.from(crypto.getRandomValues(new Uint8Array(10)), (b) => (b % 36).toString(36)).join('');
export const emptyState = () => ({ v: 1, profile: { name: '', kind: 'm', start: 0, scale: 'm', bw: 75, target: 3, rest: 120, title: '', birth: 0, hrmax: 0, on: false, pid: newPid() }, sessions: [], cardio: [], routines: [], plan: {}, custom: [], measures: [], quests: {}, game: { rank: 0, exams: [], seen: [], trial: null }, friends: [], raid: {}, active: null, del: {}, zero: 0, upd: 0 });
