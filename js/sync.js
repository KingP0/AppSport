// Sauvegarde automatique chiffrée + cartes de classement, via les Gists GitHub de chaque joueur.
// Rien n'est jamais écrit dans le dépôt public. Le chiffrement est fait AVANT l'envoi (AES-256-GCM).
// Le jeton n'est envoyé qu'à api.github.com, le secret n'est envoyé nulle part. La « clé de secours » réunit les deux :
// elle ne sort du téléphone que si la personne la copie ou l'enregistre dans ses mots de passe.
import { get, set, del, normalize, merge } from './store.js';
import { cleanCard } from './core.js';
const API = 'https://api.github.com', F_SAVE = 'appsport-sauvegarde.json', F_CARD = 'appsport-carte.json', ITER = 600000;
export const TOKEN_URL = 'https://github.com/settings/personal-access-tokens/new?name=AppSport&description=Sauvegarde+chiffree+AppSport&expires_in=365&gists=write';
const te = new TextEncoder(), td = new TextDecoder();
const b64 = (u) => { u = new Uint8Array(u); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); };
const un64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const rnd = (n) => crypto.getRandomValues(new Uint8Array(n));
const pipe = async (u, S) => new Uint8Array(await new Response(new Blob([u]).stream().pipeThrough(S)).arrayBuffer());

export async function deriveKey(pass, salt, iter = ITER) {
  const m = await crypto.subtle.importKey('raw', te.encode(pass.normalize('NFKC')), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: iter }, m, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
export async function seal(obj, key, salt) {
  let u = te.encode(JSON.stringify(obj)), z = 0;
  if (globalThis.CompressionStream) { u = await pipe(u, new CompressionStream('gzip')); z = 1; }
  const iv = rnd(12), ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, u);
  return { appsport: 1, chiffrement: 'AES-256-GCM, PBKDF2-SHA256', iter: ITER, salt: b64(salt), iv: b64(iv), z, data: b64(ct) };
}
export async function unseal(box, key) {
  let u; try { u = new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: un64(box.iv) }, key, un64(box.data))); } catch { throw Object.assign(new Error('Clé ou phrase secrète incorrecte, ou sauvegarde abîmée.'), { bad: 1 }); }
  if (box.z) u = await pipe(u, new DecompressionStream('gzip'));
  return JSON.parse(td.decode(u));
}

const url64 = (u) => b64(u).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''), unurl = (s) => un64(s.replace(/-/g, '+').replace(/_/g, '/'));

// ---------- Clé de secours : jeton + secret en une seule chaîne ----------
const CLE = 'AppSport1.';
export const newSecret = () => url64(rnd(24));
export const packKey = (token, secret) => CLE + url64(te.encode(JSON.stringify([token, secret])));
/** Lit ce que la personne a collé : une clé de secours, ou un simple jeton GitHub. */
export function unpackKey(s) {
  s = String(s).replace(/\s+/g, '');
  if (s.startsWith(CLE)) { try { const [token, secret] = JSON.parse(td.decode(unurl(s.slice(CLE.length)))); if (token && secret && typeof token + typeof secret === 'stringstring') return { token, secret }; } catch { /* clé coupée */ } throw new Error('Cette clé est incomplète. Copie-la en entier.'); }
  if (/^(github_pat_|gh[a-z]_)\w{10,}$/.test(s)) return { token: s };
  throw new Error('Ce n\'est ni une clé de secours AppSport, ni un jeton GitHub.');
}
/** Mots de passe du téléphone : Chrome et navigateurs proches. Absent sur iPhone, où la clé se copie. */
export const canKeep = () => 'PasswordCredential' in globalThis && !!globalThis.navigator?.credentials;
export async function keep() { await navigator.credentials.store(new PasswordCredential({ id: 'AppSport', name: 'Sauvegarde AppSport', password: rescue() })); }
export async function recall() { if (!canKeep()) return null; try { const c = await navigator.credentials.get({ password: true, mediation: 'optional' }); return c?.password?.startsWith(CLE) ? c.password : null; } catch { return null; } }

