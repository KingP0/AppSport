// Stockage sur le téléphone (IndexedDB). Le nom de la base est propre à AppSport :
// toutes les pages de kingp0.github.io partagent la même origine (GestionBudget aussi).
import { emptyState, dayKey, cleanCard, SPORTS, MUSCLES, FEATS } from './core.js';
let dbp;
const open = () => (dbp ||= new Promise((ok, ko) => { const r = indexedDB.open('appsport', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => ok(r.result); r.onerror = () => ko(r.error); }));
const tx = async (mode, f) => { const db = await open(); return new Promise((ok, ko) => { const t = db.transaction('kv', mode), q = f(t.objectStore('kv')); t.oncomplete = () => ok(q?.result); t.onerror = t.onabort = () => ko(t.error); }); };
export const get = (k) => tx('readonly', (s) => s.get(k));
export const set = (k, v) => tx('readwrite', (s) => s.put(v, k));
export const del = (k) => tx('readwrite', (s) => s.delete(k));
export const keys = () => tx('readonly', (s) => s.getAllKeys());

const ID = /^[\w.-]{1,80}$/, SP = Object.keys(SPORTS);
const num = (x, max = 1e6) => (Number.isFinite(+x) ? Math.min(max, Math.max(0, +x)) : 0);
const str = (x, n) => (typeof x === 'string' ? x.slice(0, n) : '');
const arr = (x) => (Array.isArray(x) ? x : []).filter((o) => o && typeof o === 'object');
const obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {});
const T = 4e12, okId = (x) => typeof x.id === 'string' && ID.test(x.id);
const DAYK = /^\d{4}-\d\d-\d\d$/;
/** Reconstruit un état champ par champ. Un fichier importé peut contenir n'importe quoi : seuls les champs connus, au bon type, passent. */
export function normalize(raw) {
  if (!raw || typeof raw !== 'object' || raw.v !== 1) return null;
  const e = emptyState(), p = obj(raw.profile), g = obj(raw.game), feat = (x) => FEATS.some((f) => f.id === x);
  const sets = (a) => arr(a).map((x) => ({ k: num(x.k, 2000), r: Math.round(num(x.r, 1e5)), w: num(x.w, 10), done: !!x.done, ...(x.at ? { at: num(x.at, T) } : {}), ...(x.zero ? { zero: true } : {}) }));
  const range = (y) => (num(y.lo) && num(y.hi) ? { lo: Math.round(num(y.lo, 999)), hi: Math.round(num(y.hi, 999)) } : {});
  const ex = (a) => arr(a).filter(okId).map((y) => ({ id: y.id, ...range(y), sets: sets(y.sets) }));
  const sess = (x) => ({ id: x.id, start: num(x.start, T), end: num(x.end, T) || undefined, name: str(x.name, 40), bw: num(x.bw, 350) || undefined, u: num(x.u, T), ex: ex(x.ex) });
  const bout = (a) => arr(a).filter((x) => SP.includes(x.sport)).slice(0, 12).map((x) => ({ sport: x.sport, km: num(x.km, 2000), min: num(x.min, 6000), p: Math.round(num(x.p, 99)), ...(okId(x) ? { id: x.id } : {}), ...(num(x.hr) ? { hr: Math.round(num(x.hr, 260)) } : {}), ...(x.done ? { done: true, at: num(x.at, T) } : {}) }));
  const muscles = (a) => (Array.isArray(a) ? a.filter((m) => Object.hasOwn(MUSCLES, m)) : []);
  const s = {
    ...e, upd: num(raw.upd, T), zero: num(raw.zero, T),
    profile: { ...e.profile, name: str(p.name, 20), kind: p.kind === 'f' ? 'f' : 'm', start: p.start === 1 || p.start === 2 ? p.start : 0, scale: p.scale === 'f' ? 'f' : 'm', bw: num(p.bw, 350) || 75, target: Math.min(7, Math.max(1, Math.round(num(p.target)) || 3)), rest: Math.round(num(p.rest, 900)) || 120, birth: Math.round(num(p.birth, 2100)), hrmax: Math.round(num(p.hrmax, 240)), title: feat(p.title) ? p.title : '', on: !!p.on, pid: /^[a-z0-9]{6,24}$/.test(p.pid) ? p.pid : e.profile.pid },
    game: { rank: Math.min(7, Math.round(num(g.rank))), exams: arr(g.exams).map((x) => ({ r: num(x.r, 7), t: num(x.t, T) })), seen: Array.isArray(g.seen) ? g.seen.filter(feat) : [], trial: num(g.trial, T) || null },
    sessions: arr(raw.sessions).filter((x) => okId(x) && num(x.start)).map(sess),
    active: raw.active && okId(raw.active) ? { ...sess(raw.active), cardio: bout(raw.active.cardio), edit: !!raw.active.edit } : null,
    cardio: arr(raw.cardio).filter((x) => okId(x) && num(x.date) && SP.includes(x.sport)).map((x) => ({ id: x.id, date: num(x.date, T), sport: x.sport, km: num(x.km, 2000), min: num(x.min, 6000), hr: Math.round(num(x.hr, 260)), u: num(x.u, T), ...(typeof x.sid === 'string' && ID.test(x.sid) ? { sid: x.sid, p: Math.round(num(x.p, 99)) } : {}) })),
    routines: arr(raw.routines).filter(okId).map((x) => ({ id: x.id, n: str(x.n, 40) || 'Modèle', u: num(x.u, T), ex: arr(x.ex).filter(okId).map((y) => ({ id: y.id, sets: Math.round(num(y.sets, 15)) || 3, lo: 8, hi: 12, ...range(y) })), ...(arr(x.cardio).length ? { cardio: bout(x.cardio) } : {}) })),
    custom: arr(raw.custom).filter((x) => okId(x) && muscles(x.m).length).map((x) => ({ id: x.id, n: str(x.n, 50) || 'Exercice', m: muscles(x.m), q: /^[a-z]{1,12}$/.test(x.q) ? x.q : 'autre', fr: 1, u: num(x.u, T), ...(x.t ? { t: 1 } : {}), ...(x.d ? { d: 1 } : {}), ...(num(x.b) ? { b: num(x.b, 1) } : {}) })),
    measures: arr(raw.measures).filter((x) => num(x.date)).map((x) => Object.fromEntries(['date', 'bw', 'waist', 'chest', 'arm', 'thigh'].filter((k) => num(x[k])).map((k) => [k, num(x[k], k === 'date' ? T : 350)]))),
    friends: arr(raw.friends).filter((x) => /^[GS]\.[\w-]{20,900}$/.test(x.code) && cleanCard(x.card)).map((x) => ({ code: x.code, card: cleanCard(x.card), at: num(x.at, T), u: num(x.u, T), ...('dit' in x ? { dit: num(x.dit, T) } : {}) })),
    plan: Object.fromEntries(Object.entries(obj(raw.plan)).filter(([k, v]) => /^[0-6]$/.test(k) && Array.isArray(v)).map(([k, v]) => [k, v.filter((x) => typeof x === 'string' && ID.test(x))])),
    quests: Object.fromEntries(Object.entries(obj(raw.quests)).filter(([k, v]) => DAYK.test(k) && v && Array.isArray(v.q)).map(([k, v]) => [k, { rest: !!v.rest, q: arr(v.q).slice(0, 3).map((q) => ({ k: str(q.k, 12), n: str(q.n, 90), ...(q.goal ? { goal: num(q.goal) } : {}), ...(Object.hasOwn(MUSCLES, q.m) ? { m: q.m } : {}), ...(okId(q) ? { id: q.id } : {}), ...(SP.includes(q.sp) ? { sp: q.sp } : {}), manual: !!q.manual, done: !!q.done })) }])),
    raid: Object.fromEntries(Object.entries(obj(raw.raid)).filter(([k, v]) => /^\d{4}-\d\d$/.test(k) && num(v?.in, T)).map(([k, v]) => [k, { in: num(v.in, T), ...(num(v.won, T) ? { won: num(v.won, T), n: Math.round(num(v.n, 99)) || 2 } : {}) }])),
    raids: Object.fromEntries(Object.entries(obj(raw.raids)).filter(([k]) => /^\d{4}-\d\d$/.test(k)).map(([k, R]) => [k, Object.fromEntries(Object.entries(obj(R)).filter(([r, v]) => /^[0-7]$/.test(r) && num(v?.in, T) && num(v.s)).map(([r, v]) => [r, { in: num(v.in, T), f: num(v.f, T), s: num(v.s, 3e6), g: Math.round(num(v.g, 99)), ...(v.solo ? { solo: 1 } : {}), ...(num(v.out, T) ? { out: num(v.out, T) } : {}), ...(num(v.won, T) ? { won: num(v.won, T), n: Math.round(num(v.n, 9)) || 1 } : {}) }]))])),
    hp: Object.fromEntries(Object.entries(obj(raw.hp)).filter(([k, v]) => /^\d{4}-\d\d(-\d\d)?$/.test(k) && num(v)).map(([k, v]) => [k, num(v, 1e8)])),
    del: Object.fromEntries(Object.entries(obj(raw.del)).filter(([k]) => k.length < 1000).map(([k, v]) => [k, num(v, T)])),
  };
  return s;
}
/** Remise à zéro (zero = sa date) : un appareil qui ne la connaît pas encore perd ses activités d'avant et garde celles d'après. */
const after = (s, z) => ((s.zero || 0) >= z ? s : { ...s, zero: z, sessions: s.sessions.filter((x) => (x.end || x.start) > z), cardio: s.cardio.filter((x) => x.date > z), quests: Object.fromEntries(Object.entries(s.quests).filter(([d]) => d > dayKey(z))), raid: Object.fromEntries(Object.entries(s.raid || {}).filter(([, r]) => r.in > z)), raids: Object.fromEntries(Object.entries(s.raids || {}).map(([m, R]) => [m, Object.fromEntries(Object.entries(R).filter(([, e]) => e.in > z))])), hp: Object.fromEntries(Object.entries(s.hp || {}).filter(([k]) => k > dayKey(z).slice(0, k.length))), game: emptyState().game, profile: { ...s.profile, title: '' } });
/** Fusionne deux appareils : chaque élément garde sa version la plus récente (u), une suppression gagne sauf si l'élément a été remis après. */
export function merge(a, b) {
  const z = Math.max(a.zero || 0, b.zero || 0), [n, o] = (a.upd >= b.upd ? [a, b] : [b, a]).map((s) => after(s, z)), del = { ...o.del }; for (const [k, v] of Object.entries(n.del || {})) del[k] = Math.max(v, del[k] || 0);
  const uni = (k, id) => { const m = new Map(); for (const x of [...o[k], ...n[k]]) { const i = id(x), old = m.get(i); if (Object.hasOwn(del, i) && (x.u || 0) <= del[i]) continue; if (!old || (x.u || 0) >= (old.u || 0)) m.set(i, x); } return [...m.values()]; };
  const quests = { ...o.quests }, score = (q) => q.q.filter((x) => x.done).length; for (const [d, q] of Object.entries(n.quests)) quests[d] = quests[d] && score(quests[d]) > score(q) ? quests[d] : q;
  const raid = { ...o.raid }; for (const [k, r] of Object.entries(n.raid || {})) raid[k] = raid[k]?.won && !r.won ? raid[k] : r;
  const raids = {}, quand = (e) => Math.max(e.in, e.out || 0); for (const s of [o, n]) for (const [m, R] of Object.entries(s.raids || {})) for (const [k, e] of Object.entries(R)) { const old = raids[m]?.[k]; if (!old || (!!e.won === !!old.won ? quand(e) >= quand(old) : e.won)) (raids[m] ||= {})[k] = e; } // une victoire l'emporte, sinon la dernière action
  const hp = { ...o.hp }; for (const [k, v] of Object.entries(n.hp || {})) hp[k] = Math.max(v, hp[k] || 0); // vie des boss : la même sur tous les appareils
  const lead = n.game.rank >= o.game.rank ? n : o;
  return { ...n, del, quests, raid, raids, hp, sessions: uni('sessions', (x) => x.id).sort((x, y) => x.start - y.start), cardio: uni('cardio', (x) => x.id).sort((x, y) => x.date - y.date), measures: uni('measures', (x) => 'm' + x.date), custom: uni('custom', (x) => x.id), routines: uni('routines', (x) => x.id), friends: uni('friends', (x) => 'f' + x.card.i), game: { ...n.game, rank: lead.game.rank, exams: lead.game.exams, seen: [...new Set([...n.game.seen, ...o.game.seen])] } };
}
/** Une copie locale par jour, 7 jours glissants, pour revenir en arrière en cas d'erreur. */
export async function snapshot(state) {
  await set('snap-' + dayKey(Date.now()), JSON.stringify(state));
  const old = (await keys()).filter((k) => String(k).startsWith('snap-')).sort().slice(0, -7);
  for (const k of old) await del(k);
}
/** Copie prise juste avant une remise à zéro, gardée 30 jours, les 3 dernières au plus. */
export async function keepBefore(state) {
  const now = Date.now(); await set('avant-' + now, JSON.stringify(state));
  const all = (await keys()).filter((k) => String(k).startsWith('avant-')).sort();
  for (const k of all) if (+k.slice(6) < now - 30 * 864e5 || all.indexOf(k) < all.length - 3) await del(k);
}
/** Copies présentes sur le téléphone, de la plus récente à la plus ancienne : {k, t, avant}. */
export const copies = async () => (await keys()).map(String).map((k) => (k.startsWith('avant-') ? { k, t: +k.slice(6), avant: 1 } : k.startsWith('snap-') ? { k, t: new Date(k.slice(5) + 'T23:59').getTime() } : null)).filter(Boolean).sort((a, b) => b.t - a.t);
