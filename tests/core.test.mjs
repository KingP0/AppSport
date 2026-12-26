import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs'; import * as C from '../js/core.js';
const db = JSON.parse(readFileSync(new URL('../data/exercises.json', import.meta.url))); const map = Object.fromEntries(db.map((e) => [e.id, e])); const exo = (id) => map[id];
const now = new Date(2026, 11, 24, 20).getTime(); const s = C.emptyState(); s.profile.name = 'Test';
const mk = (d, k, r) => ({ id: 's' + d, start: now - d * C.DAY, end: now - d * C.DAY + 36e5, bw: 75, ex: [{ id: 'Barbell_Bench_Press_-_Medium_Grip', sets: [1, 2, 3].map(() => ({ k, r, done: true })) }, { id: 'Barbell_Squat', sets: [1, 2, 3].map(() => ({ k: k * 1.3, r, done: true })) }] });
let D = C.derive(s, exo, now); assert.equal(D.level, 1); assert.equal(D.eligible, 0); assert.equal(D.streak, 0);
for (let i = 60; i >= 0; i -= 2) s.sessions.push(mk(i, 60 + (60 - i) / 4, 8));
D = C.derive(s, exo, now); assert.ok(D.prs.length > 20); assert.ok(D.streak >= 7, 'série ' + D.streak); assert.equal(Math.round(D.regularity), 100); assert.ok(D.power > 20 && D.power < 90); assert.ok(C.examOpen(s, D));
assert.ok(C.shadow(D, s, exo).w >= 2); const l = C.leagueScore(D); assert.ok(l.total > 300 && l.total <= 1000);
assert.equal(C.e1rm(map.Barbell_Squat, { k: 100, r: 1 }, 75), 100); assert.equal(C.suggest([{ k: 50, r: 12, done: true }], map.Barbell_Squat).k, 55); assert.equal(C.suggest([{ k: 50, r: 9, done: true }], map.Barbell_Squat).r, 10);
for (const p of C.PROGRAMS) { for (const r of Object.values(p.r)) for (const e of r.ex) assert.ok(map[e.id], e.id); for (const a of Object.values(p.plan)) for (const i of a) assert.ok(p.r[i] || C.SPORTS[i]); }
assert.ok(C.enduranceScore({ sport: 'run', km: 10, min: 50 }) > 55); assert.equal(C.paceText({ sport: 'run', km: 10, min: 50 }), '5:00 /km'); assert.equal(C.paceText({ sport: 'swim', km: 1.5, min: 30 }), '2:00 /100 m');
const c = C.cleanCard({ ...C.publicCard(s, D), n: '<img src=x>'.repeat(9), r: 99, evil: 1 }); assert.equal(c.r, 7); assert.ok(c.n.length <= 20); assert.ok(!('evil' in c)); assert.equal(C.cleanCard('x'), null);
// La carte publique ne contient que ces champs : ni poids, ni séances (l'identifiant est tiré au hasard, on compare donc les noms des champs)
assert.deepEqual(Object.keys(C.publicCard(s, D)).sort(), ['at', 'b', 'd', 'f', 'i', 'k', 'l', 'm', 'n', 'r', 's', 't', 'v', 'w']);
assert.equal(C.weekKey(new Date(2026, 11, 27, 23, 59)), '2026-12-21'); assert.equal(C.prevMonth('2026-01'), '2025-12');
const q = C.makeQuests(s, D, exo, now); assert.equal(q.q.length, 3); s.plan = { 0: ['x'] }; assert.ok(C.makeQuests(s, D, exo, now).rest);
const D0 = C.derive({ ...s, sessions: s.sessions.slice(0, -1) }, exo, now); assert.ok(!C.examCheck(D0, s.sessions.at(-1), exo, s.profile).ok);
s.sessions.at(-1).ex[0].sets.push(...Array(4).fill({ k: 75, r: 8, done: true })); assert.ok(C.examCheck(D0, s.sessions.at(-1), exo, s.profile).ok);
// Forme du personnage : rang, départ, puis évolution par les niveaux gagnés dans le rang
assert.deepEqual([C.formOf(0, 0, 0), C.formOf(0, 1, 2), C.formOf(1, 0, 2), C.formOf(2, 1, 2), C.formOf(7, 1, 1)], ['e1', 'e2p', 'd2', 'cp', 'sss']);
{ const e = C.emptyState(), n = C.derive(e, exo, now); assert.equal(n.nextForm, 3); assert.ok(!n.plus);
  const f = C.derive(s, exo, now); assert.ok(f.plus, 'rang E, niveau ' + f.level); assert.equal(C.publicCard(s, f).f, 1);
  const t = structuredClone(s); t.game = { ...t.game, rank: 1, exams: [{ r: 1, t: now - 2 * C.DAY }] }; const g = C.derive(t, exo, now); assert.ok(g.nextForm > g.level && !g.plus, 'nouveau rang : à gagner de nouveau'); t.game.exams[0].t = now - 58 * C.DAY; assert.ok(C.derive(t, exo, now).plus);
  const k = C.cleanCard({ ...C.publicCard(s, f), b: 9, f: 'x' }); assert.equal(k.b, 1); assert.equal(k.f, 0); }
assert.equal(C.recovery(s, exo, now).pecs < 60, true); console.log('OK', { power: D.power, level: D.level, streak: D.streak, prs: D.prs.length, ligue: l.total });
