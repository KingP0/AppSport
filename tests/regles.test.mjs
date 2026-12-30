// Règles 1.6 : difficulté des boss, endurance dans une séance, quêtes liées au planning, succès, guide des rangs.
import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs'; import * as C from '../js/core.js'; import { normalize, merge } from '../js/store.js';
const db = Object.fromEntries(JSON.parse(readFileSync(new URL('../data/exercises.json', import.meta.url))).map((e) => [e.id, e])), exo = (i) => db[i], at = (y, m, d, h = 18) => new Date(y, m - 1, d, h).getTime();
const SQ = 'Barbell_Squat', sess = (t, k = 60, id = 's' + t) => ({ id, start: t, end: t + 36e5, bw: 75, ex: [{ id: SQ, sets: [1, 2, 3, 4].map(() => ({ k, r: 10, done: true })) }] });
const jours = (s, L, k) => { for (const t of L) s.sessions.push(sess(t, k)); };

// Décembre 2026 garde son boss du mois ; ensuite un boss par semaine, à partir du lundi 28 décembre
{ const s = C.emptyState(); jours(s, [at(2026, 12, 26), at(2026, 12, 28)], 150); let D = C.derive(s, exo, at(2026, 12, 30)), w = '2026-12-28'; const dec = C.bossHp(D, '2026-12'); assert.ok(dec < 15e3, 'décembre inchangé : ' + dec); assert.ok(D.bossWins.includes('2026-12')); const xp = C.bossXp(D, '2026-12'); assert.ok(xp >= 300);
  const F = C.freezeHp(D); assert.deepEqual(Object.keys(F), [w]); assert.ok(F[w] / (D.dmg / 2) > 3, 'plus de 3 séances : ' + F[w]); assert.ok(!D.bossWins.includes(w)); s.hp = F;
  // Une fois fixée, la vie ne bouge plus, même si on change d'objectif, de rang ou qu'on s'entraîne plus
  s.profile.target = 1; s.game.rank = 4; s.game.exams = [{ r: 4, t: at(2026, 12, 29) }]; jours(s, [at(2026, 12, 30), at(2027, 1, 1), at(2027, 1, 2)], 150); D = C.derive(s, exo, at(2027, 1, 3)); assert.equal(C.bossHp(D, w), F[w]); assert.ok(D.bossWins.includes(w)); assert.ok(C.rankAt(D, w) === 3 && C.bossXp(D, w) >= 120 && C.bossXp(D, w) <= 180);
  D = C.derive(s, exo, at(2027, 1, 4, 8)); assert.ok(C.freezeHp(D)['2027-01-04'] > 0, 'nouveau boss le lundi'); assert.notEqual(C.bossOf(w), C.bossOf('2027-01-04')); assert.equal(D.bossWins.filter((k) => k.startsWith('2027-01')).length, 0);
  const n = normalize(structuredClone({ ...s, hp: { ...F, 'x': 1 } })); assert.deepEqual(n.hp, F); const z = { ...structuredClone(n), zero: at(2026, 12, 30), upd: at(2026, 12, 30) + 1, hp: {} }; assert.deepEqual(merge(n, z).hp, {}); }
