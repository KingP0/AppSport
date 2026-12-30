// Règles du jeu et calculs. Aucun accès à l'écran ici : tout est testable avec `node tests/core.test.mjs`.

export const RANKS = ['E', 'D', 'C', 'B', 'A', 'S', 'SS', 'SSS'];
export const RANK_MIN = [0, 15, 30, 50, 70, 80, 90, 100]; // puissance minimale de chaque rang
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
  quete: 25, quetePlan: 40, queteLibre: 10, bonus: 20, bonusLibre: 10, examen: 250, // quetePlan : la séance prévue ; queteLibre : à cocher soi-même ; bonus : les trois quêtes du jour
  // Boss de la semaine : vie = dégâts d'une séance habituelle x séances attendues dans la semaine x difficulté
  seance: [4500, 5500, 6500, 8000, 10000, 12000, 14000, 16000], // dégâts d'une séance attendus par rang, tant qu'on ne connaît pas le joueur
  bas: 0.6, // une séance habituelle ne compte jamais moins que cette part de la référence du rang
  jours: 90, // on regarde les 90 jours d'avant
  debut: 2, // une première semaine, même commencée tard, vaut au moins 2 séances
  dur: 1.08, durRang: 0.02, // difficulté : 1,08 au rang E, + 0,02 par rang
  bossXp: 75, bossRang: 15, bonusMax: 0.5, // XP, plus par rang, et jusqu'à +50 % si on dépasse sa vie
  regularite: 0.08, // part de la régularité dans la puissance
  // Raid
  raidDur: 1.3, min: 0.2, max: 1.2, faible: 1.5, equipe: 2, // part = boss x 1,3 ; minimum pour compter ; plafond par joueur ; bonus de la faiblesse ; joueurs actifs nécessaires
  // Raids du mois depuis janvier 2027, un réglage par rang de E à SSS
  raids: { seances: [6, 7, 8, 9, 10, 12, 13, 14], max: [3, 4, 4, 5, 6, 7, 8, 9], xp: [400, 500, 650, 900, 1200, 1600, 2000, 2400], solo: 1.4, facile: 0.1, plancher: 0.6, place: 7 }, // part = tes séances habituelles x séances ; seul : vie x 1,4 ; 10 % plus facile par rang au-dessus ; part minimale ; jours pour garder sa place sans séance
  // Raid de décembre 2026 (ancienne règle)
  raidXp: 1000, raidRang: 150, parJoueur: 0.05, joueurs: 5, // XP, plus par rang, +5 % par joueur au-delà de 2 (5 au plus)
};
/** Règles d'avant janvier 2027 : gardées pour que les victoires déjà obtenues ne changent pas. */
const AVANT = { bossXp: 300, bossRang: 60, dur: 1.02, durRang: 0.015, raidDur: 1.25, max: 1.5, ref: [45e3, 58e3, 72e3, 85e3, 104e3, 124e3, 143e3, 163e3], mois: [0.5, 0.3, 0.2] }, NOUVEAU = '2027-01';
export const regOf = (m) => (m < NOUVEAU ? { ...REG, ...AVANT } : REG);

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

// ---------- Calisthénie ----------
/** Points selon les répétitions (ou les secondes) au poids du corps. */
const REPS = { tire: [[1, 30], [6, 52], [13, 74], [24, 100], [34, 118]], pompe: [[5, 25], [18, 50], [41, 74], [68, 100], [99, 118]], dips: [[1, 25], [8, 52], [20, 74], [35, 100], [50, 118]], squat: [[15, 20], [40, 45], [80, 65], [150, 85]], nordic: [[1, 45], [5, 70], [12, 100]], abdos: [[5, 28], [12, 50], [25, 75], [40, 100]], planche: [[20, 20], [60, 45], [120, 68], [240, 100]] };
/** Exercice : [famille, barème, coefficient de difficulté]. Ces exercices comptent en calisthénie, pas en haut ni en bas du corps. */
export const CALI = {
  Pullups: ['tirer', 'tire', 1], 'Chin-Up': ['tirer', 'tire', 0.95], 'V-Bar_Pullup': ['tirer', 'tire', 0.95], 'Band_Assisted_Pull-Up': ['tirer', 'tire', 0.4], Inverted_Row: ['tirer', 'tire', 0.5],
  Pushups: ['pousser', 'pompe', 1], 'Push-Up_Wide': ['pousser', 'pompe', 1], 'Push-Ups_With_Feet_Elevated': ['pousser', 'pompe', 1.25], 'Incline_Push-Up': ['pousser', 'pompe', 0.6], 'Dips_-_Chest_Version': ['pousser', 'dips', 1], 'Dips_-_Triceps_Version': ['pousser', 'dips', 1], Bench_Dips: ['pousser', 'dips', 0.45],
  Bodyweight_Squat: ['jambes', 'squat', 1], Bodyweight_Walking_Lunge: ['jambes', 'squat', 1.4], Freehand_Jump_Squat: ['jambes', 'squat', 1.5], Butt_Lift_Bridge: ['jambes', 'squat', 0.7], Single_Leg_Glute_Bridge: ['jambes', 'squat', 1.3], Natural_Glute_Ham_Raise: ['jambes', 'nordic', 1],
  Plank: ['tronc', 'planche', 1], Side_Bridge: ['tronc', 'planche', 1.4], Superman: ['tronc', 'planche', 0.8], Knee_Hip_Raise_On_Parallel_Bars: ['tronc', 'abdos', 1], Flat_Bench_Lying_Leg_Raise: ['tronc', 'abdos', 0.8], Ab_Roller: ['tronc', 'abdos', 1.4], Barbell_Ab_Rollout: ['tronc', 'abdos', 1.4], Crunches: ['tronc', 'abdos', 0.4], Reverse_Crunch: ['tronc', 'abdos', 0.5], Russian_Twist: ['tronc', 'abdos', 0.4], 'Hyperextensions_Back_Extensions': ['tronc', 'abdos', 0.6],
};
const femme = (f) => (f === 'tirer' || f === 'pousser' ? 0.5 : 0.8);
export function caliScore(ex, st, bw, scale) {
  const [f, b, m] = CALI[ex.id], L = REPS[b], poids = bw * (ex.b || 0);
  const n = (!ex.t && st.k && poids ? 30 * (((poids + st.k) * (1 + st.r / 30)) / poids - 1) : st.r) * m / (scale === 'f' ? femme(f) : 1);
  return n >= L.at(-1)[0] ? L.at(-1)[1] : interp(L, n); // un lest compte comme des répétitions en plus
}

// ---------- Disciplines et puissance ----------
/** Six disciplines notées sur 100. Chaque exercice compte dans une seule. */
export const DISC = { haut: 'Haut du corps', bas: 'Bas du corps', run: 'Course', bike: 'Vélo', swim: 'Natation', cali: 'Calisthénie' };
const HAUT = ['pecs', 'dos', 'epaules', 'biceps', 'triceps', 'trapezes', 'avantbras', 'abdos'], BAS = ['quadriceps', 'ischios', 'fessiers', 'mollets', 'adducteurs', 'lombaires'];
const moy = (L, n) => [...L, ...Array(n).fill(0)].sort((a, b) => b - a).slice(0, n).reduce((a, b) => a + b, 0) / n;
function disciplines(D, exo) {
  const m = {}; for (const [id, b] of Object.entries(D.best)) { const ex = exo(id); if (!ex || CALI[id]) continue; for (const x of ex.m) m[x] = Math.max(m[x] || 0, b.sc); for (const x of ex.s || []) m[x] = Math.max(m[x] || 0, b.sc * 0.6); }
  return { haut: moy(HAUT.map((x) => m[x] || 0), 4), bas: moy(BAS.map((x) => m[x] || 0), 3), run: D.cardioBest.run?.sc || 0, bike: D.cardioBest.bike?.sc || 0, swim: D.cardioBest.swim?.sc || 0, cali: moy(Object.values(D.cali), 3) };
}
/** Meilleure discipline + jusqu'à 10 points pour chacune des trois suivantes, puis 8 % de régularité. */
export function powerOf(disc, reg) { const L = Object.values(disc).sort((a, b) => b - a); return Math.round((1 - REG.regularite) * (L[0] + L.slice(1, 4).reduce((a, v) => a + clamp((v - 30) / 4, 0, 10), 0)) + REG.regularite * reg); }