let cfg = null, tok = null, sec = null;
const lock = async (key, text) => { const iv = rnd(12); return [iv, await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, te.encode(text))]; };
const unlock = async (key, iv, ct) => td.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv }, key, ct));
/** Jeton et secret sont rangés chiffrés, avec une clé que le navigateur refuse d'exporter. */
async function arm(key, salt, token, secret) { const [tiv, tct] = await lock(key, token), [siv, sct] = await lock(key, secret); tok = token; sec = secret; return { key, salt, tiv, tct, siv, sct }; }
export const status = () => (cfg ? { on: true, last: cfg.last, err: cfg.err, auth: cfg.auth, bad: cfg.bad, card: cfg.card, login: cfg.login, key: !!sec, kept: cfg.kept } : { on: false });
/** La clé de secours, ou null pour une sauvegarde activée avant que ces clés existent. */
export const rescue = () => (cfg && sec ? packKey(tok, sec) : null);
export const markKept = async () => { cfg.kept = Date.now(); await set('sync', cfg); };
export async function load() { cfg = (await get('sync')) || null; if (cfg) { tok = await unlock(cfg.key, cfg.tiv, cfg.tct); sec = cfg.sct ? await unlock(cfg.key, cfg.siv, cfg.sct) : null; } }
async function gh(path, opt = {}, token = tok) {
  let r; try { r = await fetch(API + path, { ...opt, cache: 'no-store', headers: { Accept: 'application/vnd.github+json', ...(token ? { Authorization: 'Bearer ' + token } : {}), ...(opt.body ? { 'Content-Type': 'application/json' } : {}) } }); } catch { throw Object.assign(new Error('Pas de connexion. La copie partira plus tard.'), { net: 1 }); }
  if (r.status === 401) throw Object.assign(new Error('Jeton GitHub refusé ou expiré. Crées-en un nouveau.'), { auth: 1 });
  if (r.status === 403 || r.status === 429) { const trop = r.status === 429 || r.headers.get('x-ratelimit-remaining') === '0' || !!r.headers.get('retry-after'); throw Object.assign(new Error(trop ? 'Trop de demandes à GitHub. La copie partira plus tard.' : 'Le jeton n\'a pas le droit « Gists : lecture et écriture ».'), { auth: !trop }); }
  if (r.status === 404) throw Object.assign(new Error('Introuvable sur GitHub.'), { nf: 1 });
  if (!r.ok) throw new Error('GitHub a répondu une erreur (' + r.status + ').');
  return r.status === 204 ? null : r.json();
}
async function readFile(g, name) {
  const f = g.files?.[name]; if (!f) return null;
  if (!f.truncated) return JSON.parse(f.content);
  if (!/^https:\/\/gist\.githubusercontent\.com\//.test(f.raw_url)) throw new Error('Adresse inattendue.');
  return (await fetch(f.raw_url, { cache: 'no-store' })).json();
}
const write = (id, name, obj, desc) => gh(id ? '/gists/' + id : '/gists', { method: id ? 'PATCH' : 'POST', body: JSON.stringify({ description: desc, ...(id ? {} : { public: false }), files: { [name]: { content: JSON.stringify(obj) } } }) });
const D_SAVE = 'AppSport : sauvegarde chiffrée (ne pas modifier)', D_CARD = 'AppSport : carte de classement';

async function listAll(token) { const list = []; for (let p = 1; p <= 5; p++) { const a = await gh(`/gists?per_page=100&page=${p}`, {}, token); list.push(...a); if (a.length < 100) break; } return list; }
const relocate = async (name) => (await listAll(tok)).find((g) => g.files[name])?.id || null;
/** Active la copie automatique. Une sauvegarde déjà présente est ouverte avec son secret et fusionnée ; sans secret, erreur « need ».
 * neuf : repartir d'une nouvelle sauvegarde à la place de l'ancienne. */
export async function connect(token, secret, state, neuf) {
  const list = await listAll(token), save = list.find((g) => g.files[F_SAVE]), card = list.find((g) => g.files[F_CARD]), found = !!save && !neuf;
  if (found && !secret) throw Object.assign(new Error('Il faut ta phrase secrète ou ta clé de secours.'), { need: 1, at: save.updated_at });
  const g = save && (await gh('/gists/' + save.id, {}, token)), box = found && (await readFile(g, F_SAVE)); secret ||= newSecret();
  const salt = found ? un64(box.salt) : rnd(16), key = await deriveKey(secret, salt, found ? box.iter : ITER); let out = state;
  if (found) { const old = normalize(await unseal(box, key)); if (old) out = { ...merge({ ...state, upd: 0, zero: Math.max(state.zero || 0, old.zero) }, old), active: state.active, upd: Date.now() }; } // réglages : ceux de la sauvegarde
  cfg = { ...(await arm(key, salt, token, secret)), save: save?.id || null, card: card?.id || null, login: list[0]?.owner?.login || '', last: 0, lastUpd: 0, rev: neuf ? g?.history?.[0]?.version || null : null, kept: 0 }; await set('sync', cfg);
  return { state: out, found, n: out.sessions.length + out.cardio.length };
}
/** Jeton expiré : on en met un nouveau, tout le reste est gardé. */
export async function renew(token) { await listAll(token); const [tiv, tct] = await lock(cfg.key, token); Object.assign(cfg, { tiv, tct, err: '', auth: false, kept: 0 }); tok = token; await set('sync', cfg); }
/** Supprime la sauvegarde et la carte de classement sur GitHub, puis oublie la connexion. */
export async function erase() { await busy?.catch(() => {}); await quitHub().catch(() => {}); for (const id of [cfg.save, cfg.card]) if (id) try { await gh('/gists/' + id, { method: 'DELETE' }); } catch (e) { if (!e.nf) throw e; } await disconnect(); }
export async function disconnect() { cfg = null; tok = null; sec = null; await del('sync'); }

async function writeCard(obj) { try { cfg.card = (await write(cfg.card, F_CARD, obj, D_CARD)).id; } catch (e) { if (!e.nf) throw e; cfg.card = (await write(await relocate(F_CARD), F_CARD, obj, D_CARD)).id; } }
let busy = null;
/** Envoie la sauvegarde. Si un autre appareil a écrit entre-temps, fusionne d'abord. Renvoie l'état fusionné s'il a changé.
 * secret : réécrit la sauvegarde avec ce nouveau secret, pour créer la clé de secours d'une connexion plus ancienne. */
export function push(state, card, secret) {
  if (!cfg) return Promise.resolve(null);
  return (busy = (busy || Promise.resolve()).catch(() => {}).then(async () => {
    if (!cfg) return null;
    let merged = null;
    try {
      if (cfg.save) {
        let g = null; try { g = await gh('/gists/' + cfg.save); } catch (e) { if (!e.nf) throw e; cfg.save = await relocate(F_SAVE); cfg.rev = null; if (cfg.save) g = await gh('/gists/' + cfg.save); }
        if (g && g.history?.[0]?.version !== cfg.rev) { const box = await readFile(g, F_SAVE); const other = box && normalize(await unseal(box, cfg.key)); if (other) { merged = { ...merge(state, other), active: state.active }; state = merged; } }
      }
      const day = new Date().toDateString(), changed = merged || secret || cfg.lastUpd !== state.upd || !cfg.save;
      if (changed) {
        const salt = secret ? rnd(16) : cfg.salt, key = secret ? await deriveKey(secret, salt) : cfg.key;
        const upd = state.upd, box = seal({ ...state, active: null }, key, salt), pub = card(state); // figés ensemble, avant l'envoi
        const g = await write(cfg.save, F_SAVE, await box, D_SAVE); cfg.save = g.id; cfg.rev = g.history?.[0]?.version || null;
        if (secret) Object.assign(cfg, await arm(key, salt, tok, secret), { kept: 0 });
        await writeCard(pub); cfg.lastUpd = upd; cfg.cardDay = day;
      } else if (cfg.cardDay !== day) { await writeCard(card(state)); cfg.cardDay = day; } // points et série à jour même sans séance
      cfg.last = Date.now(); Object.assign(cfg, { err: '', auth: false, bad: false }); await set('sync', cfg); return merged;
    } catch (e) { if (cfg) { Object.assign(cfg, { err: e.message, auth: !!e.auth, bad: !!e.bad }); await set('sync', cfg); } throw e; }
  }));
}

// ---------- Amis ----------
export const snapCode = (card) => 'S.' + url64(te.encode(JSON.stringify(card)));
export const liveCode = () => (cfg?.card ? 'G.' + cfg.card : null);
// Ajout réciproque sans serveur : celui qui ajoute dépose son code en commentaire sur la carte de l'autre, qui le lit à l'ouverture.
const MOT = 'AppSport : ajoute-moi à ton classement. ';
export const tell = (code) => gh(`/gists/${code.slice(2)}/comments`, { method: 'POST', body: JSON.stringify({ body: MOT + liveCode() }) });
/** Codes déposés sur ma carte depuis la dernière lecture : [{ code, at, login }]. seen(at) marque ce qui est traité. */
export async function invites() {
  if (!cfg?.card) return []; const out = [];
  for (let p = 1; p <= 5; p++) { const a = await gh(`/gists/${cfg.card}/comments?per_page=100&page=${p}`); for (const c of a) { const at = Date.parse(c.created_at), m = String(c.body || '').match(/\bG\.[0-9a-f]{20,40}\b/); if (m && at > (cfg.inv || 0) && m[0] !== liveCode()) out.push({ code: m[0], at, login: c.user?.login }); } if (a.length < 100) break; }
  return out.sort((x, y) => x.at - y.at).slice(-30);
}
export const seen = async (at) => { if (cfg) { cfg.inv = at; await set('sync', cfg); } };
/** Lit un code ami : « G. » se met à jour tout seul, « S. » est une photo figée des scores. */
export async function readFriend(code, login) {
  code = code.trim(); const m = code.match(/ami=([\w.-]+)/); if (m) code = m[1];
  if (/^G\.[0-9a-f]{20,40}$/.test(code)) { const g = await gh('/gists/' + code.slice(2)), c = cleanCard(await readFile(g, F_CARD)); if (login && g.owner?.login !== login) throw Object.assign(new Error('Cette carte n\'est pas à cette personne.'), { nf: 1 }); if (c) return { code, card: c, at: Date.now() }; }
  if (/^S\.[\w-]{20,900}$/.test(code)) { try { const c = cleanCard(JSON.parse(td.decode(unurl(code.slice(2))))); if (c) return { code, card: c, at: c.at }; } catch { /* code illisible */ } }
  throw new Error('Ce code ami n\'est pas valide. Demande à ton ami de te le renvoyer.');
}

// ---------- Liste commune des joueurs de raids ----------
// Un Gist public du compte qui héberge l'app. On s'y inscrit en y déposant son code de carte en commentaire, seulement après accord.
const HUB = 'KingP0', F_HUB = 'appsport-joueurs.json', D_HUB = 'AppSport : joueurs des raids. Chaque commentaire est le code public d\'un joueur.';
let hubId = null;
/** Trouve la liste. Sur le compte HUB, la crée si elle n'existe pas encore. */
export async function hub() {
  if (hubId || !cfg) return hubId;
  const a = await gh(`/users/${HUB}/gists?per_page=100`); hubId = a.filter((g) => g.files?.[F_HUB] && g.owner?.login === HUB).at(-1)?.id || null; // la plus ancienne, si deux appareils l'ont créée en même temps
  if (!hubId && cfg.save && !cfg.hub) {
    if (!cfg.login) cfg.login = (await gh('/gists/' + cfg.save)).owner?.login || '?';
    if (cfg.login === HUB) { hubId = (await gh('/gists', { method: 'POST', body: JSON.stringify({ description: D_HUB, public: true, files: { [F_HUB]: { content: JSON.stringify({ appsport: 1 }) } } }) })).id; cfg.hub = hubId; }
    await set('sync', cfg);
  }
  return (hubId ||= cfg.hub || null);
}
async function hubNotes() { const id = await hub(), out = []; if (id) for (let p = 1; p <= 10; p++) { const a = await gh(`/gists/${id}/comments?per_page=100&page=${p}`); for (const c of a) { const m = String(c.body || '').match(/\bG\.[0-9a-f]{20,40}\b/); if (m && c.user?.login) out.push({ id: c.id, code: m[0], login: c.user.login }); } if (a.length < 100) break; } return out; }
/** Inscrit ma carte dans la liste, une seule fois. */
export async function enroll() {
  const code = liveCode(); if (!code) throw new Error('Ta carte n\'est pas encore en ligne. Réessaie dans un instant.');
  if (cfg.told === code) return; const id = await hub(); if (!id) throw new Error('La liste des joueurs n\'est pas encore ouverte.');
  if (!(await hubNotes()).some((x) => x.code === code)) await gh(`/gists/${id}/comments`, { method: 'POST', body: JSON.stringify({ body: 'AppSport : joueur de raids. ' + code }) });
  cfg.told = code; await set('sync', cfg);
}
export const enrolled = () => !!cfg?.told && cfg.told === liveCode();
async function quitHub() { if (!cfg?.told) return; const id = await hub(); for (const x of await hubNotes()) if (x.code === cfg.told) await gh(`/gists/${id}/comments/${x.id}`, { method: 'DELETE' }); }
const morts = new Set();
/** Cartes de tous les joueurs inscrits. Une carte ne compte que si elle appartient au compte qui l'a déposée. */
export async function players() {
  const L = [...new Map((await hubNotes()).filter((x) => x.code !== liveCode() && !morts.has(x.code)).map((x) => [x.login, x])).values()].slice(-150), out = [];
  for (let i = 0; i < L.length; i += 6) await Promise.all(L.slice(i, i + 6).map(async (x) => { try { out.push((await readFriend(x.code, x.login)).card); } catch (e) { if (e.net || e.auth) throw e; morts.add(x.code); } }));
  return out;
}
