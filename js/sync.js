// Sauvegarde automatique chiffrée + cartes de classement, via les Gists GitHub de chaque joueur.
// Rien n'est jamais écrit dans le dépôt public. La phrase secrète et le jeton ne quittent pas le téléphone
// (le jeton n'est envoyé qu'à api.github.com). Le chiffrement est fait AVANT l'envoi (AES-256-GCM).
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
  let u; try { u = new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: un64(box.iv) }, key, un64(box.data))); } catch { throw new Error('Phrase secrète incorrecte, ou sauvegarde abîmée.'); }
  if (box.z) u = await pipe(u, new DecompressionStream('gzip'));
  return JSON.parse(td.decode(u));
}

let cfg = null, tok = null;
export const status = () => (cfg ? { on: true, last: cfg.last, err: cfg.err, card: cfg.card, login: cfg.login } : { on: false });
export async function load() { cfg = (await get('sync')) || null; if (cfg) tok = td.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: cfg.tiv }, cfg.key, cfg.tct)); }
async function gh(path, opt = {}, token = tok) {
  let r; try { r = await fetch(API + path, { ...opt, cache: 'no-store', headers: { Accept: 'application/vnd.github+json', ...(token ? { Authorization: 'Bearer ' + token } : {}), ...(opt.body ? { 'Content-Type': 'application/json' } : {}) } }); } catch { throw Object.assign(new Error('Pas de connexion. La copie partira plus tard.'), { net: 1 }); }
  if (r.status === 401) throw new Error('Jeton GitHub refusé ou expiré. Crées-en un nouveau.');
  if (r.status === 403 || r.status === 429) throw new Error(r.headers.get('x-ratelimit-remaining') === '0' ? 'Trop de demandes à GitHub. Réessaie dans une heure.' : 'Le jeton n\'a pas le droit « Gists : lecture et écriture ».');
  if (r.status === 404) throw Object.assign(new Error('Introuvable sur GitHub.'), { nf: 1 });
  if (!r.ok) throw new Error('GitHub a répondu une erreur (' + r.status + ').');
  return r.json();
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
/** Active la copie automatique. Si une sauvegarde existe déjà, elle est déchiffrée et fusionnée. */
export async function connect(token, pass, state) {
  token = token.trim(); const list = await listAll(token);
  const found = list.find((g) => g.files[F_SAVE]), card = list.find((g) => g.files[F_CARD]);
  let salt = rnd(16), key, out = state, restored = 0;
  if (found) {
    const box = await readFile(await gh('/gists/' + found.id, {}, token), F_SAVE); salt = un64(box.salt); key = await deriveKey(pass, salt, box.iter);
    const old = normalize(await unseal(box, key)); if (old) { restored = old.sessions.length + old.cardio.length; out = { ...merge({ ...state, upd: 0 }, old), active: state.active, upd: Date.now() }; } // réglages : ceux de la sauvegarde
  } else key = await deriveKey(pass, salt);
  const tiv = rnd(12), tct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv: tiv }, key, te.encode(token));
  cfg = { key, salt, tiv, tct, save: found?.id || null, card: card?.id || null, login: list[0]?.owner?.login || '', last: 0, lastUpd: 0, rev: null }; tok = token; await set('sync', cfg);
  return { state: out, restored };
}
export async function disconnect() { cfg = null; tok = null; await del('sync'); }

async function writeCard(obj) { try { cfg.card = (await write(cfg.card, F_CARD, obj, D_CARD)).id; } catch (e) { if (!e.nf) throw e; cfg.card = (await write(await relocate(F_CARD), F_CARD, obj, D_CARD)).id; } }
let busy = null;
/** Envoie la sauvegarde. Si un autre appareil a écrit entre-temps, fusionne d'abord. Renvoie l'état fusionné s'il a changé. */
export function push(state, card) {
  if (!cfg) return Promise.resolve(null);
  return (busy = (busy || Promise.resolve()).catch(() => {}).then(async () => {
    if (!cfg) return null;
    let merged = null;
    try {
      if (cfg.save) {
        let g = null; try { g = await gh('/gists/' + cfg.save); } catch (e) { if (!e.nf) throw e; cfg.save = await relocate(F_SAVE); cfg.rev = null; if (cfg.save) g = await gh('/gists/' + cfg.save); }
        if (g && g.history?.[0]?.version !== cfg.rev) { const box = await readFile(g, F_SAVE); const other = box && normalize(await unseal(box, cfg.key)); if (other) { merged = { ...merge(state, other), active: state.active }; state = merged; } }
      }
      const day = new Date().toDateString(), changed = merged || cfg.lastUpd !== state.upd || !cfg.save;
      if (changed) {
        const upd = state.upd, box = seal({ ...state, active: null }, cfg.key, cfg.salt), pub = card(state); // figés ensemble, avant l'envoi
        const g = await write(cfg.save, F_SAVE, await box, D_SAVE); cfg.save = g.id; cfg.rev = g.history?.[0]?.version || null;
        await writeCard(pub); cfg.lastUpd = upd; cfg.cardDay = day;
      } else if (cfg.cardDay !== day) { await writeCard(card(state)); cfg.cardDay = day; } // points et série à jour même sans séance
      cfg.last = Date.now(); cfg.err = ''; await set('sync', cfg); return merged;
    } catch (e) { if (cfg) { cfg.err = e.message; await set('sync', cfg); } throw e; }
  }));
}

// ---------- Amis ----------
const url64 = (s) => b64(te.encode(s)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
export const snapCode = (card) => 'S.' + url64(JSON.stringify(card));
export const liveCode = () => (cfg?.card ? 'G.' + cfg.card : null);
/** Lit un code ami : « G. » se met à jour tout seul, « S. » est une photo figée des scores. */
export async function readFriend(code) {
  code = code.trim(); const m = code.match(/ami=([\w.-]+)/); if (m) code = m[1];
  if (/^G\.[0-9a-f]{20,40}$/.test(code)) { const c = cleanCard(await readFile(await gh('/gists/' + code.slice(2)), F_CARD)); if (c) return { code, card: c, at: Date.now() }; }
  if (/^S\.[\w-]{20,900}$/.test(code)) { try { const c = cleanCard(JSON.parse(td.decode(un64(code.slice(2).replace(/-/g, '+').replace(/_/g, '/'))))); if (c) return { code, card: c, at: c.at }; } catch { /* code illisible */ } }
  throw new Error('Ce code ami n\'est pas valide. Demande à ton ami de te le renvoyer.');
}