// ---------- Bilan complet ----------
export const levelFromXp = (xp) => Math.floor(Math.pow(Math.max(0, xp) / 250, 1 / 1.5)) + 1;
export const xpForLevel = (l) => Math.ceil(250 * Math.pow(l - 1, 1.5));
export const doneSets = (e) => e.sets.filter((s) => s.done && s.r > 0);

/** Recalcule tout à partir de l'historique : rien n'est stocké en double, donc rien ne peut se désynchroniser. */
export function derive(state, exo, now = Date.now()) {
  const p = state.profile, scale = p.scale || p.kind || 'm';
  const D = { best: {}, prs: [], sess: {}, card: {}, dmgMonth: {}, dmgWeek: {}, raidMonth: {}, exams: state.game.exams || [], rank: state.game.rank, hp: state.hp || {}, target: p.target || 3, sids: new Set(state.sessions.map((s) => s.id)), cali: {}, hits: [], days: {}, weeks: {}, sets: 0, dmg: 0, km: { run: 0, bike: 0, swim: 0, walk: 0, row: 0 }, cardioBest: {}, questXp: 0, hist: {} };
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
        let top = 0, topSet = null, cs = 0;
        for (const st of doneSets(e)) {
          nset++; hit(volumeOf(ex, st, bw), LOWER.has(ex.m[0]) ? 'bas' : 'haut');
          const v = ex.t ? st.r : e1rm(ex, st, bw);
          if (v > top) { top = v; topSet = st; }
          if (CALI[e.id]) cs = Math.max(cs, caliScore(ex, st, bw, scale));
        }
        if (!top) continue;
        const b = D.best[e.id];
        (D.hist[e.id] ||= []).push({ t, v: top, k: topSet.k, r: topSet.r });
        const sc = CALI[e.id] ? cs : strengthScore(ex, top, bw, scale); if (cs) { const f = CALI[e.id][0]; D.cali[f] = Math.max(D.cali[f] || 0, cs); }
        if (!b) D.best[e.id] = { v: top, t, k: topSet.k, r: topSet.r, sc };
        else {
          if (top > b.v * 1.001) { pr({ t, id: e.id, v: top, prev: b.v, k: topSet.k, r: topSet.r, sid: s.id }); prs++; Object.assign(b, { v: top, t, k: topSet.k, r: topSet.r }); }
          b.sc = Math.max(b.sc, sc);
        }
      }
      gain = nset * REG.serie + dmg / REG.parDegats;
      D.sets += nset; if (!nset) gain = 0;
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
    const own = c && D.sids.has(c.sid); // course ou vélo fait pendant une séance : compté avec elle
    if (own && D.sess[c.sid]) { const i = D.sess[c.sid]; i.xp += gain; i.dmg += info.dmg; i.prs += prs; }
    if (raid) D.hits.push([t, raid]);
    D.dmg += dmg; D.dmgWeek[wk] = (D.dmgWeek[wk] || 0) + dmg; { const m = monthKey(t); D.dmgMonth[m] = (D.dmgMonth[m] || 0) + dmg; D.raidMonth[m] = (D.raidMonth[m] || 0) + raid; }
    const dd = (D.days[dk] ||= { dmg: 0, xp: 0, sets: 0, n: 0, min: 0, run: 0 });
    dd.dmg += dmg; dd.xp += gain; dd.sets += nset; if (!own) dd.n++; dd.min += own ? 0 : c ? c.min || 0 : s.end ? Math.min(240, (s.end - s.start) / 6e4) : 0; if (c) dd.cardio = (dd.cardio || 0) + (c.min || 0);
    (D.weeks[wk] ||= new Set()).add(dk);
  }
  for (const [d, q] of Object.entries(state.quests)) { const n = q.q.filter((x) => x.done).length, g = q.q.reduce((a, x) => a + (x.done ? questXp(x) : 0), 0) + (n === q.q.length && n ? questBonus(q) : 0); D.questXp += g; if (lastExam && d <= dayKey(lastExam)) xpRank += g; }
  // Boss vaincus : ceux des mois de 2026, puis ceux des semaines
  D.bossWins = [...Object.keys(D.dmgMonth).filter((m) => m < NOUVEAU), ...Object.keys(D.dmgWeek).filter((w) => w >= SEMAINES)].filter((k) => bossDmg(D, k) >= bossHp(D, k));
  D.raidWins = Object.entries(state.raid || {}).filter(([m, r]) => r.won && (D.raidMonth[m] || 0) >= REG.min * raidShare(D, m)).map(([m]) => m);
  D.rwins = Object.entries(state.raids || {}).flatMap(([m, R]) => Object.entries(R).filter(([, e]) => e.won).map(([k, e]) => ({ m, r: +k, xp: raidGain(+k, raidDmg(D, e, m), e.s, e.n) }))).filter((x) => x.xp);
  const combat = (ok) => D.rwins.filter((x) => ok(x.m)).reduce((a, x) => a + x.xp, 0) + D.bossWins.filter(ok).reduce((a, m) => a + bossXp(D, m), 0) + D.raidWins.filter(ok).reduce((a, m) => a + raidXp(D, m, state.raid[m].n), 0);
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
  D.disc = disciplines(D, exo); D.power = powerOf(D.disc, D.regularity);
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
/** Boss par semaine depuis le 28 décembre 2026, un nouveau chaque lundi. Une clé de 10 caractères est une semaine, de 7 un mois. */
export const SEMAINES = '2026-12-28';
const sem = (k) => k.length === 10, debutDe = (k) => parseDay(sem(k) ? k : k + '-01');
export const bossOf = (k) => (sem(k) ? Math.round(parseDay(k) / (7 * DAY)) + 2 : monthIdx(k)) % 4;
export const bossDmg = (D, k) => (sem(k) ? D.dmgWeek : D.dmgMonth)[k] || 0;
/** Rang au premier jour du mois ou de la semaine : passer un rang en plein combat ne change pas la vie du boss. */
export function rankAt(D, m) {
  if (!D.exams.length) return D.rank; const t = debutDe(m) - DAY / 2, L = [...D.exams].sort((a, b) => a.t - b.t), past = L.filter((x) => x.t < t);
  return past.length ? past.at(-1).r : Math.max(0, L[0].r - 1);
}
/** Part du mois jouée par quelqu'un qui débute : un premier mois commencé le 20 ne vaut pas un mois plein. */
const jours = (m) => { if (sem(m)) return 7; const [y, k] = m.split('-').map(Number); return new Date(y, k, 0).getDate(); };
const firstPart = (D, m) => { const n = jours(m); return Math.max(0.25, (n - new Date(D.first || D.now).getDate() + 1) / n); };
const vieuxRef = (D, m) => {
  const f = monthKey(D.first || D.now), ref = AVANT.ref[rankAt(D, m)]; if (m <= f) return ref * firstPart(D, m);
  let k = m, sum = 0, w = 0; for (const x of AVANT.mois) { k = prevMonth(k); if (k < f) break; sum += (x * (D.dmgMonth[k] || 0)) / (k === f ? firstPart(D, k) : 1) * (jours(m) / jours(k)); w += x; }
  return Math.max(sum / w, ref * 0.35);
};
/** Habitudes du joueur au début du mois ou de la semaine m : seance (dégâts d'un jour d'entraînement) et n (séances attendues d'ici la fin). */
export function habits(D, m, rang = rankAt(D, m)) {
  const t0 = debutDe(m), f = D.first ? parseDay(dayKey(D.first)) : 0, ref = REG.seance[rang], neuf = !f || f >= t0, plan = (D.target * jours(m)) / 7;
  const L = Object.entries(D.days).filter(([d, x]) => x.dmg > 0 && (neuf ? (sem(m) ? weekKey(parseDay(d)) === m : d.startsWith(m)) : parseDay(d) < t0 && parseDay(d) >= t0 - REG.jours * DAY)).sort(([a], [b]) => (a < b ? -1 : 1)).map(([, x]) => x.dmg), use = neuf ? L.slice(0, 3) : L;
  const seance = use.length ? Math.max(use.reduce((a, b) => a + b, 0) / use.length, ref * REG.bas) : ref;
  if (neuf) return { seance, n: Math.max(REG.debut, (plan * (jours(m) - Math.max(0, Math.round(((f || parseDay(dayKey(D.now))) - t0) / DAY)))) / jours(m)), prises: L.length, neuf };
  return { seance, n: Math.max(plan, (L.length / clamp((t0 - f) / DAY, 28, REG.jours)) * jours(m)), prises: L.length, neuf };
}
/** La vie est fixée une fois pour toutes : dès le lundi pour un joueur connu, après sa première séance pour un nouveau. Renvoie les semaines à enregistrer. */
export const freezeHp = (D) => Object.fromEntries([...new Set([...Object.keys(D.dmgWeek), weekKey(D.now)])].filter((w) => w >= SEMAINES && !D.hp[w] && D.first).map((w) => [w, habits(D, w)]).filter(([, h]) => !h.neuf || h.prises).map(([w]) => [w, bossHp(D, w)]));
const mille = (x) => Math.round(x / 1000) * 1000;
export function bossHp(D, m) {
  if (D.hp[m]) return D.hp[m]; const g = sem(m) ? REG : regOf(m), dur = g.dur + g.durRang * rankAt(D, m); if (!sem(m) && m < NOUVEAU) return mille(vieuxRef(D, m) * dur);
  const h = habits(D, m); return mille(h.seance * h.n * dur);
}
export const bossXp = (D, m) => { const g = sem(m) ? REG : regOf(m); return Math.round((g.bossXp + g.bossRang * rankAt(D, m)) * (1 + clamp(bossDmg(D, m) / bossHp(D, m) - 1, 0, REG.bonusMax))); };
export const questXp = (q) => (q.manual ? REG.queteLibre : q.k === 'plan' || q.k === 'sport' ? REG.quetePlan : REG.quete);
export const questBonus = (d) => (d.q.every((x) => x.manual) ? REG.bonusLibre : REG.bonus);