// Nouveau joueur en fin de semaine : fixée après sa première séance, jamais moins de 2 séances
{ const s = C.emptyState(); let D = C.derive(s, exo, at(2027, 1, 9)); assert.deepEqual(C.freezeHp(D), {}); assert.ok(C.bossHp(D, '2027-01-04') >= C.REG.seance[0] * 2); jours(s, [at(2027, 1, 9)], 150); D = C.derive(s, exo, at(2027, 1, 9, 20)); const h = C.freezeHp(D)['2027-01-04']; assert.ok(h > D.dmg * 1.9); }
// Semaine sans ouvrir l'app : sa vie est fixée ensuite, avec les habitudes d'avant
{ const s = C.emptyState(); jours(s, [2, 4, 6, 9, 11, 13, 16, 18, 20].map((d) => at(2027, 1, d + 2)), 100); const F = C.freezeHp(C.derive(s, exo, at(2027, 1, 27))); assert.deepEqual(Object.keys(F).sort(), ['2027-01-04', '2027-01-11', '2027-01-18', '2027-01-25']); }
// Endurance dans une séance : une seule séance, mais les km, l'XP et les dégâts comptent
{ const s = C.emptyState(), t = at(2027, 1, 5), S = sess(t, 60, 'mix'); s.sessions.push(S); s.cardio.push({ id: 'run', sid: 'mix', p: 0, date: t + 1, sport: 'run', km: 2, min: 12, hr: 0 }); const D = C.derive(s, exo, t + C.DAY), X = C.featStats(D, s, exo), seul = C.derive({ ...s, cardio: [] }, exo, t + C.DAY);
  assert.equal(D.km.run, 2); assert.equal(D.days['2027-01-05'].n, 1); assert.equal(X.n, 1); assert.equal(X.mix, 1); assert.ok(D.sess.mix.dmg > seul.sess.mix.dmg + 1000); assert.ok(D.endurance > 0); assert.equal(D.sess.mix.xp - seul.sess.mix.xp, D.card.run.xp);
  // Enregistrement : rien n'est perdu au passage par le stockage ni par une fusion
  s.hp = { '2027-01': 9e4 }; s.routines = [{ id: 'r1', n: 'Jambes', ex: [{ id: SQ, sets: 4, lo: 8, hi: 12 }], cardio: [{ sport: 'run', km: 2, min: 12, p: 0 }] }]; s.active = { ...S, id: 'enc', cardio: [{ id: 'q1', sport: 'bike', km: 5, min: 14.5, p: 1, done: true, at: t }] };
  const n = normalize(structuredClone(s)); assert.equal(n.cardio[0].sid, 'mix'); assert.equal(n.hp['2027-01'], 9e4); assert.equal(n.routines[0].cardio[0].km, 2); assert.deepEqual([n.active.cardio[0].min, n.active.cardio[0].done], [14.5, true]);
  const m = merge(n, normalize({ ...structuredClone(s), hp: { '2027-01': 1e5 } })); assert.equal(m.hp['2027-01'], 1e5); assert.equal(m.cardio.length, 1);
  assert.ok(!normalize({ ...structuredClone(s), cardio: [{ ...s.cardio[0], sid: '<img>' }] }).cardio[0].sid);
  // Quêtes : la première est la séance prévue, et elle se valide en la faisant
  s.plan = { [C.dow(t)]: ['r1'] }; s.sessions = []; s.cardio = []; let q = C.makeQuests(s, C.derive(s, exo, t), exo, t).q; assert.equal(q.length, 3); assert.equal(q[0].k, 'plan'); assert.equal(q[0].goal, 4); assert.equal(normalize({ ...s, quests: { '2027-01-05': { q } } }).quests['2027-01-05'].q[0].id, 'r1');
  s.sessions = [S]; s.cardio = [{ id: 'run', sid: 'mix', p: 0, date: t + 1, sport: 'run', km: 2, min: 12, hr: 0 }]; assert.equal(C.questProgress(s, C.derive(s, exo, t + 1e6), exo, '2027-01-05', q[0]), 1); assert.equal(C.questXp(q[0]), C.REG.quetePlan);
  s.plan = { [C.dow(t)]: ['bike'] }; q = C.makeQuests(s, C.derive(s, exo, t), exo, t).q; assert.equal(q[0].k, 'sport'); assert.equal(q[0].sp, 'bike'); }