// Raid : chaque inscrit apporte une part de vie à son niveau. Il ne compte (vie et dégâts) qu'après en avoir retiré 20 %.
export const WEAK = { haut: 'Haut du corps', bas: 'Jambes', endu: 'Endurance' };
/** Faiblesse du boss de raid : change chaque lundi, la même pour tout le monde. */
export const weakOf = (t) => Object.keys(WEAK)[Math.round(parseDay(weekKey(t)) / (7 * DAY)) % 3];
export const raidShare = (D, m) => mille(bossHp(D, m) * regOf(m).raidDur);
export const raidXp = (D, m, n) => Math.round((REG.raidXp + REG.raidRang * rankAt(D, m)) * clamp((D.raidMonth[m] || 0) / raidShare(D, m), 0, regOf(m).max) * (1 + REG.parJoueur * clamp((n || 2) - 2, 0, REG.joueurs)));
/** Mes lignes de raid pour les amis : [mois, part, dégâts], ce mois-ci et le précédent, qui peut se finir après le 1er. */
const raidLines = (D, state) => { const m = monthKey(D.now); return [m, prevMonth(m)].filter((k) => state.raid?.[k]).map((k) => [k, raidShare(D, k), Math.round(D.raidMonth[k] || 0)]); };
export function raidOf(D, state, cards, m) {
  const line = (c, me) => { const q = c.q?.find((x) => x[0] === m); return q && { n: c.n, me, share: q[1], d: q[2], min: Math.ceil(q[1] * REG.min), on: q[2] >= q[1] * REG.min }; };
  const L = [line({ n: state.profile.name || 'Toi', q: raidLines(D, state) }, 1), ...cards.map((c) => line(c, 0))].filter(Boolean).sort((a, b) => b.d - a.d), A = L.filter((x) => x.on);
  const hp = A.reduce((a, x) => a + x.share, 0), dmg = A.reduce((a, x) => a + Math.min(x.d, x.share * regOf(m).max), 0), mine = L.find((x) => x.me);
  return { L, n: A.length, hp, left: Math.max(0, hp - dmg), mine, won: A.length >= REG.equipe && dmg >= hp && !!mine?.on };
}
// ---------- Raids du mois : trois rangs, seul ou à plusieurs, un à la fois ----------
export const RAIDS_DES = '2027-01';
/** Trois raids : un facile, un moyen, un difficile. Les mêmes pour tous, sauf un remplacé si besoin par le rang du joueur. */
export function raidSet(m, rank) {
  const i = monthIdx(m), L = [[0, 1, 2][i % 3], [3, 4][i % 2], [5, 6, 7][i % 3]]; if (L.includes(rank)) return L;
  let k = 0; L.forEach((x, j) => { if (Math.abs(x - rank) < Math.abs(L[k] - rank)) k = j; }); L[k] = rank; return L;
}
export const raidBoss = (m, r, set) => (bossOf(m) + 1 + (set.includes(r) ? set.indexOf(r) : r < 3 ? 0 : r < 5 ? 1 : 2)) % 4;
/** Part de vie d'un joueur : à son niveau, plus facile s'il dépasse le rang du raid, jamais sous un minimum. */
export const raidPart = (D, m, r) => { const R = REG.raids, ref = habits(D, m, Math.min(rankAt(D, m), r)).seance * Math.max(0.5, 1 - R.facile * Math.max(0, D.rank - r)); return mille(R.seances[r] * Math.max(ref, REG.seance[r] * R.plancher)); };
export const raidGain = (r, d, s, n) => (d > 0 ? Math.round(REG.raids.xp[r] * clamp(d / s, 0, REG.max) * (1 + REG.parJoueur * clamp((n || 1) - 2, 0, REG.joueurs))) : 0);
/** Dégâts faits pendant un raid : du jour de l'inscription (sans ce qui a déjà servi pour un autre raid) à la victoire. */
export const raidDmg = (D, e, m) => D.hits.reduce((a, [t, d]) => a + (t >= e.f && t <= (e.won || e.out || Infinity) && monthKey(t) === m ? d : 0), 0);
export const raidStart = (state, now) => Math.max(new Date(now).setHours(0, 0, 0, 0), ...Object.values(state.raids || {}).flatMap((R) => Object.values(R).map((e) => e.won || e.out || 0)));
const perdue = (inn, d, now) => !d && now - inn > REG.raids.place * DAY; // inscrit sans séance : la place se libère
/** Le raid en cours, ou null. */
export function raidNow(D, state, m = monthKey(D.now)) { for (const [k, e] of Object.entries(state.raids?.[m] || {})) if (!e.won && !e.out && !perdue(e.in, raidDmg(D, e, m), D.now)) return { r: +k, e }; return null; }
const raidPub = (D, state) => { const m = monthKey(D.now); return [prevMonth(m), m].flatMap((k) => Object.entries(state.raids?.[k] || {}).filter(([, e]) => !e.out && !e.solo).map(([r, e]) => [k, +r, e.g, e.in, e.s, Math.round(raidDmg(D, e, k)), e.won ? 1 : 0])); };
/** Un raid vu par ce joueur : son groupe s'il participe, sinon le premier groupe qui a une place. */
export function raidView(D, state, cards, m, r) {
  const R = REG.raids, now = D.now, e = state.raids?.[m]?.[r], d = e ? Math.round(raidDmg(D, e, m)) : 0, me = e && !e.out && (e.won || !perdue(e.in, d, now)) ? { me: 1, i: state.profile.pid, n: state.profile.name || 'Toi', rk: state.game.rank, g: e.g, in: e.in, s: e.s, d, won: !!e.won } : null;
  const all = cards.flatMap((c) => (c.p || []).filter((x) => x[0] === m && x[1] === r).map((x) => ({ i: c.i, n: c.n, rk: c.r, g: x[2], in: x[3], s: x[4], d: x[5], won: !!x[6] }))).filter((x) => x.won || !perdue(x.in, x.d, now));
  const groupe = (g) => all.filter((x) => x.g === g), max = R.max[r], ordre = (a, b) => a.in - b.in || (a.i < b.i ? -1 : 1);
  let libre = 0; while (groupe(libre).length >= max || groupe(libre).some((x) => x.won) || (me && libre === me.g)) libre++;
  let L = (me ? [...(e.solo ? [] : groupe(me.g)), me] : groupe(libre)).sort(ordre); const trop = !!me && !me.won && L.indexOf(me) >= max; L = L.slice(0, max); if (me?.won && !L.includes(me)) L[max - 1] = me;
  const A = L.filter((x) => x.d > 0), F = A.filter((x) => x.d >= x.s * REG.min), part = raidPart(D, m, r), lone = A[0] || me || { rk: state.game.rank };
  // Une part de vie s'ajoute seulement quand le joueur s'y met vraiment : venir une fois ne pénalise pas les autres. Seul, c'est plus dur.
  const hp = Math.round((F.length ? F.reduce((a, x) => a + x.s, 0) : Math.max(0, ...(A.length ? A : L).map((x) => x.s)) || part) * (A.length <= 1 && lone.rk >= r ? R.solo : 1)), dmg = L.reduce((a, x) => a + x.d, 0);
  const fini = L.some((x) => !x.me && x.won), won = !!me && !trop && d > 0 && (fini || (dmg >= hp && (A.length > 1 || me.rk >= r)));
  return { L: L.sort((a, b) => b.d - a.d || ordre(a, b)), me, n: A.length, hp, left: me?.won || won ? 0 : Math.max(1, hp - dmg), won, bouge: !!me && !me.won && (trop || (fini && !d)), libre, max, min: state.game.rank >= r ? 1 : 2, xp: R.xp[r], part };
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

// ---------- Guide des rangs ----------
/** Exemples concrets par rang pour une discipline. */
export function reperes(exo, bw, scale, d) {
  const cible = (id, q) => { const e = exo(id), f = scale === 'f' ? (LOWER.has(e.m[0]) ? 0.77 : 0.63) : 1; return (q / 100) * e.r * f * 75 * Math.pow(bw / 75, 0.67); };
  const reps = (b, q) => { let n = 1; while (n < 400 && interp(REPS[b], n / (scale === 'f' ? 0.5 : 1)) < q) n++; return n === 1 && interp(REPS[b], 1) > q + 5 ? '–' : n; }, tps = (q) => { const e = ENDU[d]; let v = 0.5; while (v < 60 && interp(e.pts, v * (scale === 'f' ? 1.11 : 1)) < q) v += 0.01; const t = (e.ref / v) * 3600; return [v, t]; };
  const mn = (s) => (s >= 3600 ? `${Math.floor(s / 3600)} h ${pad(Math.round((s % 3600) / 60) % 60)}` : d === 'swim' ? `${Math.floor(s / 60)}:${pad(Math.round(s % 60) % 60)}` : `${Math.round(s / 60)} min`);
  const T = { haut: ['Développé couché', 'Rowing barre'], bas: ['Squat', 'Soulevé de terre'], run: ['10 km', 'Allure'], bike: ['40 km', 'Vitesse'], swim: ['1 500 m', 'Aux 100 m'], cali: ['Tractions', 'Pompes'] }[d];
  return { T, L: RANK_MIN.slice(1).map((q) => { if (d === 'haut') return [Math.round(cible('Barbell_Bench_Press_-_Medium_Grip', q)) + ' kg', Math.round(cible('Bent_Over_Barbell_Row', q)) + ' kg']; if (d === 'cali') return [reps('tire', q), reps('pompe', q)]; if (d === 'bas') return [Math.round(cible('Barbell_Squat', q)) + ' kg', Math.round(cible('Barbell_Deadlift', q)) + ' kg']; const [v, t] = tps(q), p = (m) => { const s = Math.round((m / 1000 / v) * 3600); return `${Math.floor(s / 60)}:${pad(s % 60)}`; }; return [mn(t), d === 'bike' ? `${Math.round(v)} km/h` : p({ run: 1000, swim: 100 }[d])]; }) };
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
const REPOS = [['stretch', 'Étire-toi 10 minutes'], ['walk', 'Marche 20 minutes'], ['sleep', 'Couche-toi à temps pour 8 h de sommeil'], ['mobility', 'Fais 5 minutes de mobilité hanches et épaules'], ['water', 'Bois un verre d\'eau à chaque repas'],
  ['stairs', 'Prends les escaliers toute la journée'], ['breath', 'Respire calmement 5 minutes'], ['protein', 'Mets une source de protéines à chaque repas'], ['screen', 'Coupe les écrans 30 minutes avant de dormir'], ['ankle', 'Travaille la souplesse de tes chevilles, 5 minutes'],
  ['back', 'Détends ton dos : 3 minutes de chat-vache'], ['prep', 'Prépare ton sac pour la prochaine séance'], ['fruit', 'Mange 2 fruits et 2 portions de légumes'], ['outside', 'Passe 30 minutes dehors'], ['posture', 'Lève-toi 5 minutes toutes les heures assises'], ['review', 'Regarde tes progrès et choisis un record à battre']];
const milliers = (n) => n.toLocaleString('fr-FR'), PETITS = ['trapezes', 'adducteurs', 'avantbras', 'lombaires'];
/** Trois quêtes par jour. Un jour prévu : la séance du programme, une quête sur son contenu, une surprise. */
export function makeQuests(state, D, exo, t) {
  const r = rng(dayKey(t) + (state.profile.name || '')), hier = new Set((state.quests[dayKey(parseDay(dayKey(t)) - DAY)]?.q || []).map((q) => q.k)), q = [];
  const take = (pool) => { const free = pool.filter((x) => x && !q.some((y) => y.k === x.k)), L = free.filter((x) => !hier.has(x.k)), a = L.length ? L : free; q.push(a[Math.floor(r() * a.length)]); };
  if (isRestDay(state, t)) { const pool = REPOS.map(([k, n]) => ({ k, n, manual: true })); take(pool); take(pool); take(pool); return { rest: true, q }; }
  const plan = state.plan[dow(t)] || [], rout = plan.map((x) => state.routines.find((y) => y.id === x)).filter((x) => x && x.ex.length), sport = plan.find((x) => SPORTS[x]);
  const days = Object.values(D.days), avg = days.length ? days.reduce((a, d) => a + d.dmg, 0) / days.length : 0, goal = Math.round(clamp(avg * (0.95 + r() * 0.2), 2000, 40000) / 500) * 500;
  const dmg = { k: 'dmg', goal, n: `Inflige ${milliers(goal)} dégâts` }, manual = (k) => { const x = [...REPOS, ['cool', 'Étire-toi 5 minutes après l\'effort'], ['heat', 'Échauffe-toi 5 minutes avant de commencer']].find((y) => y[0] === k); return { k, n: x[1], manual: true }; };
  const abdos = { k: 'muscle', m: 'abdos', goal: 3, n: 'Termine par 3 séries d\'abdos' };
  if (rout.length) {
    const R = rout[0], ex = R.ex.map((e) => ({ ...e, x: exo(e.id) })).filter((e) => e.x), n = ex.reduce((a, e) => a + e.sets, 0) + (R.cardio?.length || 0), e = ex[Math.floor(r() * ex.length)], ms = [...new Set(ex.flatMap((y) => y.x.m))].filter((m) => !PETITS.includes(m)), m = ms[Math.floor(r() * ms.length)];
    q.push({ k: 'plan', id: R.id, goal: Math.max(1, Math.ceil(n * 0.8)), n: `Termine ta séance prévue : ${R.n}`.slice(0, 90) });
    const reps = Math.round((ex.filter((y) => !y.x.t).reduce((a, y) => a + y.sets * (y.lo + y.hi) / 2, 0) * 0.9) / 10) * 10, nm = m && ex.filter((y) => y.x.m.includes(m)).reduce((a, y) => a + y.sets, 0);
    take([e && { k: 'ex', id: e.id, goal: e.sets, n: `Fais tes ${e.sets} séries : ${e.x.n}`.slice(0, 90) }, m && { k: 'muscle', m, goal: nm, n: `${nm} séries pour ${MUSCLES[m].toLowerCase()}` }, reps >= 40 && { k: 'reps', goal: reps, n: `Cumule ${reps} répétitions` }, { k: 'hard', goal: 2, n: 'Note 2 séries à effort 8 ou plus' }, { k: 'sets', goal: Math.max(8, n), n: `Valide ${Math.max(8, n)} séries` }]);
    take([dmg, !(R.cardio?.length) && { k: 'cardio', goal: 8, n: 'Ajoute 8 minutes d\'endurance à ta séance' }, !ms.includes('abdos') && abdos, D.prs.length && { k: 'pr', goal: 1, n: 'Bats un record' }, { k: 'dur', goal: 40, n: 'Entraîne-toi 40 minutes' }, { k: 'nex', goal: ex.length + 1, n: `Fais ${ex.length + 1} exercices différents` }, manual('cool'), manual('heat')]);
  } else if (sport) {
    const S = SPORTS[sport].n.toLowerCase(), L = state.cardio.filter((c) => c.sport === sport).slice(-5), km = L.length ? L.reduce((a, c) => a + c.km, 0) / L.length : 0, dist = Math.round(km * 1.05 * 10) / 10;
    q.push({ k: 'sport', sp: sport, goal: 15, n: `Fais ta sortie prévue : ${S}, 15 minutes ou plus` });
    take([{ k: 'cardio', goal: 30, n: 'Tiens 30 minutes d\'endurance' }, dist >= 0.5 && { k: 'km', sp: sport, goal: dist, n: `Parcours ${dist.toLocaleString('fr-FR')} km (${S})` }, { k: 'cardio', goal: 25, n: 'Tiens 25 minutes d\'endurance' }]);
    take([dmg, abdos, D.prs.length && { k: 'pr', goal: 1, n: 'Bats un record' }, manual('cool'), manual('mobility'), manual('water')]);
  } else {
    const rec = recovery(state, exo, t), weak = Object.keys(MUSCLES).filter((m) => !PETITS.includes(m) && rec[m] > 70).sort((a, b) => D.muscle[a] - D.muscle[b]).slice(0, 4), m = weak.length ? weak[Math.floor(r() * weak.length)] : 'pecs';
    take([{ k: 'sets', goal: 10, n: 'Valide 10 séries' }, { k: 'nex', goal: 4, n: 'Fais 4 exercices différents' }, { k: 'dur', goal: 30, n: 'Entraîne-toi 30 minutes' }]);
    take([{ k: 'muscle', m, goal: 3, n: `3 séries pour ${MUSCLES[m].toLowerCase()}` }, { k: 'muscles', goal: 4, n: 'Travaille 4 groupes musculaires' }, { k: 'reps', goal: 100, n: 'Cumule 100 répétitions' }, { k: 'cardio', goal: 15, n: 'Fais 15 minutes d\'endurance' }]);
    take([dmg, abdos, D.prs.length && { k: 'pr', goal: 1, n: 'Bats un record' }, { k: 'hard', goal: 2, n: 'Note 2 séries à effort 8 ou plus' }, manual('cool'), manual('heat')]);
  }
  return { q };
}
/** Mesure de chaque type de quête sur une journée. */
const MESURE = {
  sets: (d) => d.sets, dmg: (d) => d.dmg, cardio: (d) => d.cardio || 0, dur: (d) => d.min, pr: (d, q, x) => x.prs, reps: (d, q, x) => x.reps, hard: (d, q, x) => x.hard, nex: (d, q, x) => Object.keys(x.ex).length, muscles: (d, q, x) => Object.keys(x.mus).length,
  muscle: (d, q, x) => x.mus[q.m] || 0, ex: (d, q, x) => x.ex[q.id] || 0, sport: (d, q, x) => x.min[q.sp] || 0, km: (d, q, x) => x.km[q.sp] || 0,
  plan: (d, q, x, s) => { const R = s.routines.find((y) => y.id === q.id); return R ? R.ex.reduce((a, e) => a + Math.min(e.sets, x.ex[e.id] || 0), 0) + (R.cardio || []).filter((c) => x.min[c.sport]).length : 0; },
};
export function questProgress(state, D, exo, key, q) {
  const d = D.days[key]; if (q.done) return 1; if (q.manual || !d || !MESURE[q.k]) return 0;
  const x = { ex: {}, mus: {}, reps: 0, hard: 0, km: {}, min: {}, prs: D.prs.filter((p) => dayKey(p.t) === key).length };
  for (const s of state.sessions) if (dayKey(s.start) === key) for (const e of s.ex) { const L = doneSets(e), y = exo(e.id); if (!L.length) continue; x.ex[e.id] = (x.ex[e.id] || 0) + L.length; for (const m of y?.m || []) x.mus[m] = (x.mus[m] || 0) + L.length; for (const u of L) { if (!y?.t) x.reps += u.r; if (u.w >= 8) x.hard++; } }
  for (const c of state.cardio) if (dayKey(c.date) === key) { x.km[c.sport] = (x.km[c.sport] || 0) + (c.km || 0); x.min[c.sport] = (x.min[c.sport] || 0) + (c.min || 0); }
  return clamp(MESURE[q.k](d, q, x, state) / q.goal, 0, 1);
}

// ---------- Succès (chacun débloque un titre) ----------
const BENCH = 'Barbell_Bench_Press_-_Medium_Grip';
export const FEAT_CATS = { debut: 'Assiduité', serie: 'Régularité', force: 'Force', corps: 'Poids du corps', volume: 'Volume', course: 'Course', sports: 'Vélo, natation et rameur', combat: 'Combats', jeu: 'Quêtes et niveaux', rare: 'Moments rares' };
/** [id, titre, à faire, valeur(X), but, unité]. X : voir featStats. */
const F = {
  debut: [['first', 'Premier pas', 'Termine une séance', (X) => X.n, 1], ['s10', 'Lancé', 'Termine 10 séances', (X) => X.n, 10], ['s25', 'Habitué', 'Termine 25 séances', (X) => X.n, 25], ['s50', 'Acharné', 'Termine 50 séances', (X) => X.n, 50], ['s100', 'Centurion', 'Termine 100 séances', (X) => X.n, 100], ['s250', 'Pilier de salle', 'Termine 250 séances', (X) => X.n, 250], ['s500', 'Monument', 'Termine 500 séances', (X) => X.n, 500],
    ['h10', 'Dix heures', 'Cumule 10 heures d\'entraînement', (X) => X.h, 10, 'h'], ['h100', 'Cent heures', 'Cumule 100 heures d\'entraînement', (X) => X.h, 100, 'h'], ['mix1', 'Touche-à-tout', 'Mets de l\'endurance dans une séance de muscu', (X) => X.mix, 1], ['mix20', 'Double moteur', 'Fais 20 séances avec muscu et endurance', (X) => X.mix, 20]],
  serie: [['w2', 'Régulier', 'Tiens ton objectif 2 semaines de suite', (X) => X.w, 2], ['w4', 'Un mois sans faute', 'Tiens ton objectif 4 semaines de suite', (X) => X.w, 4], ['w8', 'Inarrêtable', 'Tiens ton objectif 8 semaines de suite', (X) => X.w, 8], ['w16', 'Métronome', 'Tiens ton objectif 16 semaines de suite', (X) => X.w, 16], ['w26', 'Volonté de fer', 'Tiens ton objectif 26 semaines de suite', (X) => X.w, 26], ['w52', 'Une année entière', 'Tiens ton objectif 52 semaines de suite', (X) => X.w, 52],
    ['m12', 'Mois solide', 'Entraîne-toi 12 jours dans le même mois', (X) => X.mois, 12], ['m20', 'Mois infernal', 'Entraîne-toi 20 jours dans le même mois', (X) => X.mois, 20], ['back', 'Le retour', 'Reprends après 14 jours de pause', (X) => X.pause, 1]],
  force: [['pr1', 'Briseur de limites', 'Bats un record', (X) => X.pr, 1], ['pr10', 'Sans plafond', 'Bats 10 records', (X) => X.pr, 10], ['pr25', 'Hors norme', 'Bats 25 records', (X) => X.pr, 25], ['pr100', 'Collectionneur de records', 'Bats 100 records', (X) => X.pr, 100], ['pr5s', 'Jour de grâce', 'Bats 5 records dans la même séance', (X) => X.prSess, 5],
    ['bench75', 'Première plaque', 'Développé couché à 0,75 fois ton poids', (X) => X.bench, 0.75, '×'], ['bench', 'Corps et barre', 'Développé couché à ton poids de corps', (X) => X.bench, 1, '×'], ['bench15', 'Poitrine d\'acier', 'Développé couché à 1,5 fois ton poids', (X) => X.bench, 1.5, '×'],
    ['squat1', 'Bien ancré', 'Squat à ton poids de corps', (X) => X.squat, 1, '×'], ['squat', 'Jambes de titan', 'Squat à 1,5 fois ton poids', (X) => X.squat, 1.5, '×'], ['squat2', 'Colonnes de pierre', 'Squat à 2 fois ton poids', (X) => X.squat, 2, '×'],
    ['dead15', 'Déracineur', 'Soulevé de terre à 1,5 fois ton poids', (X) => X.dead, 1.5, '×'], ['dead', 'Arracheur de terre', 'Soulevé de terre à 2 fois ton poids', (X) => X.dead, 2, '×'], ['dead25', 'Porteur de montagnes', 'Soulevé de terre à 2,5 fois ton poids', (X) => X.dead, 2.5, '×'],
    ['mil', 'Bras au ciel', 'Développé militaire à 0,75 fois ton poids', (X) => X.mil, 0.75, '×'], ['tot3', 'Trio de fer', 'Couché + squat + terre : 3 fois ton poids', (X) => X.tot, 3, '×'], ['tot5', 'Trio de légende', 'Couché + squat + terre : 5 fois ton poids', (X) => X.tot, 5, '×'], ['k100', 'Club des 100', 'Soulève 100 kg sur une série', (X) => X.kmax, 100, 'kg'], ['k200', 'Club des 200', 'Soulève 200 kg sur une série', (X) => X.kmax, 200, 'kg'],
    ['equi', 'Corps complet', 'Atteins un score de 35 sur 8 groupes musculaires', (X) => X.m35, 8]],
  corps: [['pull1', 'Première traction', 'Fais une traction', (X) => X.pull, 1], ['pull', 'Au-dessus de la barre', 'Fais 10 tractions d\'affilée', (X) => X.pull, 10], ['pull20', 'Seigneur des cimes', 'Fais 20 tractions d\'affilée', (X) => X.pull, 20], ['push20', 'Pompe à idées', 'Fais 20 pompes d\'affilée', (X) => X.push, 20], ['push50', 'Machine à pompes', 'Fais 50 pompes d\'affilée', (X) => X.push, 50], ['dip15', 'Roi des barres', 'Fais 15 dips d\'affilée', (X) => X.dip, 15],
    ['pl60', 'Planche solide', 'Tiens la planche 1 minute', (X) => X.plank, 60, 's'], ['pl120', 'Statue', 'Tiens la planche 2 minutes', (X) => X.plank, 120, 's'], ['pl240', 'Marbre', 'Tiens la planche 4 minutes', (X) => X.plank, 240, 's']],
  volume: [['t100', 'Porteur de monde', 'Cumule 100 000 dégâts', (X) => X.dmg, 1e5], ['t500', 'Broyeur', 'Cumule 500 000 dégâts', (X) => X.dmg, 5e5], ['t1000', 'Force de la nature', 'Cumule 1 000 000 de dégâts', (X) => X.dmg, 1e6], ['t5000', 'Cataclysme', 'Cumule 5 000 000 de dégâts', (X) => X.dmg, 5e6], ['d15', 'Grosse journée', 'Inflige 15 000 dégâts en un jour', (X) => X.dmax, 15e3], ['d30', 'Journée de colosse', 'Inflige 30 000 dégâts en un jour', (X) => X.dmax, 3e4],
    ['se500', 'Cinq cents séries', 'Valide 500 séries', (X) => X.sets, 500], ['se2500', 'Forgé en séries', 'Valide 2 500 séries', (X) => X.sets, 2500], ['r10k', 'Dix mille reps', 'Cumule 10 000 répétitions', (X) => X.reps, 1e4], ['se25', 'Séance marathon', 'Valide 25 séries dans une séance', (X) => X.setMax, 25], ['ex15', 'Curieux', 'Essaie 15 exercices différents', (X) => X.nex, 15], ['ex40', 'Encyclopédie', 'Essaie 40 exercices différents', (X) => X.nex, 40]],
  course: [['r5', 'Premier 5 km', 'Cours 5 km d\'une traite', (X) => X.max.run, 5, 'km'], ['r10', 'Coureur', 'Cours 10 km d\'une traite', (X) => X.max.run, 10, 'km'], ['r21', 'Semi-marathonien', 'Cours 21,1 km d\'une traite', (X) => X.max.run, 21.09, 'km'], ['r42', 'Marathonien', 'Cours 42,2 km d\'une traite', (X) => X.max.run, 42.19, 'km'], ['r100', 'Avaleur de bitume', 'Cumule 100 km de course', (X) => X.km.run, 100, 'km'], ['r500', 'Semelles usées', 'Cumule 500 km de course', (X) => X.km.run, 500, 'km'], ['r1000', 'Mille bornes', 'Cumule 1 000 km de course', (X) => X.km.run, 1000, 'km'],
    ['v530', 'Bon rythme', 'Cours 5 km en moins de 30 minutes', (X) => X.v5 <= 30, 1], ['v525', 'Foulée rapide', 'Cours 5 km en moins de 25 minutes', (X) => X.v5 <= 25, 1], ['v520', 'Flèche', 'Cours 5 km en moins de 20 minutes', (X) => X.v5 <= 20, 1], ['v1050', 'Dix en cinquante', 'Cours 10 km en moins de 50 minutes', (X) => X.v10 <= 50, 1], ['v1040', 'Supersonique', 'Cours 10 km en moins de 40 minutes', (X) => X.v10 <= 40, 1], ['w100', 'Grand marcheur', 'Cumule 100 km de marche', (X) => X.km.walk, 100, 'km']],
  sports: [['b50', 'Sortie longue', 'Roule 50 km d\'une traite', (X) => X.max.bike, 50, 'km'], ['b101', 'Cent d\'un coup', 'Roule 100 km d\'une traite', (X) => X.max.bike, 100, 'km'], ['b100', 'Rouleur', 'Cumule 100 km de vélo', (X) => X.km.bike, 100, 'km'], ['b1000', 'Grand tour', 'Cumule 1 000 km de vélo', (X) => X.km.bike, 1000, 'km'], ['sw1', 'Nageur', 'Nage 1 km d\'une traite', (X) => X.max.swim, 1, 'km'], ['sw3', 'Grand bain', 'Nage 3 km d\'une traite', (X) => X.max.swim, 3, 'km'], ['sw20', 'Dauphin', 'Cumule 20 km de natation', (X) => X.km.swim, 20, 'km'], ['row5', 'Galérien', 'Rame 5 km d\'une traite', (X) => X.max.row, 5, 'km'], ['tri', 'Triathlète', 'Cours, roule et nage dans la même semaine', (X) => X.tri, 1], ['hyb', 'Hybride', '50 de force et 50 d\'endurance', (X) => Math.min(X.str, X.end), 50]],
  combat: [['boss1', 'Tueur de boss', 'Vaincs un boss', (X) => X.boss, 1], ['boss3', 'Chasseur', 'Vaincs 5 boss', (X) => X.boss, 5], ['boss6', 'Fléau des colosses', 'Vaincs 15 boss', (X) => X.boss, 15], ['boss12', 'Exterminateur', 'Vaincs 40 boss', (X) => X.boss, 40], ['boss4', 'Tableau complet', 'Vaincs les 4 boss différents', (X) => X.boss4, 4], ['raid1', 'Frères d\'armes', 'Gagne un raid', (X) => X.raid, 1], ['raid5', 'Chef de meute', 'Gagne 5 raids', (X) => X.raid, 5], ['ami1', 'Rival', 'Ajoute un ami', (X) => X.amis, 1], ['ami5', 'Bande organisée', 'Ajoute 5 amis', (X) => X.amis, 5]],
  jeu: [['q10', 'Serviable', 'Accomplis 10 quêtes', (X) => X.q, 10], ['q100', 'Aventurier', 'Accomplis 100 quêtes', (X) => X.q, 100], ['q500', 'Héros du quotidien', 'Accomplis 500 quêtes', (X) => X.q, 500], ['qp7', 'Sans une miette', 'Accomplis les 3 quêtes du jour, 7 fois', (X) => X.qp, 7], ['qp50', 'Perfectionniste', 'Accomplis les 3 quêtes du jour, 50 fois', (X) => X.qp, 50], ['pl10', 'Parole tenue', 'Termine 10 séances prévues', (X) => X.plan, 10], ['pl50', 'Discipline absolue', 'Termine 50 séances prévues', (X) => X.plan, 50],
    ['l10', 'Niveau 10', 'Atteins le niveau 10', (X) => X.lvl, 10], ['l25', 'Niveau 25', 'Atteins le niveau 25', (X) => X.lvl, 25], ['l50', 'Niveau 50', 'Atteins le niveau 50', (X) => X.lvl, 50], ['rD', 'Rang D', 'Atteins le rang D', (X) => X.rank, 1], ['rC', 'Rang C', 'Atteins le rang C', (X) => X.rank, 2], ['rB', 'Rang B', 'Atteins le rang B', (X) => X.rank, 3], ['rA', 'Rang A', 'Atteins le rang A', (X) => X.rank, 4], ['rS', 'Rang S', 'Atteins le rang S', (X) => X.rank, 5], ['rSS', 'Rang SS', 'Atteins le rang SS', (X) => X.rank, 6], ['rSSS', 'Rang SSS', 'Atteins le rang SSS', (X) => X.rank, 7]],
  rare: [['tot', 'Avant le soleil', 'Commence une séance avant 7 h', (X) => X.matin, 1], ['tot10', 'Lève-tôt', 'Commence 10 séances avant 7 h', (X) => X.matin, 10], ['nuit', 'Oiseau de nuit', 'Commence une séance après 22 h', (X) => X.soir, 1], ['we', 'Pas de week-end', 'Entraîne-toi un samedi et le dimanche qui suit', (X) => X.we, 1], ['jan', 'Bonne résolution', 'Entraîne-toi un 1er janvier', (X) => X.jan, 1], ['noel', 'Même à Noël', 'Entraîne-toi un 25 décembre', (X) => X.noel, 1], ['all', 'De la tête aux pieds', 'Travaille 10 groupes musculaires dans la même semaine', (X) => X.mSem, 10], ['long', 'Endurance de fer', 'Tiens 2 heures d\'endurance d\'une traite', (X) => X.cmax, 120, 'min']],
};
export const FEATS = Object.entries(F).flatMap(([c, L]) => L.map(([id, n, d, v, goal, u]) => ({ id, c, n, d, v, goal, u })));
/** Toutes les mesures dont les succès ont besoin, calculées en une fois. */
export function featStats(D, state, exo = () => null) {
  const best = (id) => (D.best[id]?.v || 0) / D.bwNow, reps = (...ids) => Math.max(0, ...ids.flatMap((i) => (D.hist[i] || []).map((h) => h.r))), days = Object.keys(D.days).sort(), max = { run: 0, bike: 0, swim: 0, walk: 0, row: 0 };
  let v5 = 1e9, v10 = 1e9, cmax = 0; const mixS = new Set();
  for (const c of state.cardio) { if (c.sport in max) max[c.sport] = Math.max(max[c.sport], c.km || 0); if (c.sport === 'run' && c.km >= 5) v5 = Math.min(v5, (c.min / c.km) * 5); if (c.sport === 'run' && c.km >= 10) v10 = Math.min(v10, (c.min / c.km) * 10); cmax = Math.max(cmax, c.min || 0); if (D.sids.has(c.sid)) mixS.add(c.sid); }
  let nrep = 0, setMax = 0, kmax = 0, matin = 0, soir = 0; const sem = {}, prs = {}, mois = {}, sports = {};
  for (const s of state.sessions) {
    let n = 0; const h = new Date(s.start).getHours(); if (h >= 3 && h < 7) matin++; if (h >= 22) soir++;
    for (const e of s.ex) { const y = exo(e.id), L = doneSets(e); n += L.length; if (y && L.length) for (const m of y.m) (sem[weekKey(s.start)] ||= new Set()).add(m); for (const u of L) { if (!y?.t) nrep += u.r; kmax = Math.max(kmax, u.k || 0); } }
    if (!n) mixS.delete(s.id); setMax = Math.max(setMax, n);
  }
  for (const c of state.cardio) (sports[weekKey(c.date)] ||= new Set()).add(c.sport);
  for (const p of D.prs) if (p.sid) prs[p.sid] = (prs[p.sid] || 0) + 1;
  for (const d of days) mois[d.slice(0, 7)] = (mois[d.slice(0, 7)] || 0) + 1;
  let w = 0, run = 0; const W = Object.keys(D.weeks).sort(); if (W.length) for (let k = W[0], end = weekKey(D.now); k <= end; k = shiftWeek(k, 1)) { run = (D.weeks[k]?.size || 0) >= D.target ? run + 1 : 0; w = Math.max(w, run); }
  const qs = Object.values(state.quests), done = qs.flatMap((q) => q.q.filter((x) => x.done)), has = (re) => +days.some((d) => re.test(d)), [bench, squat, dead] = [BENCH, 'Barbell_Squat', 'Barbell_Deadlift'].map(best);
  return { n: state.sessions.length + state.cardio.filter((c) => !D.sids.has(c.sid)).length, h: Object.values(D.days).reduce((a, d) => a + d.min, 0) / 60, mix: mixS.size, w, mois: Math.max(0, ...Object.values(mois)), pause: +days.some((d, i) => i && parseDay(d) - parseDay(days[i - 1]) >= 14.5 * DAY),
    pr: D.prs.length, prSess: Math.max(0, ...Object.values(prs)), bench, squat, dead, tot: bench && squat && dead ? bench + squat + dead : 0, mil: best('Standing_Military_Press'), kmax, m35: Object.values(D.muscle).filter((x) => x >= 35).length,
    pull: reps('Pullups', 'Chin-Up'), push: reps('Pushups'), dip: reps('Dips_-_Chest_Version', 'Dips_-_Triceps_Version'), plank: reps('Plank'), dmg: D.dmg, dmax: Math.max(0, ...Object.values(D.days).map((d) => d.dmg)), sets: D.sets, reps: nrep, setMax, nex: Object.keys(D.hist).length,
    km: D.km, max, v5, v10, cmax, tri: +Object.values(sports).some((x) => ['run', 'bike', 'swim'].every((y) => x.has(y))), str: D.strength, end: D.endurance, boss: D.bossWins.length, boss4: new Set(D.bossWins.map(bossOf)).size, raid: D.raidWins.length + D.rwins.length, amis: state.friends.length,
    q: done.length, qp: qs.filter((q) => q.q.length && q.q.every((x) => x.done)).length, plan: done.filter((x) => x.k === 'plan' || x.k === 'sport').length, lvl: D.level, rank: state.game.rank, matin, soir, we: +days.some((d) => dow(parseDay(d)) === 5 && D.days[dayKey(parseDay(d) + DAY)]), jan: has(/-01-01$/), noel: has(/-12-25$/), mSem: Math.max(0, ...Object.values(sem).map((x) => x.size)) };
}
/** Avancement de tous les succès : { id: {v, ok} }. */
export const featsAll = (D, state, exo) => { const X = featStats(D, state, exo); return Object.fromEntries(FEATS.map((f) => { const v = +f.v(X) || 0; return [f.id, { v, ok: v >= f.goal * 0.9999 }]; })); };
export const featsOf = (D, state, exo) => Object.entries(featsAll(D, state, exo)).filter(([, x]) => x.ok).map(([id]) => id);

// ---------- Classement entre amis ----------
/** 0-1000 : force ou endurance relative (400), progression (300), régularité (300). */
export function leagueScore(D) {
  let up = 0, n = 0;
  for (const h of Object.values(D.hist)) { const a = h.filter((x) => D.now - x.t < 28 * DAY), b = h.filter((x) => D.now - x.t >= 28 * DAY && D.now - x.t < 120 * DAY); if (a.length && b.length) { up += Math.max(...a.map((x) => x.v)) / Math.max(...b.map((x) => x.v)) - 1; n++; } }
  const prog = clamp((n ? (up / n) * 100 : 0) / 6, 0, 1) * 0.7 + clamp(D.prs.filter((p) => D.now - p.t < 28 * DAY).length / 8, 0, 1) * 0.3;
  const base = Math.max(...Object.values(D.disc));
  return { base: Math.round((base / 120) * 400), prog: Math.round(prog * 300), reg: Math.round(D.regularity * 3), get total() { return this.base + this.prog + this.reg; } };
}
/** Seules ces données sont partagées avec les amis : ni poids, ni séances, ni mensurations. */
export function publicCard(state, D) {
  const l = leagueScore(D), m = monthKey(D.now);
  return { v: 1, i: state.profile.pid, n: (state.profile.name || 'Anonyme').slice(0, 20), k: state.profile.kind, r: state.game.rank, l: D.level, b: state.profile.start === 2 ? 2 : 1, f: D.plus ? 1 : 0, t: state.profile.title || '', s: [l.base, l.prog, l.reg], w: D.streak, m, d: Math.round(D.dmgMonth[m] || 0), q: raidLines(D, state), p: raidPub(D, state), at: D.now };
}
/** Les cartes viennent d'autres personnes : on n'accepte que des types et des bornes connus. */
export function cleanCard(c) {
  if (!c || typeof c !== 'object' || c.v !== 1 || !/^[a-z0-9]{6,24}$/.test(c.i)) return null;
  const num = (x, max) => (Number.isFinite(x) ? clamp(Math.round(x), 0, max) : 0);
  const s = Array.isArray(c.s) ? c.s : [];
  return { v: 1, i: c.i, n: String(c.n || 'Anonyme').slice(0, 20), k: c.k === 'f' ? 'f' : 'm', r: num(c.r, 7), l: num(c.l, 999), b: c.b === 2 ? 2 : 1, f: c.f === 1 ? 1 : 0, t: FEATS.some((f) => f.id === c.t) ? c.t : '', s: [num(s[0], 400), num(s[1], 300), num(s[2], 300)], w: num(c.w, 999), m: /^\d{4}-\d\d$/.test(c.m) ? c.m : '', d: num(c.d, 1e8), q: (Array.isArray(c.q) ? c.q : []).filter((x) => Array.isArray(x) && /^\d{4}-\d\d$/.test(x[0])).slice(0, 2).map((x) => [x[0], Math.max(1e4, num(x[1], 3e6)), num(x[2], 1e8)]), p: (Array.isArray(c.p) ? c.p : []).filter((x) => Array.isArray(x) && /^\d{4}-\d\d$/.test(x[0])).slice(0, 12).map((x) => [x[0], num(x[1], 7), num(x[2], 99), num(x[3], 4e12), Math.max(1e4, num(x[4], 3e6)), num(x[5], 1e8), x[6] ? 1 : 0]), at: num(c.at, 4e12) };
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
export const emptyState = () => ({ v: 1, profile: { name: '', kind: 'm', start: 0, scale: 'm', bw: 75, target: 3, rest: 120, title: '', birth: 0, hrmax: 0, on: false, pid: newPid() }, sessions: [], cardio: [], routines: [], plan: {}, custom: [], measures: [], quests: {}, game: { rank: 0, exams: [], seen: [], trial: null }, friends: [], raid: {}, raids: {}, hp: {}, active: null, del: {}, zero: 0, upd: 0 });