// Variété : sur 60 jours, toutes les quêtes sont valides, mesurables et différentes dans la journée
{ const s = C.emptyState(), P = C.PROGRAMS[1]; for (const [k, r] of Object.entries(P.r)) s.routines.push({ id: k, n: r.n, ex: r.ex }); s.plan = { ...P.plan, 5: ['run'] }; const vu = new Set(); let t = at(2027, 1, 1, 12);
  for (let i = 0; i < 60; i++, t += C.DAY) { const D = C.derive(s, exo, t), Q = C.makeQuests(s, D, exo, t); s.quests[C.dayKey(t)] = Q; assert.equal(new Set(Q.q.map((x) => x.k)).size, 3); for (const x of Q.q) { vu.add(x.n); assert.ok(x.n.length <= 90 && !/undefined|NaN/.test(x.n), x.n); if (!x.manual) assert.ok(x.goal > 0, x.n); }
    s.sessions.push(sess(t)); const E = C.derive(s, exo, t + 1); for (const x of Q.q) { const v = C.questProgress(s, E, exo, C.dayKey(t), x); assert.ok(v >= 0 && v <= 1, x.k); } s.sessions.pop(); assert.deepEqual(normalize(structuredClone(s)).quests[C.dayKey(t)].q.map((x) => x.k), Q.q.map((x) => x.k)); }
  assert.ok(vu.size > 30, vu.size + ' quêtes différentes en 60 jours'); console.log(vu.size, 'quêtes différentes en 60 jours'); }
// Succès : aucun au départ, tous mesurables, textes uniques
{ const s = C.emptyState(), D = C.derive(s, exo, at(2027, 1, 5)); assert.deepEqual(C.featsOf(D, s, exo), []); assert.equal(new Set(C.FEATS.map((f) => f.id)).size, C.FEATS.length); assert.equal(new Set(C.FEATS.map((f) => f.n)).size, C.FEATS.length); for (const f of C.FEATS) assert.ok(C.FEAT_CATS[f.c] && f.goal > 0 && f.id.length <= 12, f.id);
  s.sessions.push(sess(at(2027, 1, 1, 6))); const g = C.featsOf(C.derive(s, exo, at(2027, 1, 5)), s, exo); for (const x of ['first', 'jan', 'tot']) assert.ok(g.includes(x), x); console.log(C.FEATS.length, 'succès'); }
// Puissance : spécialiste ou complet, la régularité pèse un peu, chaque exercice compte dans une seule discipline
{ const z = (o) => ({ haut: 0, bas: 0, run: 0, bike: 0, swim: 0, cali: 0, ...o }), rg = (o, r = 100) => C.RANKS[C.rankOf(C.powerOf(z(o), r))];
  for (const o of [{ run: 100 }, { cali: 100 }, { haut: 70, bas: 70, run: 70, cali: 70 }, { run: 80, bike: 80, swim: 80 }]) assert.equal(rg(o), 'SSS'); assert.equal(rg({ haut: 50, bas: 50, run: 50, cali: 50 }), 'B'); assert.equal(rg({ run: 100 }, 0), 'SS');
  for (const id of Object.keys(C.CALI)) assert.ok(db[id], id); const un = (id, k, r) => { const s = C.emptyState(); s.sessions.push({ id: 'x', start: at(2027, 1, 2), end: at(2027, 1, 2, 19), bw: 76, ex: [{ id, sets: [{ k, r, done: true }] }] }); return C.derive(s, exo, at(2027, 1, 3)).disc; };
  let d = un('Pullups', 0, 24); assert.ok(d.cali > 33 && !d.haut); d = un('Barbell_Bench_Press_-_Medium_Grip', 80, 8); assert.ok(d.haut > 0 && !d.cali); d = un('Bodyweight_Squat', 0, 40); assert.ok(d.cali < 20 && !d.bas, 'squats sans charge'); assert.ok(un('Plank', 0, 120).cali > 0);
  const pts = (id, k, r, s = 'm') => C.caliScore(db[id], { k, r }, 76, s); assert.ok(Math.abs(pts('Pullups', 0, 24) - 100) < 0.01); assert.ok(pts('Pullups', 20, 8) > pts('Pullups', 0, 8)); assert.ok(pts('Pushups', 0, 20, 'f') > pts('Pushups', 0, 20)); assert.ok(pts('Bodyweight_Squat', 0, 9999) <= 100);
  for (const k of Object.keys(C.DISC)) for (const s of ['m', 'f']) { const g = C.reperes(exo, 76, s, k); assert.equal(g.L.length, 7); assert.ok(!/NaN|undefined/.test(JSON.stringify(g)), k); }
  const e = C.derive(C.emptyState(), exo, at(2027, 1, 3)); assert.equal(e.power, 0); assert.equal(e.eligible, 0); }
console.log('OK règles 1.6');
