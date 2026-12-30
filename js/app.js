// AppSport : écrans et actions. Les règles du jeu sont dans core.js, la sauvegarde dans sync.js.
import * as C from './core.js';
import * as DB from './store.js';
import * as Sync from './sync.js';
import { aura, stopAura, bodyMap, muscleMap, lineChart, barChart } from './art.js';
import { FIG } from './heros.js';
import { $, esc, fr, big, date, uid, parse, mmss, toast, sheet, closeLayer, ask, I } from './ui.js';

const VERSION = '1.9.0', REPO = 'https://github.com/KingP0/AppSport';
let S = C.emptyState(), D, EX = [], exMap = new Map(), pick = null, installEvt = null, lastRoute = '', editing = null;
const ui = { prog: 'vue', arena: 'rang', map: 'rec', muscle: null, bio: { q: '', m: '', e: '', all: false, n: 40 }, cal: C.monthKey(Date.now()) };
const errors = [];
addEventListener('error', (e) => errors.push(e.message)); addEventListener('unhandledrejection', (e) => errors.push(String(e.reason?.message || e.reason)));

const exo = (id) => exMap.get(id);
const exName = (id) => exo(id)?.n || 'Exercice supprimé';
const standalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
const isIOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
/** Personnage : même échelle pour toutes les formes, posé sur son axe et sur ses pieds (repères dans heros.js). c : {k, r, f, b} */
const figId = (c) => `${c.k === 'f' ? 'f' : 'm'}-${C.formOf(c.r, c.f, c.b)}`;
const fig = (id, alt = '', o = '') => { const [w, h, x, hx, hy, a, b] = FIG[id]; return `<span class="fig" style="--w:${w};--h:${h};--cx:${x};--hx:${hx};--hy:${hy};--fa:${a};--fb:${b}"><img src="img/hero/${id}.webp" width="${w}" height="${h}" alt="${alt}" ${o}></span>`; };
/** Ma forme à un rang donné ; sans rang, celle du moment (rang + niveaux gagnés). */
const myFig = (r = S.game.rank, f = r === S.game.rank && D?.plus, k = S.profile.kind) => figId({ k, r, f, b: S.profile.start });
const today = () => C.dayKey(Date.now());
const routine = (id) => S.routines.find((r) => r.id === id);
const planName = (x) => (C.SPORTS[x] ? C.SPORTS[x].n : routine(x)?.n || '');
const win = (html, hot) => `<section class="win${hot ? ' hot' : ''}"><div class="b">${html}</div></section>`;
const top = (t, right = '', back) => `<div class="top">${back ? `<button class="ic" data-a="go" data-x="${back}" aria-label="Retour">${I.back}</button>` : ''}<h1>${t}</h1>${right}${back ? '' : `<button class="ic" data-a="toprofil" aria-label="Profil">${I.gear}</button>`}</div>`;
const go = (h) => { location.hash = '#/' + h; };
const kg = (k) => fr(k, 2) + ' kg';
const badge = (r) => `<span class="badge" style="--c:${C.RANK_COLOR[r]}">${C.RANKS[r]}</span>`;
/** Endurance faite pendant une séance : rangée avec elle, pas à part. */
const inside = (id) => S.cardio.filter((c) => c.sid === id).sort((a, b) => a.p - b.p), alone = () => S.cardio.filter((c) => !D.sids.has(c.sid));
const distTxt = (c) => [c.km ? (c.sport === 'swim' ? `${fr(c.km * 1000)} m` : `${fr(c.km, 2)} km`) : '', c.min ? mmss(c.min * 60) : ''].filter(Boolean).join(' en ');
const titleOf = (id) => C.FEATS.find((f) => f.id === id)?.n || '';

// ---------- État ----------
function rebuild() { exMap = new Map([...EX, ...S.custom].map((e) => [e.id, e])); D = C.derive(S, exo); const hp = C.freezeHp(D); if (Object.keys(hp).length) { S.hp = { ...S.hp, ...hp }; D = C.derive(S, exo); DB.set('state', S).catch(() => {}); } document.documentElement.style.setProperty('--ac', C.RANK_COLOR[S.game.rank]); }
let pushT;
/** commit=false : saisie en cours d'une séance, enregistrée sur le téléphone mais pas encore envoyée. */
function save(commit = true) {
  if (commit) { S.upd = Date.now(); rebuild(); if (Sync.status().on) { clearTimeout(pushT); pushT = setTimeout(backup, 6000); } }
  return DB.set('state', S).catch(() => toast('Impossible d\'enregistrer : le stockage du téléphone est plein ou bloqué.', 1));
}
/** Envoie la copie chiffrée. Renvoie true si elle est bien partie. secret : voir Sync.push. */
async function backup(loud, secret) {
  clearTimeout(pushT); if (!Sync.status().on) return false; let ok = true;
  try { const m = await Sync.push(S, (s) => C.publicCard(s, C.derive(s, exo)), secret); if (m) { S = { ...DB.merge(S, m), active: S.active }; await DB.set('state', S); rebuild(); if (!S.active) render(); } if (loud) toast('Sauvegarde envoyée'); } catch (e) { ok = false; if (loud) toast(e.message, 1); }
  if (lastRoute === 'profil') render(); return ok;
}
function questsToday() { const k = today(); if (!S.quests[k]) { S.quests[k] = C.makeQuests(S, D, exo, Date.now()); for (const o of Object.keys(S.quests).sort().slice(0, -400)) delete S.quests[o]; DB.set('state', S); } return S.quests[k]; }
function tickQuests() { const k = today(), out = []; for (const q of questsToday().q) if (!q.done && !q.manual && C.questProgress(S, D, exo, k, q) >= 1) { q.done = true; out.push(q); } return out; }
/** Note une suppression datée, pour qu'elle se propage aux autres appareils. */
const tomb = (id) => { S.del[id] = Date.now(); };
const touch = (o) => { o.u = Date.now(); return o; };
/** Après une suppression ou une modification, les quêtes automatiques de ce jour sont revérifiées. */
function recheck(t) { const k = C.dayKey(t); for (const q of S.quests[k]?.q || []) if (!q.manual) { q.done = false; q.done = C.questProgress(S, D, exo, k, q) >= 1; } save(); }
/** Nouvelles quêtes si le programme du jour change, sauf si la journée est déjà entamée. */
const freshQuests = () => { const k = today(); if (!D.days[k] && !S.quests[k]?.q.some((q) => q.done)) delete S.quests[k]; };
const lastSets = (id, not) => { for (let i = S.sessions.length - 1; i >= 0; i--) { if (S.sessions[i].id === not) continue; const e = S.sessions[i].ex.find((x) => x.id === id && C.doneSets(x).length); if (e) return C.doneSets(e); } return null; };

// ---------- QG ----------
function vHome() {
  const r = S.game.rank, k = today(), q = questsToday(), d = C.dow(Date.now()), plan = S.plan[d] || [], open = C.examOpen(S, D), m = C.monthKey(Date.now()), did = D.days[k];
  const mon = new Date(C.parseDay(C.weekKey(Date.now()))), days = ['L', 'M', 'M', 'J', 'V', 'S', 'D'].map((l, i) => { const x = new Date(mon); x.setDate(x.getDate() + i); return `<span class="${D.days[C.dayKey(x)] ? 'on' : ''}${i === d ? ' td' : ''}${(S.plan[i] || []).length ? ' pl' : ''}">${l}</span>`; }).join('');
  const st = Sync.status();
  return `<div class="splash"><b class="L ${['', '', 'n2', 'n3'][C.RANKS[r].length]}" aria-hidden="true">${C.RANKS[r]}</b><canvas id="aura"></canvas>${fig(myFig(), `Ton personnage de rang ${C.RANKS[r]}${D.plus ? ', forme évoluée' : ''}`)}
    <div class="id"><b>${esc(S.profile.name || 'Toi')}</b><span class="sm">${esc(titleOf(S.profile.title) || C.rankName(r, S.profile.kind))}</span></div><div class="pw"><div></div><div class="r"><span class="num">${D.streak}</span><br><span class="sm">semaine${D.streak > 1 ? 's' : ''}<br>d'affilée</span></div></div></div>
  <button class="xp puisq" data-a="topuis">${barre(r)}</button>
  <div class="xp"><div class="row"><h2 class="g">Niveau ${D.level}</h2><span class="sm mut">${fr(D.xpIn)} / ${fr(D.xpNeed)} XP</span></div><div class="bar"><i style="--w:${(D.xpIn / D.xpNeed) * 100}%"></i></div></div>
  ${!S.profile.start && r < 2 ? win(`<h2>D'où pars-tu ?</h2><p class="mut">Choisis la silhouette de départ de ton personnage. Elle changera avec tes rangs et tes niveaux.</p><div class="choose deb">${debuts(S.profile)}</div>`) : ''}
  ${open ? win(`<h2>${S.game.trial ? 'Examen en cours' : 'Tu peux passer rang ' + C.RANKS[r + 1]}</h2>${S.game.trial ? `<details><summary class="lk">Ce qu'il faut réussir</summary><p class="mut">${examText()}</p></details>` : ''}${S.game.trial ? '' : '<button class="bt p" data-a="exam">Passer l\'examen</button>'}`, 1) : ''}
  ${S.active ? win(`<h2>${esc(S.active.name)} en cours</h2><button class="bt p" data-a="go" data-x="seance">Reprendre la séance</button>`, 1) : win(plan.length ? `<div class="row"><div class="g"><p class="mut sm">Au programme aujourd'hui</p><h2>${plan.map((x) => esc(planName(x))).join(' + ')}</h2></div>${did ? `<span class="badge" style="--c:var(--vert)">Fait</span>` : ''}</div>${did ? '' : plan.map((x) => `<button class="bt p" data-a="${C.SPORTS[x] ? 'cardio' : 'start'}" data-x="${esc(x)}">${C.SPORTS[x] ? 'Noter ma sortie' : 'Commencer la séance'}</button>`).join('')}` : S.routines.length || Object.keys(S.plan).length ? `<h2>Jour de repos</h2>` : `<h2>Choisis ton programme</h2><p class="mut">Six programmes prêts à suivre, à adapter comme tu veux.</p><button class="bt p" data-a="go" data-x="programmes">Voir les programmes</button>`)}
  ${win(`<div class="row"><h2 class="g">Quêtes du jour</h2><span class="sm mut">${q.q.reduce((a, x) => a + C.questXp(x), 0) + C.questBonus(q)} XP en tout</span></div>${q.q.map((x, i) => { const p = C.questProgress(S, D, exo, k, x); return `<${x.manual ? 'button' : 'div'} class="q ${x.done ? 'ok' : ''}" ${x.manual ? `data-a="quest" data-x="${i}" aria-pressed="${!!x.done}"` : ''}><span class="k">${I.check}</span><span class="g"><span class="t">${esc(x.n)}</span>${x.manual || x.done ? '' : `<span class="bar"><i style="--w:${p * 100}%"></i></span>`}</span></${x.manual ? 'button' : 'div'}>`; }).join('')}`)}
  ${win(`<div class="row"><h2 class="g">Ta semaine</h2><span>${D.thisWeek} / ${S.profile.target} jours</span></div><div class="days">${days}</div>`)}
  ${bossCard(C.weekKey(Date.now()), 1)}
  ${st.on ? (st.err ? `<button class="lk red" data-a="go" data-x="profil">Sauvegarde en attente : ${esc(st.err)}</button>` : st.kept ? '' : '<button class="lk" data-a="mykey">Enregistre ta clé de secours</button>') : S.sessions.length + S.cardio.length > 1 ? win('<h3>Tes données sont seulement sur ce téléphone</h3><p class="mut">Active la copie automatique chiffrée pour ne rien perdre.</p><button class="bt" data-a="go" data-x="profil">Activer la sauvegarde</button>') : ''}`;
}
const examText = () => 'Dans une même séance de muscu : 10 séries validées et au moins 2 exercices à 90 % de ton record estimé. Ou une sortie d\'endurance à 90 % de ton meilleur score. Échauffe-toi bien.';
/** Affiche d'un boss. pv : vie restante, max : vie totale ; o.small : version courte de l'accueil */
function bossWin(b, pv, max, o) {
  return `<section class="win boss ${o.small ? 'mini' : ''} ${pv ? '' : 'dead'}" style="--ac:${b.c};--dx:${b.dx}px"><div class="b"><div class="pic"><img src="img/boss/${b.id}.webp" alt="${b.n} ${b.t}" width="960" height="1000"></div><div class="txt"><p class="sm">${o.label}</p><h2>${b.n}<br>${b.t}</h2><div class="bar"><i style="--w:${(pv / max) * 100}%;--c:${b.c}"></i></div><p class="sm pv">${o.pv}</p></div>${o.plus ? `<div class="plus">${o.plus}</div>` : ''}</div></section>`;
}
function bossCard(m, small) {
  const b = C.BOSSES[C.bossOf(m)], hp = C.bossHp(D, m), dm = C.bossDmg(D, m), left = Math.max(0, hp - dm), h = C.habits(D, m), n = Math.ceil(left / h.seance);
  return bossWin(b, left, hp, { small, label: left ? 'Boss de la semaine' : `Vaincu, +${fr(C.bossXp(D, m))} XP`, pv: left ? `${big(left)} / ${big(hp)} PV` : `${big(dm)} dégâts cette semaine`, plus: small || !left ? '' : `<div class="row"><span class="g">Environ ${n} séance${n > 1 ? 's' : ''}</span><b>+${fr(C.REG.bossXp + C.REG.bossRang * C.rankAt(D, m))} XP</b></div>` });
}

// ---------- Séances ----------
function vSessions() {
  const hist = [...S.sessions.map((s) => ({ t: s.start, s })), ...alone().map((c) => ({ t: c.date, c }))].sort((a, b) => b.t - a.t);
  return `${top('Séances')}
  ${win(`<div class="row"><h2 class="g">Ma semaine</h2><button class="lk" data-a="go" data-x="planning">Modifier</button></div>${['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'].map((n, i) => `<div class="row"><span class="mut" style="width:86px">${n}</span><span class="g">${(S.plan[i] || []).map((x) => esc(planName(x))).join(' + ') || '<span class="mut">Repos</span>'}</span></div>`).join('')}`)}
  <button class="bt" data-a="go" data-x="programmes">Programmes prêts à suivre</button>
  ${win(`<div class="row"><h2 class="g">Mes modèles</h2><button class="lk" data-a="newroutine">Créer</button></div>${S.routines.map((r) => `<div class="it"><button class="g" style="text-align:left;min-height:44px" data-a="go" data-x="modele/${esc(r.id)}"><b>${esc(r.n)}</b><br><span class="sm mut">${r.ex.length} exercice${r.ex.length > 1 ? 's' : ''}${(r.cardio || []).map((q) => ' + ' + C.SPORTS[q.sport].n.toLowerCase()).join('')}</span></button><button class="bt s" data-a="start" data-x="${esc(r.id)}">Lancer</button></div>`).join('') || '<p class="mut">Un modèle garde la liste de tes exercices pour relancer la même séance en un geste.</p>'}`)}
  <button class="bt" data-a="lib">Bibliothèque d'exercices</button>
  ${win(`<h2>Historique</h2>${hist.slice(0, ui.hist || 15).map(histRow).join('') || '<p class="mut">Tes séances terminées apparaîtront ici.</p>'}${hist.length > (ui.hist || 15) ? '<button class="lk" data-a="morehist">Voir plus</button>' : ''}`)}`;
}
const histRow = ({ s, c }) => { const i = s ? D.sess[s.id] : D.card[c.id]; return `<button class="it" data-a="go" data-x="${s ? 'detail/' + esc(s.id) : 'sortie/' + esc(c.id)}"><span class="g"><b>${s ? esc(s.name) : C.SPORTS[c.sport].n}</b><br><span class="sm mut">${date(s ? s.start : c.date)}, ${s ? [i.sets ? `${i.sets} séries` : '', ...inside(s.id).map((q) => C.SPORTS[q.sport].n.toLowerCase() + (q.km ? ` ${q.sport === 'swim' ? fr(q.km * 1000) + ' m' : fr(q.km, 1) + ' km'}` : ''))].filter(Boolean).join(' + ') : `${c.km ? fr(c.km, 2) + ' km' : fr(c.min) + ' min'}`}${i.prs ? `, ${i.prs} record${i.prs > 1 ? 's' : ''}` : ''}</span></span><span class="num">+${fr(i.xp)}</span></button>`; };

function vActive() {
  const a = S.active; if (!a) { setTimeout(() => location.replace('#/seances')); return ''; }
  const cs = a.cardio || [], n = a.ex.reduce((x, e) => x + C.doneSets(e).length, 0) + cs.filter((q) => q.done).length;
  return `${top(`<input id="aname" aria-label="Nom de la séance" data-f="aname" value="${esc(a.name)}" maxlength="40" style="font:700 22px Chakra;background:none;border:0;padding:0">`, `<span class="num" id="clock">${a.edit ? '' : mmss((Date.now() - a.start) / 1000)}</span>`, 'qg')}
  ${a.ex.map((e, i) => bouts(cs, i) + exCard(e, i, a)).join('')}${bouts(cs, a.ex.length, 1)}
  ${a.ex.length + cs.length ? '' : '<p class="mut">Ajoute un premier exercice pour commencer.</p>'}
  <button class="bt" data-a="addex">${I.plus} Ajouter un exercice</button><button class="bt" data-a="askbout" data-x="active">${I.plus} Ajouter course, vélo, natation…</button>
  <button class="bt p" data-a="finish" ${n ? '' : 'disabled'}>${a.edit ? 'Enregistrer les modifications' : 'Terminer la séance'}</button>
  <button class="lk red" data-a="${a.edit ? 'canceledit' : 'askdrop'}">${a.edit ? 'Annuler les modifications' : 'Abandonner la séance'}</button>`;
}
/** Endurance dans une séance : p = nombre d'exercices placés avant. */
const bouts = (cs, i, end) => cs.map((q, j) => (end ? q.p >= i : q.p === i) ? boutCard(q, j) : '').join('');
const boutFields = (q, x, f) => `<div class="st">${q.sport === 'other' ? '' : `<label class="sm">${q.sport === 'swim' ? 'Mètres' : 'Km'}<input inputmode="decimal" data-f="${f}" data-x="${x},km" value="${q.km ? fr(q.sport === 'swim' ? q.km * 1000 : q.km, 2).replace(/\s/g, '') : ''}" placeholder="0"></label>`}<label class="sm">Minutes<input inputmode="numeric" data-f="${f}" data-x="${x},m" value="${q.min ? Math.floor(q.min + 1e-6) : ''}" placeholder="0"></label><label class="sm">Secondes<input inputmode="numeric" data-f="${f}" data-x="${x},s" value="${q.min ? Math.round((q.min - Math.floor(q.min + 1e-6)) * 60) || '' : ''}" placeholder="0"></label></div>`;
const boutCard = (q, j) => win(`<div class="row"><h3 class="g">${C.SPORTS[q.sport].n}</h3><button class="ic" data-a="boutmenu" data-x="${j}" aria-label="Options de ${C.SPORTS[q.sport].n}">${I.gear.replace(/<circle.*\/>/, '<path d="M5 12h.1M12 12h.1M19 12h.1" stroke-width="4"/>')}</button></div>${boutFields(q, j, 'bout')}<button class="bt ${q.done ? '' : 'p'}" data-a="boutok" data-x="${j}" aria-pressed="${!!q.done}">${I.check} ${q.done ? `Validé${C.paceText(q) ? ', ' + C.paceText(q) : ''}` : 'Valider'}</button>`);
/** Écrit un champ distance ou durée. */
const setBout = (q, k, v) => { const n = parse(v), m = Math.floor(q.min + 1e-6), s = q.min - m; if (k === 'km') q.km = q.sport === 'swim' ? n / 1000 : n; else q.min = k === 'm' ? Math.floor(n) + s : m + Math.min(59, n) / 60; };
const VMAX = { run: 40, walk: 15, swim: 9, bike: 90, row: 35 };
const checkBout = (q) => { if (!(q.min > 0)) throw new Error('Indique la durée.'); if (q.sport !== 'other' && !q.km) throw new Error('Indique la distance.'); if (q.km / (q.min / 60) > VMAX[q.sport]) throw new Error('Cette vitesse semble impossible : vérifie la distance et la durée.'); };
function exCard(e, i, a) {
  const ex = exo(e.id); if (!ex) return win(`<p>Exercice introuvable.</p><button class="lk red" data-a="rmex" data-x="${i}">Retirer</button>`);
  const last = lastSets(e.id, a.id), sg = C.suggest(last, ex, e.lo, e.hi), unit = ex.t ? 'sec' : 'reps';
  return win(`<div class="row"><button class="row g" style="text-align:left" data-a="exinfo" data-x="${esc(e.id)}">${ex.i ? `<img class="ph" src="img/ex/${esc(e.id)}_0.webp" alt="" loading="lazy">` : ''}<h3 class="g">${esc(ex.n)}</h3></button><button class="ic" data-a="exmenu" data-x="${i}" aria-label="Options de ${esc(ex.n)}">${I.gear.replace(/<circle.*\/>/, '<path d="M5 12h.1M12 12h.1M19 12h.1" stroke-width="4"/>')}</button></div>
  ${last ? `<p class="sm mut">Dernière fois : ${last.slice(0, 5).map((s) => (ex.t ? `${s.r} s${s.k ? ' à ' + kg(s.k) : ''}` : `${s.k ? fr(s.k, 2) + ' × ' : ''}${s.r}`)).join(', ')}</p>` : ''}
  ${sg ? `<p class="tip"><b>${sg.k ? kg(sg.k) + ' × ' : ''}${sg.r} ${unit}</b></p>` : e.lo ? `<p class="tip">Vise ${e.lo === e.hi ? e.lo : `${e.lo} à ${e.hi}`} ${ex.t ? 'secondes' : 'reps'}</p>` : ''}
  <div class="set h"><span></span><span>${ex.b ? 'Lest kg' : ex.d ? 'kg / main' : 'kg'}</span><span>${unit}</span><button data-a="rpehelp" class="mut" aria-label="Qu'est-ce que l'effort ?">Effort ?</button><span></span></div>
  ${e.sets.map((s, j) => `<div class="set ${s.done ? 'dn' : ''}"><span class="n">${j + 1}</span><input inputmode="decimal" aria-label="Charge, série ${j + 1}" data-f="set" data-x="${i},${j},k" value="${s.k ? fr(s.k, 2).replace(/\s/g, '') : ''}" placeholder="${sg?.k ? fr(sg.k, 2) : 0}"><input inputmode="numeric" aria-label="${ex.t ? 'Secondes' : 'Répétitions'}, série ${j + 1}" data-f="set" data-x="${i},${j},r" value="${s.r || ''}" placeholder="${sg?.r || e.lo || 0}"><select aria-label="Effort ressenti, série ${j + 1}" data-f="set" data-x="${i},${j},w"><option value="0">–</option>${[6, 7, 8, 8.5, 9, 9.5, 10].map((w) => `<option value="${w}" ${s.w === w ? 'selected' : ''}>${fr(w, 1)}</option>`).join('')}</select><button class="ok" data-a="check" data-x="${i},${j}" aria-pressed="${!!s.done}" aria-label="Valider la série ${j + 1}">${I.check}</button></div>`).join('')}
  <div class="row"><button class="lk g" data-a="addset" data-x="${i}">+ Série</button>${e.sets.length > 1 ? `<button class="lk mut" data-a="rmset" data-x="${i}">Retirer la dernière</button>` : ''}</div>`);
}
const n0 = (a) => a.ex.reduce((x, e) => x + C.doneSets(e).length, 0);
function vDetail(id) {
  const L = inside(id), done = (i, end) => L.filter((q) => (end ? q.p >= i : q.p === i)).map((q) => win(`<div class="row"><h3 class="g">${C.SPORTS[q.sport].n}</h3>${D.prs.some((p) => p.cid === q.id) ? '<span class="badge" style="--c:var(--or)">Record</span>' : ''}</div><div class="row"><span class="g">${distTxt(q)}</span><span class="mut">${C.paceText(q)}</span></div>`)).join('');
  const s = S.sessions.find((x) => x.id === id); if (!s) return missing('seances'); const i = D.sess[id], did = s.ex.filter((e) => C.doneSets(e).length).map((e) => exo(e.id)).filter(Boolean), main = Object.keys(C.MUSCLES).filter((m) => did.some((e) => e.m.includes(m))), help = Object.keys(C.MUSCLES).filter((m) => !main.includes(m) && did.some((e) => e.s?.includes(m)));
  return `${top(esc(s.name), '', 'seances')}<p class="mut">${date(s.start, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}</p>
  <div class="st"><div><b class="num">${s.end ? fr((s.end - s.start) / 6e4) : '–'}</b><span>minutes</span></div><div><b class="num">${big(i.dmg)}</b><span>dégâts</span></div><div><b class="num">+${fr(i.xp)}</b><span>XP</span></div></div>
  ${main.length ? win(worked(main, help)) : ''}
  ${s.ex.map((e, k) => { const ex = exo(e.id), pr = D.prs.find((p) => p.sid === id && p.id === e.id); return done(k) + win(`<div class="row"><h3 class="g">${esc(exName(e.id))}</h3>${pr ? '<span class="badge" style="--c:var(--or)">Record</span>' : ''}</div>${C.doneSets(e).map((x, j) => `<div class="row"><span class="mut" style="width:22px">${j + 1}</span><span class="g">${ex?.t ? `${x.r} s${x.k ? ' à ' + kg(x.k) : ''}` : `${x.k ? kg(x.k) : 'Poids du corps'} × ${x.r}`}</span>${x.w ? `<span class="mut">effort ${fr(x.w, 1)}</span>` : ''}</div>`).join('')}`); }).join('')}
  ${done(s.ex.length, 1)}
  <button class="bt p" data-a="redo" data-x="${esc(id)}">Refaire cette séance</button><button class="bt" data-a="editsess" data-x="${esc(id)}">Modifier</button><button class="lk red" data-a="askdel" data-x="${esc(id)}">Supprimer la séance</button>`;
}
function vOuting(id) {
  const c = S.cardio.find((x) => x.id === id); if (!c) return missing('seances'); const i = D.card[id], z = C.zoneOf(c.hr, C.maxHr(S.profile, c.date)), sc = C.enduranceScore(c, S.profile.scale);
  return `${top(C.SPORTS[c.sport].n, '', 'seances')}<p class="mut">${date(c.date, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}</p><div class="st"><div><b class="num">${c.km ? fr(c.km, 2) : '–'}</b><span>km</span></div><div><b class="num">${fr(c.min)}</b><span>minutes</span></div><div><b class="num">+${fr(i.xp)}</b><span>XP</span></div></div>
  ${win(`${C.paceText(c) ? `<div class="row"><span class="g">Allure</span><b>${C.paceText(c)}</b></div>` : ''}${c.hr ? `<div class="row"><span class="g">Pouls moyen</span><b>${c.hr} bpm${z >= 0 ? ', ' + C.ZONES[z] : ''}</b></div>` : ''}${sc ? `<div class="row"><span class="g">Score d'endurance</span><b>${fr(sc)}</b>${badge(C.rankOf(sc))}</div>` : ''}<div class="row"><span class="g">Dégâts au boss</span><b>${big(i.dmg)}</b></div>`)}
  <button class="bt" data-a="cardio" data-x="${esc(c.sport)}" data-id="${esc(id)}">Modifier</button><button class="lk red" data-a="askdel" data-x="${esc(id)}">Supprimer la sortie</button>`;
}
const missing = (b) => `${top('Introuvable', '', b)}<p>Cet élément n'existe plus.</p>`;

function vPrograms() { return `${top('Programmes', '', 'seances')}<p class="mut">En choisir un crée ses modèles et remplit ta semaine. Tu pourras tout modifier.</p>${C.PROGRAMS.map((p) => win(`<div class="row"><h2 class="g">${p.n}</h2><span class="sm mut">${p.lvl}</span></div><p>${p.d}</p><details><summary class="lk">Voir les séances</summary>${Object.values(p.r).map((r) => `<p style="margin:8px 0"><b>${r.n}</b><br><span class="mut sm">${r.ex.map((e) => `${esc(exName(e.id))} ${e.sets} × ${e.lo === e.hi ? e.lo : e.lo + '-' + e.hi}${exo(e.id)?.t ? ' s' : ''}`).join('<br>')}</span></p>`).join('')}</details><button class="bt p" data-a="program" data-x="${p.id}">Suivre ce programme</button>`)).join('')}`; }
function vPlan() { return `${top('Ma semaine', '', 'seances')}<p class="mut">Les jours sans rien sont des jours de repos : ils ne cassent pas ta série.</p>${['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'].map((n, i) => `<label>${n}<select data-f="plan" data-x="${i}"><option value="">Repos</option>${S.routines.length ? `<optgroup label="Mes modèles">${S.routines.map((r) => `<option value="${esc(r.id)}" ${(S.plan[i] || [])[0] === r.id ? 'selected' : ''}>${esc(r.n)}</option>`).join('')}</optgroup>` : ''}<optgroup label="Endurance">${Object.entries(C.SPORTS).map(([k, s]) => `<option value="${k}" ${(S.plan[i] || [])[0] === k ? 'selected' : ''}>${s.n}</option>`).join('')}</optgroup></select></label>`).join('')}`; }
function vRoutine(id) {
  const r = routine(id); if (!r) return missing('seances'); const blocs = (end) => (r.cardio || []).map((q, j) => (+!!q.p !== end ? '' : win(`<div class="row"><h3 class="g">${C.SPORTS[q.sport].n}</h3><button class="ic" data-a="rboutdel" data-x="${esc(id)},${j}" aria-label="Retirer">${I.x}</button></div><label class="sm">Moment<select data-f="rboutp" data-x="${esc(id)},${j}"><option value="0">Au début, avant les exercices</option><option value="99" ${q.p ? 'selected' : ''}>À la fin, après les exercices</option></select></label>${boutFields(q, `${esc(id)},${j}`, 'rbout')}`))).join('');
  return `${top('Modèle', '', 'seances')}<label>Nom<input data-f="rname" data-x="${esc(id)}" value="${esc(r.n)}" maxlength="40"></label>
  ${blocs(0)}${r.ex.map((e, i) => win(`<h3>${esc(exName(e.id))}</h3><div class="row" style="order:3;justify-content:flex-end;margin:-6px 0 -8px"><button class="ic" data-a="rmove" data-x="${esc(id)},${i},-1" aria-label="Monter" ${i ? '' : 'disabled style="opacity:.3"'}>${I.up}</button><button class="ic" data-a="rmove" data-x="${esc(id)},${i},1" aria-label="Descendre" ${i < r.ex.length - 1 ? '' : 'disabled style="opacity:.3"'}>${I.down}</button><button class="ic" data-a="rdel" data-x="${esc(id)},${i}" aria-label="Retirer">${I.x}</button></div><div class="st">${[['sets', 'Séries'], ['lo', exo(e.id)?.t ? 'Sec. min' : 'Reps min'], ['hi', exo(e.id)?.t ? 'Sec. max' : 'Reps max']].map(([k, n]) => `<label class="sm">${n}<input inputmode="numeric" data-f="rset" data-x="${esc(id)},${i},${k}" value="${e[k]}"></label>`).join('')}</div>`)).join('')}
  ${blocs(1)}
  <button class="bt" data-a="radd" data-x="${esc(id)}">${I.plus} Ajouter un exercice</button><button class="bt" data-a="askbout" data-x="${esc(id)}">${I.plus} Ajouter course, vélo, natation…</button><button class="bt p" data-a="start" data-x="${esc(id)}" ${r.ex.length + (r.cardio || []).length ? '' : 'disabled'}>Lancer cette séance</button><button class="lk red" data-a="askdelr" data-x="${esc(id)}">Supprimer le modèle</button>`;
}

// ---------- Bibliothèque ----------
const norm = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const EQS = { corps: 'Poids du corps', barre: 'Barre', halteres: 'Haltères', poulie: 'Poulie', machine: 'Machine', kettlebell: 'Kettlebell', elastique: 'Élastique', autre: 'Autre' };
function libList() {
  const b = ui.bio, q = norm(b.q).split(/\s+/).filter(Boolean);
  const L = [...S.custom, ...EX].filter((e) => (b.all || e.fr) && (!b.m || e.m.includes(b.m)) && (!b.e || e.q === b.e) && q.every((w) => norm(e.n + ' ' + (e.en || '') + ' ' + e.m.map((m) => C.MUSCLES[m]).join(' ')).includes(w)));
  if (D) L.sort((x, y) => (D.hist[y.id]?.length || 0) - (D.hist[x.id]?.length || 0));
  return `<p class="mut sm">${L.length} exercice${L.length > 1 ? 's' : ''}${b.all ? '' : ' en français'}</p>${L.slice(0, b.n).map((e) => `<div class="it"><button class="row g" style="text-align:left" data-a="exinfo" data-x="${esc(e.id)}">${e.i ? `<img src="img/ex/${esc(e.id)}_0.webp" alt="" loading="lazy">` : '<span class="ph"></span>'}<span class="g"><b>${esc(e.n)}</b><br><span class="sm mut">${e.m.map((m) => C.MUSCLES[m]).join(', ')}, ${(EQS[e.q] || 'autre').toLowerCase()}</span></span></button>${pick ? `<button class="ic" data-a="pick" data-x="${esc(e.id)}" aria-label="Ajouter ${esc(e.n)}">${I.plus}</button>` : ''}</div>`).join('')}${L.length > b.n ? '<button class="bt" data-a="libmore">Afficher plus</button>' : ''}${L.length ? '' : `<p>Aucun résultat.${b.all ? '' : ' Essaie avec le catalogue complet, ou crée ton exercice.'}</p>`}`;
}
function vLib() {
  const b = ui.bio;
  return `${top(pick ? 'Choisir un exercice' : 'Exercices', `<button class="lk" data-a="newex">Créer</button>`, pick ? pick.back : 'seances')}<input type="search" data-f="libq" value="${esc(b.q)}" placeholder="Développé, squat, dos…" aria-label="Rechercher un exercice">
  <div class="chips"><button class="${b.m ? '' : 'on'}" data-a="libm" data-x="">Tous</button>${Object.entries(C.MUSCLES).map(([k, n]) => `<button class="${b.m === k ? 'on' : ''}" data-a="libm" data-x="${k}">${n}</button>`).join('')}</div>
  <div class="two"><select data-f="libe" aria-label="Matériel"><option value="">Tout matériel</option>${Object.entries(EQS).map(([k, n]) => `<option value="${k}" ${b.e === k ? 'selected' : ''}>${n}</option>`).join('')}</select><select data-f="liball" aria-label="Catalogue"><option value="">En français</option><option value="1" ${b.all ? 'selected' : ''}>Catalogue complet</option></select></div><div id="lib">${libList()}</div>`;
}
/** Carte des muscles sollicités, avec sa légende. */
const names = (a) => a.map((m, i) => (i ? C.MUSCLES[m].toLowerCase() : C.MUSCLES[m])).join(', ');
const worked = (main, help) => `<div class="mus">${muscleMap(main, help)}<div><p><i class="c1"></i><b>Principal</b><br>${names(main)}</p>${help.length ? `<p><i class="c2"></i><b>Aide</b><br>${names(help)}</p>` : ''}</div></div>`;
function exInfo(id) {
  const e = exo(id); if (!e) return; const b = D.best[id], h = (D.hist[id] || []).slice(-60);
  const val = (x) => (e.t ? `${fr(x)} s` : `${fr(x, 1)} kg`);
  sheet(e.n, `${e.i ? `<div class="pics"><img src="img/ex/${esc(id)}_0.webp" alt="Position de départ"><img src="img/ex/${esc(id)}_1.webp" alt="Position d'arrivée"></div>` : ''}${worked(e.m, (e.s || []).filter((m) => !e.m.includes(m)))}${Array.isArray(e.c) ? `<p class="mut sm">Consignes d'origine en anglais</p><ol lang="en">${e.c.map((x) => `<li>${esc(x)}</li>`).join('')}</ol>` : e.c ? `<p>${esc(e.c)}</p>` : ''}
  ${b ? `<div class="row"><div class="g"><p class="mut sm">${e.t ? 'Record' : 'Record estimé sur 1 rep'}</p><b class="num" style="font-size:26px">${val(b.v)}</b><br><span class="sm mut">${e.t ? '' : `${b.k ? kg(b.k) + ' × ' : ''}${b.r} reps, `}${date(b.t, { day: 'numeric', month: 'long' })}</span></div>${b.sc ? badge(C.rankOf(b.sc)) : ''}</div>${lineChart(h.map((x) => ({ t: x.t, v: x.v, l: e.t ? '' : `${x.k ? fr(x.k, 2) + ' × ' : ''}${x.r}` })), val, 'ex')}` : '<p class="mut">Pas encore de performance enregistrée.</p>'}
  ${pick ? `<button class="bt p" data-a="pick" data-x="${esc(id)}">Ajouter à ${pick.to === 'active' ? 'la séance' : 'ce modèle'}</button>` : ''}${id.startsWith('c-') ? `<button class="lk red" data-a="delex" data-x="${esc(id)}">Supprimer cet exercice</button>` : ''}`);
}

// ---------- Progrès ----------
function vProgress() {
  const T = { vue: 'Bilan', muscles: 'Muscles', records: 'Records', succes: 'Succès', corps: 'Corps' };
  return `${top('Progrès')}<div class="seg" role="tablist">${Object.entries(T).map(([k, n]) => `<button role="tab" aria-selected="${ui.prog === k}" class="${ui.prog === k ? 'on' : ''}" data-a="ptab" data-x="${k}">${n}</button>`).join('')}</div>${{ vue: pView, muscles: pMuscles, records: pRecords, succes: pFeats, corps: pBody }[ui.prog]()}`;
}
const weekStats = (off) => { const m = C.parseDay(C.weekKey(Date.now())) + off * 7 * C.DAY, o = { n: 0, dmg: 0, sets: 0, min: 0, xp: 0, prs: 0 }; for (let i = 0; i < 7; i++) { const d = D.days[C.dayKey(m + i * C.DAY)]; if (d) { o.n++; o.dmg += d.dmg; o.sets += d.sets; o.min += d.min; o.xp += d.xp; } } o.prs = D.prs.filter((p) => C.weekKey(p.t) === C.dayKey(m)).length; o.m = m; return o; };
function pView() {
  const a = weekStats(0), b = weekStats(-1), rows = Array.from({ length: 8 }, (_, i) => { const w = weekStats(i - 7); return { v: w.dmg, l: new Date(w.m).toLocaleDateString('fr-FR', { day: 'numeric', month: 'numeric' }) }; });
  const diff = b.dmg ? Math.round((a.dmg / b.dmg - 1) * 100) : null, [y, mo] = ui.cal.split('-').map(Number), first = C.dow(new Date(y, mo - 1, 1, 12)), len = new Date(y, mo, 0).getDate();
  return `${win(`<div class="row"><h2 class="g">Bilan de la semaine</h2><button class="lk" data-a="shareweek">Partager</button></div><div class="st"><div><b class="num">${a.n}</b><span>jour${a.n > 1 ? 's' : ''} actif${a.n > 1 ? 's' : ''}</span></div><div><b class="num">${big(a.dmg)}</b><span>dégâts</span></div><div><b class="num">${fr(a.min)}</b><span>minutes</span></div><div><b class="num">${a.sets}</b><span>séries</span></div><div><b class="num">${a.prs}</b><span>record${a.prs > 1 ? 's' : ''}</span></div><div><b class="num">${fr(a.xp)}</b><span>XP</span></div></div>${diff === null ? '' : `<p class="mut sm">${diff >= 0 ? '+' : ''}${diff} % de dégâts par rapport à toute la semaine dernière</p>`}`)}
  ${win(`<h2>Dégâts par semaine</h2>${barChart(rows, big, 'wk')}`)}
  ${win(`<div class="row"><button class="ic" data-a="cal" data-x="-1" aria-label="Mois précédent">${I.back}</button><h2 class="g" style="text-align:center">${new Date(y, mo - 1, 1).toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' })}</h2><button class="ic" style="transform:scaleX(-1)" data-a="cal" data-x="1" aria-label="Mois suivant">${I.back}</button></div><div class="cal">${[...'LMMJVSD'].map((l) => `<span class="d">${l}</span>`).join('')}${'<span></span>'.repeat(first)}${Array.from({ length: len }, (_, i) => { const k = `${ui.cal}-${String(i + 1).padStart(2, '0')}`; return D.days[k] ? `<button class="on${k === today() ? ' td' : ''}" data-a="day" data-x="${k}" aria-label="${i + 1}, voir l'activité">${i + 1}</button>` : `<span class="${k === today() ? 'td' : ''}">${i + 1}</span>`; }).join('')}</div>`)}`;
}
function pMuscles() {
  const rec = C.recovery(S, exo), ws = C.weekSets(S, exo), mode = ui.map, M = { rec: ['Récupération', (m) => 1 - rec[m] / 100, (m) => `${rec[m]} % récupéré`, 'Reposé', 'Fatigué'], vol: ['7 jours', (m) => Math.min(1, ws[m] / 16), (m) => `${fr(ws[m], 1)} séries sur 7 jours`, '0 série', '16 et plus'], rang: ['Rang', (m) => D.muscle[m] / 110, (m) => `rang ${C.RANKS[C.rankOf(D.muscle[m])]}, score ${fr(D.muscle[m])}`, 'E', 'SSS'] };
  const [, val, lab, lo, hi] = M[mode], ms = Object.keys(C.MUSCLES), sel = ui.muscle;
  return `<div class="seg">${Object.entries(M).map(([k, v]) => `<button class="${mode === k ? 'on' : ''}" data-a="map" data-x="${k}">${v[0]}</button>`).join('')}</div>${win(`<div class="map${mode === 'rang' ? ' or' : ''}">${bodyMap(Object.fromEntries(ms.map((m) => [m, val(m)])), lab, sel)}<div class="scale"><span>${lo}</span><i></i><span>${hi}</span></div></div>${sel ? `<div class="row"><p class="g"><b>${C.MUSCLES[sel]}</b><br><span class="mut">${lab(sel)}</span></p><button class="lk" data-a="mlib" data-x="${sel}">Exercices</button></div>` : '<p class="mut sm">Touche un muscle pour le détail.</p>'}`)}
  ${win(ms.map((m) => `<button class="row" style="text-align:left;min-height:36px" data-a="muscle" data-x="${m}"><span class="g">${C.MUSCLES[m]}</span><span class="mut sm">${mode === 'rang' ? fr(D.muscle[m]) : lab(m).replace(' sur 7 jours', '').replace(' récupéré', '')}</span>${mode === 'rang' ? badge(C.rankOf(D.muscle[m])) : ''}</button>`).join(''))}`;
}
function pRecords() {
  const L = Object.entries(D.best).filter(([id]) => exo(id)).sort((a, b) => b[1].sc - a[1].sc || b[1].t - a[1].t), cb = Object.entries(D.cardioBest);
  return `${win(`<h2>Derniers records battus</h2>${D.prs.slice(-6).reverse().map((p) => `<div class="it"><span class="g"><b>${p.id ? esc(exName(p.id)) : C.SPORTS[p.sport].n}</b><br><span class="sm mut">${date(p.t)}</span></span><span class="r">${p.id ? `<b>${exo(p.id)?.t ? fr(p.v) + ' s' : fr(p.v, 1) + ' kg'}</b><br><span class="sm mut">+${fr((p.v / p.prev - 1) * 100, 1)} %</span>` : `<b>${fr(p.km, 2)} km</b><br><span class="sm mut">${p.dist ? 'plus longue sortie' : C.paceText(p)}</span>`}</span></div>`).join('') || '<p class="mut">Ta première séance sert de référence. Les records arrivent dès la deuxième.</p>'}`)}
  ${cb.length ? win(`<h2>Endurance</h2>${cb.map(([k, c]) => `<div class="it"><span class="g"><b>${C.SPORTS[k].n}</b><br><span class="sm mut">Plus longue : ${fr(c.km, 2)} km</span></span>${c.sc ? badge(C.rankOf(c.sc)) : ''}</div>`).join('')}`) : ''}
  ${L.length ? win(`<h2>Maxi estimés</h2><p class="mut sm">Sur une répétition. Pour les tractions, pompes et dips, ton poids de corps est compris.</p>${L.map(([id, b]) => `<button class="it" data-a="exinfo" data-x="${esc(id)}"><span class="g"><b>${esc(exName(id))}</b><br><span class="sm mut">${date(b.t)}</span></span><b>${exo(id).t ? fr(b.v) + ' s' : fr(b.v, 1) + ' kg'}</b>${b.sc ? badge(C.rankOf(b.sc)) : ''}</button>`).join('')}`) : ''}`;
}
const MES = { bw: ['Poids', 'kg'], waist: ['Taille', 'cm'], chest: ['Poitrine', 'cm'], arm: ['Bras', 'cm'], thigh: ['Cuisse', 'cm'] };
function pBody() {
  const k = ui.mes || 'bw', L = S.measures.filter((m) => m[k]).sort((a, b) => a.date - b.date), u = MES[k][1];
  return `<div class="chips">${Object.entries(MES).map(([x, [n]]) => `<button class="${k === x ? 'on' : ''}" data-a="mes" data-x="${x}">${n}</button>`).join('')}</div>${win(`<h2>${MES[k][0]}</h2>${L.length ? lineChart(L.map((m) => ({ t: m.date, v: m[k] })), (v) => `${fr(v, 1)} ${u}`, 'mes') : '<p class="mut">Aucune mesure pour l\'instant.</p>'}`)}<button class="bt p" data-a="measure">Ajouter une mesure</button>${S.measures.length ? win(`<h2>Historique</h2>${[...S.measures].sort((a, b) => b.date - a.date).slice(0, 20).map((m) => `<div class="it"><span class="g"><b>${date(m.date)}</b><br><span class="sm mut">${Object.entries(MES).filter(([x]) => m[x]).map(([x, [n, v]]) => `${n} ${fr(m[x], 1)} ${v}`).join(', ')}</span></span><button class="ic" data-a="delmes" data-x="${m.date}" aria-label="Supprimer la mesure">${I.x}</button></div>`).join('')}`) : ''}`;
}

// ---------- Arène ----------
function vArena() {
  const T = { rang: 'Rang', combats: 'Combats', amis: 'Amis' };
  return `${top('Arène')}<div class="seg" role="tablist">${Object.entries(T).map(([k, n]) => `<button role="tab" aria-selected="${ui.arena === k}" class="${ui.arena === k ? 'on' : ''}" data-a="atab" data-x="${k}">${n}</button>`).join('')}</div>${{ rang: aRank, combats: aFights, amis: aFriends }[ui.arena]()}`;
}
function aRank() {
  const r = S.game.rank, nx = Math.min(7, r + 1), reg = Math.round(D.regularity);
  // Toutes les formes : une par rang, plus une forme évoluée débloquée par les niveaux gagnés dans le rang
  const lad = C.RANKS.flatMap((n, i) => (i < 7 ? [0, 1] : [0]).map((f) => { const ok = i < r || (i === r && (!f || D.plus)), here = i === r && !!f === D.plus; return `<div class="${ok ? '' : 'no'}" style="--c:${C.RANK_COLOR[i]}" ${here ? 'id="here"' : ''}><b>${n}${f ? '<i>+</i>' : ''}</b>${fig(myFig(i, f), `${ok ? 'Forme débloquée' : 'Forme verrouillée'}, rang ${n}${f ? ' évolué' : ''}`, 'loading="lazy"')}<span>${here ? 'Toi' : !f ? C.rankName(i, S.profile.kind) : ok ? 'Évolution' : i === r ? `Niveau ${D.nextForm}` : `+${C.FORM_STEP[i]} niveaux`}</span></div>`; })).join('');
  return `<div class="lad" id="lad">${lad}</div>
  ${win(`<h2>Rang ${C.RANKS[r]}, ${C.rankName(r, S.profile.kind)}</h2>${barre(r)}${hexa(D.disc)}<div class="row"><span class="g">Régularité</span><b>${reg} %</b></div><div class="bar"><i style="--w:${reg}%"></i></div>${C.examOpen(S, D) ? (S.game.trial ? `<p>${examText()}</p>` : '<button class="bt p" data-a="exam">Passer l\'examen</button>') : ''}<button class="lk" style="align-self:start" data-a="ranghelp">Comment monter de rang ?</button>`)}`;
}
/** Hexagone des six disciplines, avec leur note. */
function hexa(d) {
  const K = Object.keys(C.DISC), R = 84, cx = 165, cy = 126, ang = (i) => (i * 60 - 90) * Math.PI / 180, pt = (i, v) => { const q = (R * Math.min(100, v)) / 100; return [cx + q * Math.cos(ang(i)), cy + q * Math.sin(ang(i))].map((n) => n.toFixed(1)); }, poly = (f) => K.map((x, i) => pt(i, f(x)).join()).join(' ');
  const noms = K.map((x, i) => { const lx = (cx + (R + 12) * Math.cos(ang(i))).toFixed(1), ly = cy + (R + 12) * Math.sin(ang(i)), y = i === 0 ? ly - 16 : i === 3 ? ly + 12 : ly - 2, o = `x="${lx}" text-anchor="${i % 3 ? (i < 3 ? 'start' : 'end') : 'middle'}"`, v = Math.round(d[x]); return `<text ${o} y="${y.toFixed(1)}" class="hl">${C.DISC[x]}</text><text ${o} y="${(y + 17).toFixed(1)}" class="hv ${v ? '' : 'z'}">${v || '–'}</text>`; }).join('');
  return `<svg class="hexa" viewBox="0 0 330 252" role="img" aria-label="${K.map((x) => `${C.DISC[x]} ${Math.round(d[x])} sur 100`).join(', ')}">${[100, 70, 35].map((v) => `<polygon points="${poly(() => v)}" class="hg"/>`).join('')}${K.map((x, i) => { const [a, b] = pt(i, 100); return `<line x1="${cx}" y1="${cy}" x2="${a}" y2="${b}" class="hg"/>`; }).join('')}<polygon points="${poly((x) => Math.max(3, d[x]))}" class="hp"/>${noms}</svg>`;
}
const barre = (r) => { const nx = Math.min(7, r + 1); return `<div class="row puis"><span class="g"><b class="num">${D.power}</b> puissance</span>${r < 7 ? `<span class="mut">${C.RANK_MIN[nx]} pour ${badge(nx)}</span>` : ''}</div><div class="bar"><i style="--w:${Math.min(100, (D.power / C.RANK_MIN[nx]) * 100)}%"></i></div>`; };
function rangSheet(d) {
  const best = Object.entries(D.disc).sort((a, b) => b[1] - a[1])[0][0], k = C.DISC[d] ? d : best, g = C.reperes(exo, D.bwNow, S.profile.scale, k), nx = S.game.rank + 1;
  sheet('Monter de rang', `<label>Repères pour toi<select data-f="disc">${Object.entries(C.DISC).map(([x, n]) => `<option value="${x}" ${x === k ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
  <table class="tab"><thead><tr><th>Niveau</th><th>${g.T[0]}</th><th>${g.T[1]}</th></tr></thead><tbody>${g.L.map((x, i) => `<tr class="${i + 1 === nx ? 'on' : ''}"><th>${badge(i + 1)} <span class="mut">${C.RANK_MIN[i + 1]}</span></th><td>${x[0]}</td><td>${x[1]}</td></tr>`).join('')}</tbody></table>
  <details><summary class="lk">Le calcul</summary><p class="mut">Ta meilleure discipline, plus jusqu'à 10 points pour chacune des trois suivantes. Ta régularité sur 4 semaines compte pour ${fr(C.REG.regularite * 100)} %.</p></details><details><summary class="lk">L'examen</summary><p class="mut">${examText()}</p></details>`);
}
const valTxt = (f, v) => { const n = (x) => (x >= 1e4 ? big(x) : fr(x, x < 10 && x % 1 ? 2 : 0)); return `${n(Math.min(v, f.goal))} / ${n(f.goal)}${f.u ? (f.u === '×' ? ' × ton poids' : ' ' + f.u) : ''}`; };
function pFeats() {
  const all = C.featsAll(D, S, exo), nb = Object.values(all).filter((x) => x.ok).length;
  const line = (f) => { const x = all[f.id]; return `<button class="q ${x.ok ? 'ok' : ''}" data-a="title" data-x="${f.id}" ${x.ok ? '' : 'disabled'}><span class="k">${I.check}</span><span class="g"><b>${f.n}</b>${S.profile.title === f.id ? ' <span class="mut sm">(porté)</span>' : ''}<span class="sm mut">${f.d}</span>${x.ok || f.goal <= 1 && !f.u ? '' : `<span class="sm">${valTxt(f, x.v)}</span><span class="bar"><i style="--w:${(x.v / f.goal) * 100}%"></i></span>`}</span></button>`; };
  return `${win(`<div class="row"><h2 class="g">Succès</h2><span class="mut">${nb} / ${C.FEATS.length}</span></div>${Object.entries(C.FEAT_CATS).map(([k, n]) => { const L = C.FEATS.filter((f) => f.c === k); return `<details class="cat" data-k="${k}" ${ui.cat === k ? 'open' : ''}><summary><span class="g">${n}</span><span class="mut">${L.filter((f) => all[f.id].ok).length} / ${L.length}</span></summary>${L.map(line).join('')}</details>`; }).join('')}`)}`;
}
function aFights() {
  const m = C.monthKey(Date.now()), sh = C.shadow(D, S, exo);
  return `${bossCard(C.weekKey(Date.now()))}${win(`<div class="duel"><div>${fig(myFig(), 'Toi')}</div><div class="om">${fig(myFig(), 'Ton ombre')}</div></div><h2>${sh.ready ? (sh.w > sh.l ? 'Tu domines ton ombre' : sh.w < sh.l ? 'Ton ombre prend le dessus' : 'Égalité avec ton ombre') : 'Ton ombre se prépare'}</h2>${sh.ready ? `<div class="vs"><span class="a">Toi</span><span class="m"></span><span class="z">Ombre</span>${sh.rounds.map((x) => { const f = (v) => (x.pct ? fr(v, 1) + ' %' : big(v)); return `<span class="a ${x.a > x.b ? 'w' : ''}">${f(x.a)}</span><span class="m">${x.n}</span><span class="z">${f(x.b)}</span>`; }).join('')}</div>` : '<p class="mut">Entraîne-toi 30 jours et tu affronteras la version de toi d\'il y a un mois.</p>'}`)}
  ${m < C.RAIDS_DES ? raidCard(m) : raidList(m)}`;
}
const cards = () => S.friends.map((f) => C.cleanCard(f.card)).filter(Boolean);
/** Raid gagné ? On regarde aussi le mois précédent : le dernier coup d'un ami peut arriver après le 1er. Renvoie le mois gagné. */
function checkRaid() { const now = C.monthKey(Date.now()); for (const m of [now, C.prevMonth(now)]) { const r = S.raid[m]; if (!r || r.won) continue; const x = C.raidOf(D, S, cards(), m); if (x.won) { r.won = Date.now(); r.n = x.n; save(); return m; } } return ''; }
function raidCard(m) {
  const b = C.BOSSES[(C.bossOf(m) + 2) % 4], x = C.raidOf(D, S, cards(), m), me = x.mine, won = S.raid[m]?.won, seul = x.n < C.REG.equipe, pc = (v) => fr(v * 100) + ' %';
  const lignes = x.L.map((p) => `<div class="row"><span class="g">${esc(p.n)}<br><span class="sm mut">${p.on ? `${pc(p.d / p.share)} de ${p.me ? 'ta' : 'sa'} part` : `En attente, encore ${big(p.min - p.d)}`}</span></span><b>${big(p.d)}</b></div>`).join('');
  return bossWin(b, won ? 0 : x.hp ? x.left : 1, x.hp || 1, { label: `${badge(C.rankAt(D, m))} Raid`, pv: won ? `Vaincu ensemble, +${fr(C.raidXp(D, m, S.raid[m].n))} XP` : seul ? `${x.n} / ${C.REG.equipe} joueurs actifs` : `${big(x.left)} / ${big(x.hp)} PV, ${x.n} joueurs actifs`, plus: `<div class="row"><span class="g">Faiblesse</span><b>${C.WEAK[C.weakOf(Date.now())]}</b></div>${lignes}${me ? '' : '<button class="bt p" data-a="joinraid">M\'inscrire au raid</button>'}<details><summary class="lk">Règles du raid</summary><ul class="mut sm" style="margin-top:8px"><li>Il faut au moins ${C.REG.equipe} joueurs actifs.</li><li>Chacun a sa part de vie à enlever, adaptée à son niveau.</li><li>La faiblesse change chaque lundi : dégâts × ${fr(C.REG.faible, 1)}.</li><li>Plus tu enlèves de vie, plus tu gagnes d'XP.</li></ul></details>` });
}
let monde = []; // cartes des autres joueurs de raids
const tous = () => { const M = new Map(); for (const c of [...monde, ...cards()]) if (c.i !== S.profile.pid) M.set(c.i, c); return [...M.values()]; };
const raidPic = (m, r) => C.BOSSES[C.raidBoss(m, r, C.raidSet(m, C.rankAt(D, m)))];
function raidMini(m, r) {
  const x = C.raidView(D, S, tous(), m, r), won = x.me?.won, max = x.max;
  return `<button class="raidbt" data-a="go" data-x="raid/${r}">${bossWin(raidPic(m, r), x.left, x.hp, { small: true, label: `${badge(r)} Raid`, pv: won ? 'Terminé' : x.L.length ? `${x.L.length} / ${max} joueurs` : `${x.min} à ${max} joueurs` })}</button>`;
}
function raidBig(m, r) {
  const x = C.raidView(D, S, tous(), m, r), me = x.me, won = me?.won, cur = C.raidNow(D, S), gain = won ? D.rwins.find((w) => w.m === m && w.r === r)?.xp || 0 : 0;
  return bossWin(raidPic(m, r), x.left, x.hp, { label: `${badge(r)} Raid`, pv: won ? 'Vaincu' : `${big(x.left)} / ${big(x.hp)} PV`, plus: `${won ? '' : `<div class="row"><span class="g">Faiblesse</span><b>${C.WEAK[C.weakOf(Date.now())]}</b></div>`}<div class="row"><span class="g">Joueurs</span><b>${x.L.length ? `${x.L.length} / ${x.max}` : `${x.min} à ${x.max}`}</b></div>${x.L.map((p) => `<div class="row"><span class="g">${p.me ? '<b>Toi</b>' : esc(p.n)}</span>${p.d ? `<b>${big(p.d)}</b>` : '<span class="mut">En attente</span>'}</div>`).join('')}<div class="row"><span class="g">Récompense</span><b>${won ? '+' + fr(gain) : fr(x.xp)} XP</b></div>${me ? (won ? '' : `<button class="lk red" data-a="askquit" data-x="${r}">Quitter</button>`) : `<button class="bt p" data-a="askraid" data-x="${r}" ${cur ? 'disabled' : ''}>Participer</button>${cur ? '<p class="mut sm">Un seul raid à la fois.</p>' : ''}`}` });
}
/** Mes trois raids, plus ceux où d'autres joueurs attendent du renfort. */
function raidList(m) {
  const cur = C.raidNow(D, S)?.r, fait = (r) => (S.raids[m]?.[r]?.won ? 1 : 0), L = [...new Set([...C.raidSet(m, C.rankAt(D, m)), ...tous().flatMap((y) => (y.p || []).filter((q) => q[0] === m).map((q) => q[1])).filter((r) => C.raidView(D, S, tous(), m, r).L.length), ...Object.entries(S.raids[m] || {}).filter(([, e]) => !e.out).map(([r]) => +r)])].sort((a, b) => fait(a) - fait(b) || a - b);
  return `${cur === undefined ? '' : raidBig(m, cur)}${L.filter((r) => r !== cur).map((r) => raidMini(m, r)).join('')}`;
}
function vRaid(x) { const m = C.monthKey(Date.now()), r = +x; if (!/^[0-7]$/.test(x) || m < C.RAIDS_DES) return missing('arene'); return `${top('Raid rang ' + C.RANKS[r], '', 'arene')}${raidBig(m, r)}`; }
/** Raids gagnés depuis la dernière fois, et passage au groupe suivant si le mien est complet ou déjà vainqueur sans moi. */
function checkRaids() {
  const now = C.monthKey(Date.now()), wins = []; let chg = 0;
  for (const m of [now, C.prevMonth(now)]) for (const [k, e] of Object.entries(S.raids[m] || {})) { if (e.won || e.out) continue; const x = C.raidView(D, S, tous(), m, +k); if (x.won) { e.won = Date.now(); e.n = x.n; wins.push({ m, r: +k }); } else if (x.bouge && m === now) { e.g = x.libre; e.in = Date.now(); chg = 1; } }
  if (wins.length || chg) save(); return wins;
}
const raidTxt = (w) => `Raid rang ${C.RANKS[w.r]} gagné, +${fr(D.rwins.find((x) => x.m === w.m && x.r === w.r)?.xp || 0)} XP`;
/** Inscription. solo : rien n'est publié, il faut avoir au moins le rang du raid. */
async function joinRaid(r, solo) {
  const m = C.monthKey(Date.now()); if (C.raidNow(D, S) || S.raids[m]?.[r]?.won) return;
  if (!solo) { try { await Sync.enroll(); } catch (e) { return toast(e.message, 1); } await monter().catch(() => {}); }
  if (C.raidNow(D, S)) return; const x = C.raidView(D, S, tous(), m, r), now = Date.now(); (S.raids[m] ||= {})[r] = { in: now, f: C.raidStart(S, now), s: x.part, g: x.libre, ...(solo ? { solo: 1 } : {}) };
  save(); const w = checkRaids(); closeLayer(); ui.arena = 'combats'; render(); toast(w.length ? raidTxt(w[0]) : 'Tu participes au raid'); if (!solo) backup();
}
async function monter() { monde = await Sync.players(); DB.set('monde', monde); }
function aFriends() {
  const me = C.publicCard(S, D), L = [{ c: me, me: 1 }, ...S.friends.map((f) => ({ c: C.cleanCard(f.card), f })).filter((x) => x.c)].sort((a, b) => b.c.s.reduce((x, y) => x + y) - a.c.s.reduce((x, y) => x + y));
  return `${win(`<div class="row"><h2 class="g">Classement</h2>${S.friends.length ? '<button class="lk" data-a="refresh">Actualiser</button>' : ''}</div>${L.map(({ c, me: m, f }, i) => `<div class="lb ${m ? 'me' : ''}"><span class="pos">${i + 1}</span><span class="av">${fig(figId(c), '', 'loading="lazy"')}</span><${m ? 'span' : `button data-a="friend" data-x="${esc(f.code)}" style="text-align:left"`} class="g"><b>${esc(c.n)}</b> ${badge(c.r)}<br><span class="sm mut">${c.t ? titleOf(c.t) + ', ' : ''}niv. ${c.l}${f?.code.startsWith('S.') ? `, figé le ${date(c.at, { day: 'numeric', month: 'short' })}` : ''}</span></${m ? 'span' : 'button'}><span class="num">${c.s.reduce((x, y) => x + y)}</span></div>`).join('')}<details><summary class="lk">Comment sont comptés les points ?</summary><p class="mut sm" style="margin-top:8px">Sur 1000 : ta meilleure discipline (400), progression sur 28 jours (300), régularité (300). Un débutant assidu peut donc battre un ancien qui stagne.</p></details>`)}
  <button class="bt p" data-a="addfriend">Ajouter un ami</button><button class="bt" data-a="mycode">Partager mon code</button><p class="mut sm">Tes amis voient seulement ton pseudo, ton personnage, ton rang, ton titre, ta série et tes points. Jamais ton poids ni tes séances.</p>`;
}

// ---------- Profil ----------
function vProfile() {
  const p = S.profile, st = Sync.status();
  return `${top('Profil', '', ui.from || 'qg')}
  ${standalone() ? '' : win(installHelp())}
  ${win(`<div class="row"><h2 class="g">Sauvegarde automatique</h2>${I.cloud}</div>${!st.on ? '<p class="mut">Après chaque séance, une copie chiffrée part toute seule sur ton compte GitHub. Une seule clé suffit pour tout retrouver.</p><button class="bt p" data-a="syncform">Activer</button>' : `${st.err ? `<p class="red">${esc(st.err)}</p>` : `<p>${st.last ? `<b>Tout est sauvegardé.</b><br><span class="mut sm">Dernière copie : ${date(st.last)} à ${new Date(st.last).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}</span>` : 'Première copie en attente.'}</p>`}${st.auth ? '<button class="bt p" data-a="syncform">Mettre un nouveau jeton</button>' : st.bad ? '<button class="bt p" data-a="restore">Entrer ma nouvelle clé de secours</button>' : ''}<button class="bt" data-a="backup">${st.err ? 'Réessayer' : 'Sauvegarder maintenant'}</button>${st.bad ? '' : `<button class="bt ${st.kept || st.auth ? '' : 'p'}" data-a="mykey">${st.kept ? 'Ma clé de secours' : 'Enregistrer ma clé de secours'}</button>`}<button class="lk" data-a="askoff">Désactiver sur ce téléphone</button>`}<div class="two"><button class="bt s" style="width:100%" data-a="export">Exporter un fichier</button><button class="bt s" style="width:100%" data-a="import">Importer</button></div><button class="lk" data-a="snaps">Revenir à une copie des derniers jours</button>`)}
  ${win(`<h2>Mon profil</h2>${profileForm(p)}`)}
  ${zones()}
  ${win(`<h2>Repartir de zéro</h2><p class="mut">Efface tes séances, records, XP et rang, dans l'app et dans la sauvegarde. Ton profil, ton programme et tes amis restent.</p><button class="bt" data-a="askreset">Remettre mes stats à zéro</button><button class="lk red" data-a="askwipe">Tout effacer de ce téléphone</button>`)}
  ${win(`<h2>Un bug, une idée ?</h2><p class="mut">Ouvre une fiche GitHub déjà remplie avec ton écran et ton téléphone. Elle est publique : n'y mets rien de personnel.</p><button class="bt" data-a="bug">Signaler un bug</button><button class="lk" data-a="idea">Proposer une idée</button>`)}
  <p class="mut sm">Version ${VERSION}</p>`;
}
function zones() { const m = C.maxHr(S.profile, Date.now()); return m ? win(`<h2>Zones cardio</h2>${C.ZONES.map((z, i) => `<div class="row"><span class="g">${z}</span><b>${Math.round(m * (0.5 + i / 10))} à ${Math.round(m * (0.6 + i / 10))}</b></div>`).join('')}<p class="mut sm">Estimation à partir d'un pouls maximal de ${m} battements par minute${S.profile.hrmax ? '' : ' (calculé avec ton âge, indique ta vraie valeur si tu la connais)'}.</p>`) : ''; }
/** Boutons à choix unique : un seul enfoncé dans le groupe. */
const press = (el) => [...el.parentElement.children].forEach((b) => { b.classList.toggle('on', b === el); b.setAttribute('aria-pressed', b === el); });
const debuts = (p, first) => [1, 2].map((b) => { const on = (p.start || (first ? 1 : 0)) === b, n = b === 1 ? 'Mince' : 'En surpoids'; return `<button type="button" data-a="debut" data-x="${b}" class="${on ? 'on' : ''}" aria-pressed="${on}">${fig(figId({ k: p.kind, r: 0, b }))}<span>${n}</span></button>`; }).join('');
const profileForm = (p, first) => `<form data-f="${first ? 'onboard' : 'profile'}"><label>Pseudo<input name="name" maxlength="20" required placeholder="Visible par tes amis" value="${esc(p.name)}" autocomplete="nickname"></label>
  <div><b>Personnage</b><div class="choose" style="margin-top:6px">${['m', 'f'].map((k) => `<button type="button" data-a="kind" data-x="${k}" class="${p.kind === k ? 'on' : ''}" aria-pressed="${p.kind === k}">${fig(first ? figId({ k, r: 5 }) : myFig(S.game.rank, D.plus, k), `Personnage ${k === 'm' ? 'masculin' : 'féminin'}`)}</button>`).join('')}</div></div>
  <div><b>Silhouette de départ</b><div class="choose deb" style="margin-top:6px">${debuts(p, first)}</div><p class="mut sm" style="margin-top:6px">Elle change avec tes rangs et tes niveaux. Les deux chemins se rejoignent au rang C.</p></div>
  <div class="two"><label>Poids (kg)<input name="bw" inputmode="decimal" required value="${first ? '' : fr(D.bwNow, 2)}" placeholder="75"></label><label>Séances / semaine<select name="target">${[1, 2, 3, 4, 5, 6, 7].map((n) => `<option ${p.target === n ? 'selected' : ''}>${n}</option>`).join('')}</select></label></div>
  ${first ? '' : `<div class="two"><label>Année de naissance<input name="birth" inputmode="numeric" value="${p.birth || ''}" placeholder="Facultatif"></label><label>Pouls max (bpm)<input name="hrmax" inputmode="numeric" value="${p.hrmax || ''}" placeholder="Facultatif"></label></div><div class="two"><label>Repos (sec)<input name="rest" inputmode="numeric" value="${p.rest}"></label><label>Sexe<select name="scale"><option value="m">Homme</option><option value="f" ${p.scale === 'f' ? 'selected' : ''}>Femme</option></select></label></div>`}<button class="bt p">${first ? 'Commencer au rang E' : 'Enregistrer le profil'}</button></form>`;
const installHelp = () => `<h2>Installe l'app d'abord</h2>${isIOS ? '<p>Dans Safari, touche <b>Partager</b>, puis <b>Sur l\'écran d\'accueil</b>. Ouvre ensuite AppSport depuis son icône : sur iPhone, l\'app installée et le navigateur ont chacun leurs données.</p>' : installEvt ? '<button class="bt p" data-a="install">Installer AppSport</button>' : '<p>Dans Chrome, ouvre le menu <b>⋮</b>, puis <b>Ajouter à l\'écran d\'accueil</b>.</p>'}`;
const vWelcome = () => `<div class="hero-sm" style="--ac:${C.RANK_COLOR[5]}">${['e1', 'c', 's', 'sss'].map((n) => `<div>${fig('m-' + n)}</div>`).join('')}</div><h1>Commence au rang E. Deviens une légende.</h1><p class="mut">Chaque série te rapporte de l'XP, blesse le boss de la semaine et fait évoluer ton personnage.</p>${standalone() ? '' : win(installHelp())}${win(`<h2>Ton personnage</h2>${profileForm(S.profile, 1)}`)}<button class="lk" data-a="restore">J'ai déjà une sauvegarde</button><button class="lk" data-a="import">Importer un fichier</button>`;

// ---------- Rendu ----------
const ROUTES = { qg: vHome, seances: vSessions, seance: vActive, detail: vDetail, sortie: vOuting, programmes: vPrograms, planning: vPlan, modele: vRoutine, exercices: vLib, progres: vProgress, arene: vArena, raid: vRaid, profil: vProfile };
function render() {
  const [r, ...x] = location.hash.replace(/^#\/?/, '').split('/'), name = !S.profile.on ? 'bienvenue' : ROUTES[r] ? r : 'qg', key = name + x.join('/'), same = key === lastRoute, y = scrollY; lastRoute = key;
  if (name !== 'exercices') pick = null;
  stopAura(); $('#app').innerHTML = name === 'bienvenue' ? vWelcome() : ROUTES[name](decodeURIComponent(x.join('/')));
  document.body.classList.toggle('nonav', ['bienvenue', 'seance'].includes(name));
  const tab = { qg: 'qg', profil: 'qg', progres: 'progres', arene: 'arene', raid: 'arene' }[name] || 'seances', N = (k, i, t) => `<button data-a="go" data-x="${k}" class="${tab === k ? 'on' : ''}" ${tab === k ? 'aria-current="page"' : ''}>${i}${t}</button>`;
  $('#nav').innerHTML = `<div>${N('qg', I.home, 'QG')}${N('seances', I.list, 'Séances')}<button class="go" data-a="new" aria-label="Nouvelle activité">${I.plus}</button>${N('progres', I.chart, 'Progrès')}${N('arene', I.arena, 'Arène')}</div>`;
  if (name === 'qg') { aura($('#aura'), C.RANK_COLOR[S.game.rank], (S.game.rank + (D.plus ? 0.8 : 0)) / 7); $('.splash').insertAdjacentHTML('beforeend', `<button class="ic" style="position:absolute;z-index:6;right:8px;top:6px;background:rgba(11,8,32,.55)" data-a="go" data-x="profil" aria-label="Profil et réglages">${I.gear}</button>`); }
  if (name === 'arene' && !same) { const l = $('#lad'), h = $('#here'); if (h) l.scrollLeft = h.offsetLeft - (l.clientWidth - h.clientWidth) / 2; }
  scrollTo(0, same ? y : 0); wake(name === 'seance');
}
let lock; async function wake(on) { try { if (on && !lock) { lock = await navigator.wakeLock?.request('screen'); lock?.addEventListener('release', () => (lock = null)); } else if (!on && lock) await lock.release(); } catch { /* économie d'énergie active */ } }

// ---------- Minuteur de repos ----------
let rest = null, ac = null, beep = [];
function startRest(sec) {
  rest = { end: Date.now() + sec * 1000 }; beepAt(sec); drawRest();
}
function beepAt(sec) { beep.forEach((o) => { try { o.stop(); } catch { /* déjà fini */ } }); beep = []; try { ac ||= new (window.AudioContext || window.webkitAudioContext)(); ac.resume(); for (const [i, f] of [660, 660, 990].entries()) { const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + sec + i * 0.22; o.frequency.value = f; g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(0.25, t + 0.02); g.gain.linearRampToValueAtTime(0.0001, t + 0.18); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + 0.2); beep.push(o); } } catch { /* pas de son */ } }
function stopRest() { rest = null; beep.forEach((o) => { try { o.stop(); o.disconnect(); } catch { /* déjà fini */ } }); beep = []; drawRest(); }
function drawRest() {
  const el = $('#rest'); document.body.classList.toggle('resting', !!rest); if (!rest) { el.innerHTML = ''; return; }
  const l = Math.ceil((rest.end - Date.now()) / 1000);
  if (l <= 0 && !rest.rang) { rest.rang = 1; navigator.vibrate?.([200, 80, 200]); }
  if (l < -20) { rest = null; return drawRest(); }
  if (!el.firstChild) el.innerHTML = '<div class="rs"><span class="num" role="timer"></span><button data-a="rest" data-x="-15">-15</button><button data-a="rest" data-x="15">+15</button><button data-a="rest" data-x="stop">Passer</button></div>';
  $('#rest .num').textContent = l > 0 ? mmss(l) : 'Go !'; $('#rest .rs').classList.toggle('end', l <= 0);
}
setInterval(() => { if (rest) drawRest(); const c = $('#clock'); if (c && S.active && !S.active.edit) { const t = (Date.now() - S.active.start) / 1000; c.textContent = t > 36000 ? '' : mmss(t); } }, 500);

// ---------- Fin d'effort : résultats, niveau, examen ----------
function settle(item, before) {
  const D0 = before.D; let exam = null;
  if (S.game.trial && C.examOpen(S, D0) && C.dayKey(item.start || item.date) >= C.dayKey(S.game.trial)) { exam = C.examCheck(D0, item, exo, S.profile); if (!exam.ok && inside(item.id).some((q) => C.examCheck(D0, q, exo, S.profile).ok)) exam.ok = true; if (exam.ok) { S.game.rank++; S.game.exams.push({ r: S.game.rank, t: Date.now() }); S.game.trial = null; } }
  rebuild(); const qs = tickQuests(), raid = checkRaid(), raids = checkRaids(); rebuild();
  const mine = new Set(inside(item.id).map((q) => q.id)), feats = C.featsOf(D, S, exo).filter((f) => !S.game.seen.includes(f)); S.game.seen.push(...feats); save(); DB.snapshot(S); render();
  const info = D.sess[item.id] || D.card[item.id], prs = D.prs.filter((p) => (p.sid || p.cid) === item.id || mine.has(p.cid)), m = C.weekKey(Date.now()), killed = !D0.bossWins.includes(m) && D.bossWins.includes(m), up = exam?.ok, r = S.game.rank;
  $('#toast').className = ''; $('#layer').innerHTML = `<div class="scene" style="--c:${C.RANK_COLOR[r]}" role="dialog" aria-modal="true"><canvas id="aura2"></canvas><b class="L ${C.RANKS[r].length > 2 ? 'n3' : ''}" aria-hidden="true">${C.RANKS[r]}</b>${fig(myFig())}<div class="txt"><h1>${up ? `Rang ${C.RANKS[r]} atteint` : D.plus && !D0.plus ? 'Ton corps évolue' : D.level > D0.level ? `Niveau ${D.level}` : prs.length ? 'Record battu' : item.sport ? 'Sortie enregistrée' : 'Séance terminée'}</h1>
  <div class="st"><div><b class="num">+${fr(info.xp)}</b><span>XP</span></div><div><b class="num">${big(info.dmg)}</b><span>dégâts</span></div><div><b class="num">${prs.length}</b><span>record${prs.length > 1 ? 's' : ''}</span></div></div>${D.power > D0.power ? `<div class="row puis"><span class="g">Puissance</span><span class="mut">${D0.power}</span><b class="num" style="color:var(--c)">${D.power}</b></div>` : ''}
  <div style="max-height:24dvh;overflow:auto;display:grid;gap:6px">${D.plus && !D0.plus && !up ? `<p>Niveau ${D.level} : tu passes à la forme suivante du rang ${C.RANKS[r]}.</p>` : ''}${prs.map((p) => `<p><b>${p.id ? esc(exName(p.id)) : C.SPORTS[p.sport].n}</b> : ${p.id ? (exo(p.id).t ? fr(p.v) + ' s' : `${fr(p.v, 1)} kg estimés`) : `${fr(p.km, 2)} km`}</p>`).join('')}${killed ? `<p>${C.BOSSES[C.bossOf(m)].n} est vaincu, +${fr(C.bossXp(D, m))} XP</p>` : ''}${raid ? `<p>Raid gagné, +${fr(C.raidXp(D, raid, S.raid[raid].n))} XP</p>` : ''}${raids.map((w) => `<p><b>${raidTxt(w)}</b></p>`).join('')}${qs.map((q) => `<p>Quête accomplie : ${esc(q.n)}</p>`).join('')}${feats.slice(0, 8).map((f) => `<p>Succès débloqué : <b>${titleOf(f)}</b></p>`).join('')}${feats.length > 8 ? `<p>Et ${feats.length - 8} autres succès, à voir dans Progrès.</p>` : ''}${exam && !exam.ok ? `<p class="mut">Examen pas encore validé : ${exam.cardio ? 'il fallait 90 % de ton meilleur score' : `${exam.sets} séries sur 10, ${exam.strong} exercice${exam.strong > 1 ? 's' : ''} sur 2 à 90 %`}. Tu peux réessayer à la prochaine séance.</p>` : ''}</div><button class="bt p" data-a="close">Continuer</button></div></div>`;
  document.body.classList.add('lock'); aura($('#aura2'), C.RANK_COLOR[r], 1); navigator.vibrate?.(up ? [100, 60, 100, 60, 300] : 80); $('#layer .bt').focus({ preventScroll: true });
}
const slot = (id, o = {}) => { const ex = exo(id), last = lastSets(id), sg = C.suggest(last, ex, o.lo, o.hi); return { id, lo: o.lo, hi: o.hi, sets: Array.from({ length: o.sets || last?.length || 3 }, () => ({ k: sg?.k || 0, r: 0, w: 0, done: false })) }; };
async function share(text, url) { try { if (navigator.share) return await navigator.share(url ? { text, url } : { text }); } catch (e) { if (e.name === 'AbortError') return; } copy(url ? `${text}\n${url}` : text); }
async function copy(t) { try { await navigator.clipboard.writeText(t); toast('Copié'); } catch { sheet('À copier', `<textarea readonly rows="6">${esc(t)}</textarea>`); } }
const plat = () => `${isIOS ? 'iPhone / iPad' : /Android/.test(navigator.userAgent) ? 'Android' : 'Ordinateur'}, ${innerWidth}×${innerHeight}, ${standalone() ? 'app installée' : 'navigateur'}, ${(navigator.userAgent.match(/(OS \d+[_\d]*|Android \d+|Chrome\/\d+|Version\/\d+)/g) || []).join(' ')}`;
function download(name, text) { const f = new File([text], name, { type: 'application/json' }); if (isIOS && navigator.canShare?.({ files: [f] })) return navigator.share({ files: [f] }).catch(() => {}); const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000); }
function adopt(raw, how) { const n = DB.normalize(raw); if (!n) return toast('Ce fichier n\'est pas une sauvegarde AppSport.', 1); if (how === 'merge') { const now = Date.now(); for (const k of ['sessions', 'cardio', 'routines', 'custom', 'measures', 'friends']) for (const o of n[k]) if ((k === 'measures' ? 'm' + o.date : k === 'friends' ? 'f' + o.card.i : o.id) in S.del) o.u = now + 1; n.del = {}; n.zero = S.zero; } S = how === 'merge' ? { ...DB.merge(S, n), active: S.active } : n; if (how === 'back') S.zero = Date.now(); S.profile.on = true; save(); render(); toast('Données récupérées'); }

// ---------- Actions (attribut data-a) ----------
const A = {
  go: (x) => { closeLayer(); if (location.hash === '#/' + x) render(); else go(x); }, close: () => { closeLayer(); if (lastRoute === 'qg') render(); },
  new: () => sheet('Nouvelle activité', `${S.active ? '<button class="bt p" data-a="go" data-x="seance">Reprendre la séance en cours</button>' : '<button class="bt p" data-a="start" data-x="">Séance libre</button>'}${S.active ? '' : S.routines.map((r) => `<button class="bt" data-a="start" data-x="${esc(r.id)}">${esc(r.n)}</button>`).join('')}<h3>Noter une sortie</h3><div class="two">${Object.entries(C.SPORTS).map(([k, s]) => `<button class="bt s" style="width:100%" data-a="cardio" data-x="${k}">${s.n}</button>`).join('')}</div>`),
  start: (x) => { if (S.active) { toast('Une séance est déjà en cours.'); return A.go('seance'); } const r = routine(x); S.active = { id: uid(), start: Date.now(), name: r?.n || 'Séance libre', ex: (r?.ex || []).filter((e) => exo(e.id)).map((e) => slot(e.id, e)), cardio: (r?.cardio || []).map((q) => ({ ...q, id: uid(), p: q.p ? 99 : 0, done: false })) }; save(false); A.go('seance'); },
  redo: (x) => { if (S.active) return A.start(''); const s = S.sessions.find((q) => q.id === x); S.active = { id: uid(), start: Date.now(), name: s.name, ex: s.ex.filter((e) => exo(e.id)).map((e) => slot(e.id, { sets: e.sets.length, lo: e.lo, hi: e.hi })), cardio: inside(x).map(({ sport, km, min, p }) => ({ id: uid(), sport, km, min, p, done: false })) }; save(false); go('seance'); },
  editsess: (x) => { if (S.active) return toast('Termine d\'abord la séance en cours.', 1); S.active = { ...structuredClone(S.sessions.find((q) => q.id === x)), cardio: inside(x).map((q) => ({ ...q, done: true })), edit: true }; save(false); go('seance'); }, canceledit: () => { const id = S.active.id; S.active = null; save(false); location.replace('#/detail/' + id); },
  check: (x) => { const [i, j] = x.split(',').map(Number), e = S.active.ex[i], s = e.sets[j], ex = exo(e.id); if (s.done) { s.done = false; save(false); return render(); } const sg = C.suggest(lastSets(e.id, S.active.id), ex, e.lo, e.hi); if (!s.r) s.r = sg?.r || e.lo || 0; if (!s.r) { toast(`Indique ${ex.t ? 'les secondes' : 'le nombre de répétitions'}.`, 1); return document.querySelector(`[data-x="${i},${j},r"]`)?.focus(); } if (!s.k && !ex.b && !ex.t && !s.zero) { s.zero = true; s.r = s.r; save(false); toast('Charge à 0 kg : ajoute le poids, ou valide encore pour confirmer.'); return document.querySelector(`[data-x="${i},${j},k"]`)?.focus(); } s.done = true; s.at = Date.now(); const n = e.sets[j + 1]; if (n && !n.done) { if (!n.k) n.k = s.k; } navigator.vibrate?.(30); save(false); if (!S.active.edit) startRest(S.profile.rest); render(); },
  addset: (x) => { const e = S.active.ex[x], l = e.sets.at(-1); e.sets.push({ k: l?.k || 0, r: 0, w: 0, done: false }); save(false); render(); }, rmset: (x) => { S.active.ex[x].sets.pop(); save(false); render(); },
  exmenu: (x) => { const i = +x, n = S.active.ex.length; sheet(exName(S.active.ex[i].id), `${i ? `<button class="bt" data-a="mvex" data-x="${i},-1">Monter</button>` : ''}${i < n - 1 ? `<button class="bt" data-a="mvex" data-x="${i},1">Descendre</button>` : ''}<button class="bt red" data-a="rmex" data-x="${i}">Retirer de la séance</button>`); },
  mvex: (x) => { const [i, d] = x.split(',').map(Number), a = S.active.ex; [a[i], a[i + d]] = [a[i + d], a[i]]; save(false); closeLayer(); render(); }, rmex: (x) => { S.active.ex.splice(+x, 1); for (const q of S.active.cardio || []) if (q.p > +x && q.p < 99) q.p--; save(false); closeLayer(); render(); },
  addex: () => { pick = { to: 'active', back: 'seance' }; go('exercices'); }, radd: (x) => { pick = { to: x, back: 'modele/' + x }; go('exercices'); }, lib: () => { pick = null; go('exercices'); },
  pick: (x) => { if (!pick) return; const b = pick.back, r = pick.to === 'active' ? null : routine(pick.to), t = exo(x).t; closeLayer(); if (r) { r.ex.push(t ? { id: x, sets: 3, lo: 30, hi: 60 } : { id: x, sets: 3, lo: 8, hi: 12 }); touch(r); save(); } else if (S.active) { S.active.ex.push(slot(x)); save(false); } pick = null; toast(exName(x) + ' ajouté'); go(b); },
  askbout: (x) => sheet('Ajouter de l\'endurance', `<p class="mut">${x === 'active' ? 'Elle comptera dans cette séance.' : 'Elle sera proposée à chaque séance de ce modèle.'}</p><div class="two">${Object.entries(C.SPORTS).map(([k, s]) => `<button class="bt s" style="width:100%" data-a="addbout" data-x="${esc(x)},${k}">${s.n}</button>`).join('')}</div>`),
  addbout: (x) => { const [to, sport] = x.split(','), q = { sport, km: 0, min: 0, p: 0 }; closeLayer(); if (to !== 'active') { const r = touch(routine(to)); (r.cardio ||= []).push(q); save(); return render(); } const a = S.active, late = a.ex.some((e) => C.doneSets(e).length); q.id = uid(); q.p = late ? a.ex.length : 0; (a.cardio ||= []).push(q); save(false); render(); toast(`${C.SPORTS[sport].n} ajoutée ${late || !a.ex.length ? 'à la suite' : 'au début'}`.replace(/^(Vélo|Rameur|Autre) ajoutée/, '$1 ajouté')); if (!late) scrollTo(0, 0); },
  boutok: (x) => { const q = S.active.cardio[x]; if (q.done) q.done = false; else { try { checkBout(q); } catch (e) { return toast(e.message, 1); } q.done = true; q.at = Date.now(); navigator.vibrate?.(30); } save(false); render(); },
  boutmenu: (x) => { const q = S.active.cardio[x], p = Math.min(q.p, S.active.ex.length); sheet(C.SPORTS[q.sport].n, `${p ? `<button class="bt" data-a="mvbout" data-x="${x},${p - 1}">Monter</button>` : ''}${p < S.active.ex.length ? `<button class="bt" data-a="mvbout" data-x="${x},${p + 1}">Descendre</button>` : ''}<button class="bt red" data-a="rmbout" data-x="${x}">Retirer de la séance</button>`); },
  mvbout: (x) => { const [j, p] = x.split(',').map(Number); S.active.cardio[j].p = p; save(false); closeLayer(); render(); }, rmbout: (x) => { S.active.cardio.splice(+x, 1); save(false); closeLayer(); render(); },
  rboutdel: (x) => { const [id, j] = x.split(','), r = touch(routine(id)); r.cardio.splice(+j, 1); save(); render(); }, ranghelp: () => rangSheet(), topuis: () => { ui.arena = 'rang'; go('arene'); }, toprofil: () => { ui.from = location.hash.slice(2) || 'qg'; go('profil'); },
  finishforce: () => A.finish(1), finish: (sure) => {
    const a = S.active, cs = a.cardio || [], open = a.ex.reduce((n, e) => n + e.sets.filter((s) => !s.done && s.r > 0).length, 0);
    if (open && sure !== 1) return ask('Séries non validées', `${open} série${open > 1 ? 's' : ''} remplie${open > 1 ? 's' : ''} sans être cochée${open > 1 ? 's' : ''}. Elles ne seront pas comptées.`, 'Terminer quand même', 'finishforce');
    const loose = cs.filter((q) => !q.done && q.min > 0).length; if (loose && !open && sure !== 1) return ask('Endurance non validée', 'Tu as rempli une distance ou une durée sans la valider. Elle ne sera pas comptée.', 'Terminer quand même', 'finishforce');
    closeLayer(); const day0 = new Date(a.start).setHours(0, 0, 0, 0), t0 = a.edit ? a.start : Math.max(day0, Math.min(a.start, ...cs.filter((q) => q.done && q.at).map((q) => q.at - q.min * 6e4))); // échauffement noté après coup : la séance a commencé avant
    const s = { id: a.id, start: t0, name: a.name && !(a.name === 'Séance libre' && !n0(a) && cs.length) ? a.name : cs.length ? C.SPORTS[cs.find((q) => q.done)?.sport || cs[0].sport].n : 'Séance', bw: a.bw || D.bwNow, ex: a.ex.map((e) => ({ id: e.id, lo: e.lo, hi: e.hi, sets: C.doneSets(e).map(({ k, r, w, at }) => ({ k, r, w, at, done: true })) })).filter((e) => e.sets.length) };
    s.end = a.edit ? a.end : Math.max(0, ...s.ex.flatMap((e) => e.sets.map((q) => q.at || 0)), ...cs.map((q) => (q.done && q.at) || 0)) || Date.now(); const keep = cs.filter((q) => q.done).map((q, j) => touch({ id: q.id || uid(), date: s.start + 1 + j, sport: q.sport, km: q.km, min: q.min, hr: q.hr || 0, sid: s.id, p: a.ex.slice(0, q.p).filter((e) => C.doneSets(e).length).length })); stopRest(); S.active = null;
    if (a.edit) { for (const q of inside(a.id)) if (!keep.some((k) => k.id === q.id)) tomb(q.id); S.cardio = [...S.cardio.filter((q) => q.sid !== a.id), ...keep]; S.sessions[S.sessions.findIndex((q) => q.id === a.id)] = touch(s); save(); recheck(s.start); return location.replace('#/detail/' + s.id); }
    const before = { D }; S.sessions.push(s); S.cardio.push(...keep); location.replace('#/qg'); settle(s, before);
  },
  askdrop: () => ask('Abandonner la séance ?', 'Les séries déjà cochées seront perdues.', 'Abandonner', 'drop'), drop: () => { S.active = null; stopRest(); save(false); closeLayer(); location.replace('#/qg'); },
  askdel: (x) => { editing = x; ask('Supprimer ?', 'Tes records et ton XP seront recalculés sans cette activité.', 'Supprimer', 'delitem'); }, delitem: () => { const o = [...S.sessions, ...S.cardio].find((q) => q.id === editing); for (const q of inside(editing)) tomb(q.id); S.sessions = S.sessions.filter((s) => s.id !== editing); S.cardio = S.cardio.filter((s) => s.id !== editing && s.sid !== editing); tomb(editing); save(); recheck(o.start || o.date); closeLayer(); location.replace('#/seances'); },
  morehist: () => { ui.hist = (ui.hist || 15) + 30; render(); }, rpehelp: () => sheet('Effort ressenti', '<p>À quel point la série était dure, de 6 à 10.</p><ul><li><b>10</b> : impossible de faire une rep de plus</li><li><b>9</b> : il t\'en restait 1</li><li><b>8</b> : il t\'en restait 2</li><li><b>7</b> : il t\'en restait 3</li></ul><p class="mut">C\'est facultatif. L\'app s\'en sert pour te proposer la prochaine charge.</p>'),
  newroutine: () => { const r = { id: uid(), n: 'Nouveau modèle', ex: [] }; S.routines.push(r); save(); go('modele/' + r.id); },
  rmove: (x) => { const [id, i, d] = x.split(','), a = routine(id).ex, k = +i, n = k + +d; [a[k], a[n]] = [a[n], a[k]]; touch(routine(id)); save(); render(); }, rdel: (x) => { const [id, i] = x.split(','); touch(routine(id)).ex.splice(+i, 1); save(); render(); },
  askdelr: (x) => { editing = x; ask('Supprimer ce modèle ?', 'Tes séances passées ne changent pas.', 'Supprimer', 'delr'); }, delr: () => { S.routines = S.routines.filter((r) => r.id !== editing); tomb(editing); for (const d in S.plan) S.plan[d] = S.plan[d].filter((q) => q !== editing); save(); closeLayer(); go('seances'); },
  program: (x) => { editing = x; if (Object.values(S.plan).flat().length) return ask('Changer de programme ?', 'Ta semaine actuelle sera remplacée. Tes modèles et ton historique restent.', 'Remplacer', 'doprogram'); A.doprogram(); },
  doprogram: () => { const p = C.PROGRAMS.find((q) => q.id === editing), ids = {}; for (const [k, r] of Object.entries(p.r)) { ids[k] = `${p.id}-${k}`; const n = touch({ id: ids[k], n: r.n, ex: structuredClone(r.ex) }), i = S.routines.findIndex((q) => q.id === ids[k]); if (i < 0) S.routines.push(n); } S.plan = {}; for (const [d, L] of Object.entries(p.plan)) S.plan[d] = L.map((q) => ids[q] || q); S.profile.target = Object.keys(p.plan).length; freshQuests(); save(); closeLayer(); toast(`Programme ${p.n} activé`); go('qg'); },
  cardio: (x, el) => { const c = S.cardio.find((q) => q.id === el?.dataset.id) || {}, d = c.date || Date.now(); sheet(C.SPORTS[x].n, `<form data-f="cardio" data-x="${esc(x)}" data-id="${esc(c.id || '')}">${x === 'other' ? '' : `<label>Distance (${x === 'swim' ? 'mètres' : 'km'})<input name="km" inputmode="decimal" required value="${c.km ? fr(x === 'swim' ? c.km * 1000 : c.km, 2).replace(/\s/g, '') : ''}"></label>`}<b>Durée</b><div class="st"><label class="sm">Heures<input name="h" inputmode="numeric" placeholder="0" value="${c.min >= 60 ? Math.floor(c.min / 60) : ''}"></label><label class="sm">Minutes<input name="m" inputmode="numeric" placeholder="0" value="${c.min ? Math.floor(c.min % 60) : ''}"></label><label class="sm">Secondes<input name="s" inputmode="numeric" placeholder="0" value="${c.min ? Math.round((c.min * 60) % 60) : ''}"></label></div><div class="two"><label>Date<input name="date" type="date" value="${C.dayKey(d)}" max="${today()}" required></label><label>Pouls moyen (bpm)<input name="hr" inputmode="numeric" placeholder="Facultatif" value="${c.hr || ''}"></label></div><button class="bt p">Enregistrer la sortie</button></form>`); },
  exinfo: (x) => exInfo(x), libm: (x) => { ui.bio.m = x; ui.bio.n = 40; render(); }, libmore: () => { ui.bio.n += 60; $('#lib').innerHTML = libList(); }, mlib: (x) => { ui.bio.m = x; pick = null; go('exercices'); },
  newex: () => sheet('Créer un exercice', `<form data-f="newex"><label>Nom<input name="n" required maxlength="50" value="${esc(ui.bio.q)}"></label><label>Muscle principal<select name="m">${Object.entries(C.MUSCLES).map(([k, n]) => `<option value="${k}">${n}</option>`).join('')}</select></label><label>Matériel<select name="q">${Object.entries(EQS).map(([k, n]) => `<option value="${k}">${n}</option>`).join('')}</select></label><label>Je note<select name="t"><option value="">Charge et répétitions</option><option value="1">Une durée en secondes</option></select></label><button class="bt p">Créer l'exercice</button></form>`),
  delex: (x) => { if (S.sessions.some((s) => s.ex.some((e) => e.id === x))) return toast('Cet exercice est utilisé dans ton historique.', 1); S.custom = S.custom.filter((e) => e.id !== x); tomb(x); S.routines.forEach((r) => (r.ex = r.ex.filter((e) => e.id !== x))); save(); closeLayer(); render(); },
  ptab: (x) => { ui.prog = x; render(); }, atab: (x) => { ui.arena = x; lastRoute = ''; render(); if (x !== 'rang') refresh(); }, map: (x) => { ui.map = x; render(); }, muscle: (x) => { ui.muscle = x; render(); }, mes: (x) => { ui.mes = x; render(); }, point: (x, el) => { $('#cap-' + el.dataset.id).textContent = x; },
  cal: (x) => { const [y, m] = ui.cal.split('-').map(Number); ui.cal = C.monthKey(new Date(y, m - 1 + +x, 1, 12)); render(); },
  day: (x) => sheet(date(C.parseDay(x), { weekday: 'long', day: 'numeric', month: 'long' }), [...S.sessions.filter((s) => C.dayKey(s.start) === x).map((s) => ({ s })), ...alone().filter((c) => C.dayKey(c.date) === x).map((c) => ({ c }))].map(histRow).join('')),
  measure: () => sheet('Nouvelle mesure', `<form data-f="measure"><p class="mut">Remplis seulement ce que tu veux suivre.</p>${Object.entries(MES).map(([k, [n, u]]) => `<label>${n} (${u})<input name="${k}" inputmode="decimal"></label>`).join('')}<button class="bt p">Enregistrer la mesure</button></form>`), delmes: (x) => { S.measures = S.measures.filter((m) => m.date !== +x); tomb('m' + x); save(); render(); },
  quest: (x) => { const q = questsToday().q[x]; q.done = !q.done; save(); if (q.done) toast(`Quête accomplie, +${C.questXp(q)} XP`); render(); }, exam: () => { S.game.trial = Date.now(); save(); sheet(`Examen du rang ${C.RANKS[S.game.rank + 1]}`, `<p>${examText()}</p><p class="mut">Inutile de forcer jusqu'à l'échec : 90 % s'atteint aussi avec plusieurs répétitions. L'examen reste ouvert jusqu'à ce que tu le réussisses.</p><button class="bt p" data-a="close">J'ai compris</button>`); render(); },
  title: (x) => { S.profile.title = S.profile.title === x ? '' : x; save(); render(); },
  shareweek: () => { const a = weekStats(0); share(`Ma semaine sur AppSport : ${a.n} jours actifs, ${big(a.dmg)} dégâts, ${a.prs} record${a.prs > 1 ? 's' : ''}. Rang ${C.RANKS[S.game.rank]}, niveau ${D.level}.`); },
  addfriend: () => sheet('Ajouter un ami', '<form data-f="friend"><p>Colle le lien ou le code que ton ami t\'a envoyé.</p><label>Code ami<textarea name="code" rows="3" required autocapitalize="off" autocorrect="off" spellcheck="false"></textarea></label><button class="bt p">Ajouter au classement</button></form>'),
  mycode: async () => { const live = Sync.liveCode(), url = myLink(), code = url.split('#ami=')[1]; let qr = ''; try { const { default: q } = await import('../vendor/qrcode.mjs'); const c = q(0, 'L'); c.addData(url); c.make(); qr = `<div class="qr">${c.createSvgTag({ cellSize: 4, margin: 0, scalable: true })}</div>`; } catch { /* le lien suffit */ } sheet('Mon code ami', `${qr}<p>${live ? 'Ton ami ouvre ce lien, et vous êtes ajoutés tous les deux. Les scores se mettent à jour tout seuls.' : 'Ce code est une photo de tes scores d\'aujourd\'hui. Pour qu\'ils se mettent à jour tout seuls, active la sauvegarde automatique dans ton profil.'}</p><button class="bt p" data-a="sharecode" data-x="${esc(url)}">Envoyer le lien</button><button class="bt" data-a="copycode" data-x="${esc(code)}">Copier le code</button>`); },
  sharecode: (x) => share('Affronte-moi sur AppSport !', x), copycode: (x) => copy(x), refresh: () => refresh(1),
  friend: (x) => { const f = S.friends.find((q) => q.code === x), c = C.cleanCard(f.card); editing = x; sheet(c.n, `<div class="st"><div><b class="num">${c.s[0]}</b><span>niveau / 400</span></div><div><b class="num">${c.s[1]}</b><span>progrès / 300</span></div><div><b class="num">${c.s[2]}</b><span>régularité / 300</span></div></div><p>Rang ${C.RANKS[c.r]}, niveau ${c.l}, ${c.w} semaine${c.w > 1 ? 's' : ''} d'affilée</p><button class="lk red" data-a="unfriend">Retirer du classement</button>`); }, unfriend: () => { tomb(editing); tomb('f' + S.friends.find((f) => f.code === editing).card.i); S.friends = S.friends.filter((f) => f.code !== editing); save(); closeLayer(); render(); },
  syncform: () => { const on = Sync.status().on; jetonSheet(on ? 'Nouveau jeton GitHub' : 'Sauvegarde automatique', on ? 'Tes données ne bougent pas, il faut juste remplacer le jeton.' : 'Il te faut un compte sur github.com, gratuit. Ensuite, tout se fait tout seul.', on ? 'Remplacer le jeton' : 'Activer la sauvegarde'); },
  paste: async (x, el) => { const f = el.closest('form'), i = $('input', f); let t = ''; try { t = (await navigator.clipboard.readText()).trim(); } catch { /* refusé, ou navigateur sans presse-papiers */ } if (!t) { i.focus(); return toast('Appuie longtemps dans la case, puis touche Coller.'); } i.value = t; f.requestSubmit(); },
  restore: async () => { const k = await Sync.recall(); if (k) { toast('Clé trouvée. Récupération…'); try { return await join(k); } catch (e) { toast(e.message, 1); } } sheet('Retrouver ma sauvegarde', `<form data-f="sync"><label>Clé de secours${coller('Commence par AppSport1')}</label><button class="bt p">Retrouver mes données</button></form><details><summary class="lk">Je n'ai pas de clé</summary><p style="margin:8px 0">Il te faut un nouveau jeton GitHub et ta phrase secrète.</p><ol><li><a href="${Sync.TOKEN_URL}" target="_blank" rel="noopener">Ouvre cette page GitHub</a>, déjà remplie. En bas, touche <b>Generate token</b>, puis copie le jeton.</li><li>Colle-le dans la case au-dessus. Ta phrase secrète te sera demandée ensuite.</li></ol></details>`); },
  mykey: () => (Sync.rescue() ? keySheet('Ma clé de secours') : sheet('Créer ma clé de secours', '<p>Une seule clé va remplacer ton jeton GitHub et ta phrase secrète.</p><p class="mut">Si AppSport est aussi sur un autre téléphone, il faudra y entrer cette clé une fois.</p><button class="bt p" data-a="makekey">Créer ma clé</button>')),
  makekey: async (x, el) => { el.disabled = true; if (await backup(0, Sync.newSecret())) keySheet('Ta clé est prête'); else { el.disabled = false; toast(Sync.status().err || 'Réessaie dans un instant.', 1); } },
  keepkey: async () => { try { await Sync.keep(); await Sync.markKept(); render(); keySheet('Ma clé de secours', '<p class="tip">Touche <b>Enregistrer</b> dans le message de Chrome. S\'il n\'apparaît pas, copie la clé et garde-la ailleurs.</p>'); } catch { A.copykey(); } }, copykey: async () => { const k = Sync.rescue(); await Sync.markKept(); render(); copy(k); },
  askneuf: () => ask('Repartir d\'une nouvelle sauvegarde ?', 'L\'ancienne sera remplacée par ce qu\'il y a sur ce téléphone. Son contenu sera perdu.', 'Remplacer', 'neuf'), neuf: async () => { try { await join(jeton, '', 1); } catch (e) { toast(e.message, 1); } },
  backup: () => { toast('Envoi…'); backup(1); }, askoff: () => ask('Désactiver la sauvegarde ?', `La copie déjà envoyée reste sur ton GitHub, mais elle ne sera plus mise à jour.${Sync.status().kept ? '' : ' Enregistre d\'abord ta clé de secours si tu veux pouvoir la rouvrir.'}`, 'Désactiver', 'syncoff'), syncoff: async () => { await Sync.disconnect(); closeLayer(); render(); },
  export: () => { download(`appsport-${today()}.json`, JSON.stringify({ ...S, active: null })); toast('Ce fichier n\'est pas chiffré : garde-le pour toi.'); },
  import: () => { const i = document.createElement('input'); i.type = 'file'; i.accept = '.json,application/json'; i.onchange = async () => { try { const j = JSON.parse(await i.files[0].text()); adopt(j, S.profile.on ? 'merge' : 'new'); } catch { toast('Fichier illisible.', 1); } }; i.click(); },
  snaps: async () => { const L = await DB.copies(), j = { weekday: 'long', day: 'numeric', month: 'long' }; sheet('Copies sur ce téléphone', L.length ? `<p class="mut">Revenir à une copie remplace tes données actuelles, sauvegarde comprise.</p>${L.map((q) => `<button class="bt" data-a="asksnap" data-x="${esc(q.k)}">${q.avant ? `Avant remise à zéro, ${date(q.t, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}` : date(q.t, j)}</button>`).join('')}` : '<p>Aucune copie pour l\'instant. Une copie est faite après chaque séance.</p>'); }, asksnap: (x) => { editing = x; ask('Revenir à cette copie ?', 'Ce que tu as noté depuis sera perdu.', 'Revenir', 'dosnap'); }, dosnap: async () => { const j = JSON.parse(await DB.get(editing)); closeLayer(); adopt(j, 'back'); },
  askraid: (x) => {
    const r = +x, seul = S.game.rank >= r, on = Sync.status().on; if (on && Sync.enrolled()) return joinRaid(r);
    sheet('Participer au raid', on ? `<p>Ton compte GitHub, ton pseudo, ton rang, ton niveau, tes points et tes dégâts seront visibles publiquement. Ton poids et tes séances restent privés.</p><button class="bt p" data-a="joinnow" data-x="${r}">Participer</button>${seul ? `<button class="bt" data-a="joinsolo" data-x="${r}">Jouer en solo</button>` : ''}` : `<p>Pour jouer à plusieurs, active d'abord la sauvegarde automatique.</p><button class="bt ${seul ? '' : 'p'}" data-a="syncform">Activer la sauvegarde</button>${seul ? `<button class="bt p" data-a="joinsolo" data-x="${r}">Jouer en solo</button>` : ''}`);
  },
  joinnow: (x) => { toast('Inscription…'); return joinRaid(+x); }, joinsolo: (x) => joinRaid(+x, 1),
  askquit: (x) => ask('Quitter le raid ?', 'Tes dégâts sur ce raid seront perdus. Tes séances et ton XP restent.', 'Quitter', 'quitraid'), quitraid: () => { const c = C.raidNow(D, S); if (c) { c.e.out = Date.now(); save(); backup(); } closeLayer(); render(); },
  joinraid: () => { S.raid[C.monthKey(Date.now())] = { in: Date.now() }; save(); const w = checkRaid(); rebuild(); render(); toast(w ? 'Raid gagné' : 'Inscrit au raid. Tes amis le verront à leur prochaine actualisation.'); backup(); refresh(); },
  askreset: () => sheet('Remettre mes stats à zéro ?', `<p><b>Effacé :</b> séances, sorties, records, XP, niveau, rang, quêtes et succès.${S.active ? ' La séance en cours est abandonnée.' : ''}</p><p><b>Gardé :</b> profil, programme, modèles, mesures et amis.</p>${Sync.status().on ? '<p>Ta sauvegarde est remise à zéro en même temps : rien ne reviendra.</p>' : ''}<p class="tip">Juste une séance de test ? Tu peux la supprimer seule dans Séances, Historique.</p><div class="two"><button class="bt" data-a="close">Annuler</button><button class="bt red" data-a="reset">Remettre à zéro</button></div>`),
  reset: async () => { await DB.keepBefore(S); stopRest(); S = { ...S, raid: {}, raids: {}, hp: {}, zero: Date.now(), sessions: [], cardio: [], quests: {}, game: C.emptyState().game, active: null, profile: { ...S.profile, title: '' } }; save(); closeLayer(); lastRoute = ''; history.replaceState(null, '', '#/qg'); render(); toast(!Sync.status().on ? 'Stats remises à zéro' : (await backup()) ? 'Stats et sauvegarde remises à zéro' : 'Stats remises à zéro. La sauvegarde suivra dès que GitHub répondra.'); },
  askwipe: () => { const st = Sync.status(); if (!st.on) return ask('Tout effacer ?', 'Séances, profil, programme et amis disparaissent. C\'est définitif : la sauvegarde automatique n\'est pas activée.', 'Tout effacer', 'wipe'); sheet('Tout effacer ?', `<p>Séances, profil, programme et amis disparaissent de ce téléphone.</p>${st.kept ? '' : '<p class="tip">Sans ta clé de secours, ta sauvegarde risque de ne plus s\'ouvrir.</p><button class="bt p" data-a="mykey">Enregistrer d\'abord ma clé</button>'}<button class="bt red" data-a="wipe">Effacer ce téléphone seulement</button><p class="mut sm">Ta sauvegarde reste sur GitHub et pourra tout te rendre.</p><button class="bt red" data-a="wipeall">Effacer aussi la sauvegarde</button><p class="mut sm">Il ne restera rien, nulle part. C'est définitif.</p><button class="bt" data-a="close">Annuler</button>`); },
  wipe: async () => { for (const k of await DB.keys()) await DB.del(k); location.hash = ''; location.reload(); }, wipeall: async () => { toast('Effacement…'); try { await Sync.erase(); } catch (e) { return toast(e.message, 1); } A.wipe(); },
  bug: () => window.open(`${REPO}/issues/new?template=bug.yml&ecran=${encodeURIComponent(lastRoute)}&appareil=${encodeURIComponent(`v${VERSION}, ${plat()}`)}&erreurs=${encodeURIComponent(errors.slice(-3).join(' | ').slice(0, 500))}`, '_blank', 'noopener'), idea: () => window.open(`${REPO}/issues/new?template=idee.yml`, '_blank', 'noopener'),
  install: async () => { await installEvt?.prompt(); installEvt = null; render(); }, rest: (x) => { if (x === 'stop') return stopRest(); if (rest) { rest.end = +x > 0 ? Math.max(Date.now(), rest.end) + +x * 1000 : Math.max(Date.now(), rest.end + +x * 1000); rest.rang = 0; beepAt(Math.max(0, (rest.end - Date.now()) / 1000)); } drawRest(); },
  kind: (x, el) => { S.profile.kind = x; if (!S.profile.on) S.profile.scale = x; press(el); document.querySelectorAll('.choose.deb').forEach((d) => { d.innerHTML = debuts(S.profile, !S.profile.on); }); if (S.profile.on) save(); },
  debut: (x, el) => { S.profile.start = +x; press(el); if (!S.profile.on) return; save(); if (el.closest('.splash ~ *')) { render(); toast('Silhouette enregistrée'); } },
};
// ---------- Sauvegarde automatique ----------
let jeton = '', connu = ''; // le temps d'une connexion : jeton collé, en attente de la phrase ; secret d'une clé dont le jeton a expiré
const coller = (ph) => `<span class="paste"><input name="token" class="sec" required autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="${ph}"><button type="button" class="bt s" data-a="paste">Coller</button></span>`;
const jetonSheet = (t, intro, yes) => sheet(t, `<p>${intro}</p><ol><li><a href="${Sync.TOKEN_URL}" target="_blank" rel="noopener">Ouvre cette page GitHub</a>, déjà remplie. En bas, touche <b>Generate token</b>, confirme, puis copie le jeton.</li><li>Reviens ici et touche <b>Coller</b>.</li></ol><form data-f="sync"><label>Jeton GitHub${coller('github_pat_…')}</label><button class="bt p">${yes}</button></form>`);
const keySheet = (t, intro = '') => sheet(t, `${intro}<p>Garde ta <b>clé de secours</b> : elle te rend tout si tu changes de téléphone ou si tu effaces l'app.</p>${Sync.canKeep() ? '<button class="bt p" data-a="keepkey">L\'enregistrer dans mes mots de passe</button><button class="bt" data-a="copykey">Copier la clé</button>' : '<button class="bt p" data-a="copykey">Copier la clé</button><p class="mut sm">Colle-la ensuite dans ton app Mots de passe ou dans une note verrouillée.</p>'}<p class="mut sm">Ne la donne à personne : elle ouvre ta sauvegarde.</p>`);
/** Clé de secours ou jeton GitHub : active la sauvegarde, retrouve celle qui existe, ou remplace un jeton expiré. */
async function join(text, pass, neuf) {
  const k = Sync.unpackKey(text); if (!k.secret && Sync.status().on && S.profile.on) { await Sync.renew(k.token); closeLayer(); if (await backup(1)) keySheet('Jeton remplacé', '<p>Ta clé de secours a changé : enregistre la nouvelle.</p>'); return; }
  let r; try { r = await Sync.connect(k.token, pass || k.secret || connu, S, neuf); } catch (e) {
    if (e.auth && k.secret) { connu = k.secret; return jetonSheet('Jeton expiré', 'Ta clé est bonne, mais son jeton GitHub a expiré. Crées-en un nouveau : la clé fait le reste.', 'Retrouver mes données'); }
    if (e.bad && connu && !k.secret && !pass) connu = ''; else if (!e.need) throw e; jeton = text; return sheet('Sauvegarde trouvée', `<p>Ton GitHub contient déjà une sauvegarde AppSport${e.at ? ` du ${date(e.at, { day: 'numeric', month: 'long' })}` : ''}. Entre ta phrase secrète pour l'ouvrir.</p><form data-f="pass"><label>Phrase secrète, ou clé de secours<input name="pass" type="password" required autocomplete="current-password"></label><button class="bt p">Retrouver mes données</button></form><button class="lk red" data-a="askneuf">Je ne l'ai plus : repartir d'une nouvelle sauvegarde</button>`); }
  jeton = connu = ''; S = r.state; setTimeout(meet, 1500); await DB.set('state', S); rebuild();
  if (S.profile.on && !(await backup()) && Sync.status().auth) { const m = Sync.status().err; await Sync.disconnect(); throw new Error(m); } // jeton sans le bon droit : on ne laisse pas une sauvegarde qui ne partira jamais
  if (k.secret && r.found) await Sync.markKept(); closeLayer(); lastRoute = ''; render();
  if (!S.profile.on) return toast(`${neuf ? 'Nouvelle sauvegarde prête' : 'Aucune sauvegarde sur ce compte'}. Crée ton profil, elle partira toute seule.`);
  const n = `${r.n} activité${r.n > 1 ? 's' : ''}`; if (Sync.status().kept) toast(`Données retrouvées : ${n}`); else keySheet(r.found ? 'Données retrouvées' : 'Sauvegarde activée', `<p>${r.found ? `${n} sur ce téléphone.` : 'C\'est fait : chaque séance sera copiée toute seule.'}</p>`);
}
let refreshing = 0;
async function refresh(loud) { if (Date.now() - refreshing < (loud ? 3000 : 6e4)) return; refreshing = Date.now(); let bad = 0; for (const f of S.friends) if (f.code.startsWith('G.')) { try { Object.assign(f, await Sync.readFriend(f.code)); } catch (e) { bad = e.message; } } DB.set('state', S); if (Sync.status().on) try { if (C.monthKey(Date.now()) >= C.RAIDS_DES) await monter(); else await Sync.hub(); } catch { /* liste injoignable : on garde les dernières cartes */ }
  rebuild(); const n = await meet(), R = checkRaids(), w = checkRaid(); if (R.length) { rebuild(); backup(); setTimeout(() => toast(raidTxt(R[0])), loud ? 0 : 400); } if (w) { rebuild(); if (!n) setTimeout(() => toast(`Raid gagné, +${fr(C.raidXp(D, w, S.raid[w].n))} XP`), loud ? 0 : 400); } if ((/^(arene|raid)/.test(lastRoute) || ((w || R.length) && lastRoute === 'qg')) && !$('#layer').firstChild) render(); if (loud && !n && !w && !R.length) toast(bad || 'Classement à jour', !!bad); }
/** Ajout réciproque : prend les amis qui m'ont ajouté, puis prévient ceux qui ne le savent pas encore (dit = 0). Renvoie le nombre de nouveaux. */
let meeting = null;
const meet = () => (meeting ||= doMeet().catch(() => 0).finally(() => { meeting = null; }));
async function doMeet() {
  if (!Sync.liveCode()) return 0; const news = [];
  for (const x of await Sync.invites()) {
    const had = S.friends.find((f) => f.code === x.code); if (had) had.dit = x.at;
    else if (!(S.del[x.code] >= x.at)) try {
      const f = await Sync.readFriend(x.code, x.login), i = f.card.i, old = S.friends.find((q) => q.card.i === i);
      if (i !== S.profile.pid && !(S.del['f' + i] >= x.at)) { S.friends = S.friends.filter((q) => q.card.i !== i); S.friends.push(touch({ ...f, dit: x.at })); if (!old) news.push(f.card.n); }
    } catch (e) { if (!e.nf) break; } // réseau coupé : on reprendra ici
    await Sync.seen(x.at);
  }
  let told = 0; for (const f of S.friends) if (f.dit === 0 && f.code.startsWith('G.')) try { await Sync.tell(f.code); f.dit = Date.now(); told = 1; } catch (e) { if (e.net) break; }
  if (news.length) { save(); if (['arene', 'qg'].includes(lastRoute) && !$('#layer').firstChild) render(); toast(news.length > 1 ? `${news.length} amis t'ont ajouté : ils sont dans ton classement` : `${news[0]} t'a ajouté : vous êtes dans le même classement`); } else if (told) save();
  return news.length;
}
async function addFriend(code) {
  const f = { ...(await Sync.readFriend(code)), dit: 0 }, n = f.card.n; if (f.code === Sync.liveCode() || f.card.i === S.profile.pid) throw new Error('C\'est ton propre code.');
  S.friends = S.friends.filter((x) => x.card.i !== f.card.i); S.friends.push(touch(f)); let ok = false;
  if (Sync.liveCode() && f.code.startsWith('G.')) try { await Sync.tell(f.code); f.dit = Date.now(); ok = true; } catch { /* le lien à renvoyer prend le relais */ }
  save(); ui.arena = 'amis'; A.go('arene'); if (ok) return toast(`${n} est dans ton classement. Tu seras dans le sien à sa prochaine ouverture.`);
  setTimeout(() => sheet(`${n} est ajouté`, `<p>Pour que ${esc(n)} t'ait aussi, envoie-lui ton lien.</p><button class="bt p" data-a="sharecode" data-x="${esc(myLink())}">Envoyer mon lien</button>${Sync.liveCode() ? '' : '<p class="mut sm">Quand vous avez tous les deux activé la sauvegarde automatique, un seul ajout suffit.</p>'}`), 80); // après le changement d'écran, qui ferme les feuilles
}
const myLink = () => location.origin + location.pathname + '#ami=' + (Sync.liveCode() || Sync.snapCode(C.publicCard(S, D)));

// ---------- Formulaires (attribut data-f sur <form>) ----------
const prof = (v) => { const bw = parse(v.bw); if (bw < 25 || bw > 350) throw new Error('Vérifie ton poids (entre 25 et 350 kg).'); const p = S.profile; p.name = v.name.trim(); p.target = +v.target; if (Math.abs(bw - (D?.bwNow || 0)) > 0.04 || !S.measures.some((m) => m.bw)) S.measures.push({ date: Date.now(), bw }); p.bw = bw; };
const FORMS = {
  onboard: (v) => { prof(v); S.profile.start ||= 1; S.profile.on = true; navigator.storage?.persist?.(); save(); go('qg'); render(); if (ami) { const c = ami; ami = null; addFriend(c).catch((e) => toast(e.message, 1)); } },
  profile: (v) => { prof(v); const y = parse(v.birth); S.profile.birth = y > 1900 && y <= new Date().getFullYear() - 5 ? y : 0; const h = parse(v.hrmax); S.profile.hrmax = h >= 100 && h <= 240 ? h : 0; S.profile.rest = Math.min(900, Math.max(10, parse(v.rest) || 120)); S.profile.scale = v.scale; save(); render(); toast('Profil enregistré'); },
  cardio: (v, f) => { const sp = f.dataset.x, id = f.dataset.id, km = sp === 'swim' ? parse(v.km) / 1000 : parse(v.km), min = parse(v.h) * 60 + parse(v.m) + parse(v.s) / 60; checkBout({ sport: sp, km, min }); const hr = parse(v.hr), old = S.cardio.find((c) => c.id === id), dt = v.date === today() ? Date.now() : C.parseDay(v.date), c = { id: id || uid(), date: old && C.dayKey(old.date) === v.date ? old.date : dt, sport: sp, km, min, hr: hr >= 40 && hr <= 240 ? hr : 0 }; closeLayer(); if (old) { const was = old.date; Object.assign(old, touch(c)); save(); recheck(was); recheck(c.date); return render(); } const before = { D }; S.cardio.push(c); location.hash = '#/qg'; settle(c, before); },
  newex: (v) => { const e = { id: 'c-' + uid(), n: v.n.trim(), m: [v.m], q: v.q, fr: 1, ...(v.t ? { t: 1 } : {}), ...(v.q === 'corps' && !v.t ? { b: 0.6 } : {}), ...(v.q === 'halteres' && !v.t ? { d: 1 } : {}) }; S.custom.push(e); save(); closeLayer(); if (pick) A.pick(e.id); else { ui.bio.q = ''; render(); toast('Exercice créé'); } },
  measure: (v) => { const m = { date: Date.now() }; for (const k in MES) { const n = parse(v[k]); if (n) m[k] = n; } if (Object.keys(m).length < 2) throw new Error('Remplis au moins une mesure.'); if (m.bw && (m.bw < 25 || m.bw > 350)) throw new Error('Vérifie ton poids.'); S.measures.push(m); if (m.bw) S.profile.bw = m.bw; save(); closeLayer(); render(); },
  friend: async (v) => { await addFriend(v.code); },
  sync: (v) => join(v.token), pass: (v) => join(jeton, /^\s*AppSport1\./.test(v.pass) ? Sync.unpackKey(v.pass).secret : v.pass),
};
const FIELDS = {
  aname: (v) => { S.active.name = v; save(false); }, set: (v, x) => { const [i, j, k] = x.split(','), s = S.active.ex[i].sets[j]; s[k] = k === 'r' ? Math.round(parse(v)) : parse(v); if (k === 'k') s.zero = false; save(false); },
  bout: (v, x) => { const [j, k] = x.split(','); setBout(S.active.cardio[j], k, v); save(false); },
  libq: (v) => { ui.bio.q = v; ui.bio.n = 40; $('#lib').innerHTML = libList(); }, libe: (v) => { ui.bio.e = v; $('#lib').innerHTML = libList(); }, liball: (v) => { ui.bio.all = !!v; $('#lib').innerHTML = libList(); },
  plan: (v, x) => { S.plan[x] = v ? [v] : []; if (+x === C.dow(Date.now())) freshQuests(); save(); }, rname: (v, x) => { touch(routine(x)).n = v.trim() || 'Modèle'; save(); },
};
document.addEventListener('click', (e) => { const el = e.target.closest('[data-a]'); if (!el || el.disabled) return; const f = A[el.dataset.a]; if (f) { if (el.tagName !== 'A') e.preventDefault(); f(el.dataset.x, el, e); } });
document.addEventListener('input', (e) => { const el = e.target; if (el.dataset.f && el.tagName !== 'FORM') FIELDS[el.dataset.f]?.(el.value, el.dataset.x); });
/** Champs lus une fois la saisie finie, pour ne pas corriger un nombre à moitié tapé. */
const CHANGES = { disc: (v) => rangSheet(v), rbout: (v, x) => { const [id, j, k] = x.split(','), r = touch(routine(id)); setBout(r.cardio[j], k, v); save(); }, rboutp: (v, x) => { const [id, j] = x.split(','), r = touch(routine(id)); r.cardio[j].p = +v; save(); render(); }, rset: (v, x) => { const [id, i, k] = x.split(','), e = routine(id).ex[i], n = Math.round(parse(v)); if (n) { e[k] = Math.min(k === 'sets' ? 15 : 999, n); if (k === 'lo') e.hi = Math.max(e.hi, e.lo); if (k === 'hi') e.lo = Math.min(e.lo, e.hi); } touch(routine(id)); save(); document.querySelectorAll(`[data-f=rset][data-x^="${CSS.escape(id)},${i},"]`).forEach((el) => (el.value = e[el.dataset.x.split(',')[2]])); } };
document.addEventListener('change', (e) => { const el = e.target; if (el.tagName !== 'FORM') CHANGES[el.dataset.f]?.(el.value, el.dataset.x); });
document.addEventListener('submit', async (e) => { e.preventDefault(); const f = e.target, b = $('.bt.p', f); if (b.disabled) return; b.disabled = true; try { await FORMS[f.dataset.f](Object.fromEntries(new FormData(f)), f); } catch (x) { toast(x.message, 1); } b.disabled = false; });
document.addEventListener('toggle', (e) => { const d = e.target; if (d.matches?.('details.cat')) { if (d.open) ui.cat = d.dataset.k; else if (ui.cat === d.dataset.k) ui.cat = null; } }, true);
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && $('#layer').firstChild) A.close(); });
addEventListener('hashchange', () => { if (/^#ami=/.test(location.hash)) return friendLink(); closeLayerQuiet(); render(); });
const closeLayerQuiet = () => { if ($('.sheet')) closeLayer(); };
document.addEventListener('visibilitychange', () => { if (document.hidden) { if (Sync.status().on && !S.active) backup(); } else { rebuild(); if (lastRoute === 'qg' && !$('#layer').firstChild) render(); if (lastRoute === 'seance') wake(true); refresh(); } });
addEventListener('online', () => backup()); addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); installEvt = e; if (lastRoute === 'bienvenue' && !$('input[name=name]')?.value) render(); });
let ami = null;
function friendLink() { const code = location.hash.slice(5); history.replaceState(null, '', '#/qg'); if (!S.profile.on) { ami = code; return render(); } render(); if (isIOS && !standalone()) return sheet('Code ami reçu', `<p>Sur iPhone, ouvre AppSport depuis son icône, puis Arène, Amis, Ajouter un ami, et colle ce code.</p><button class="bt p" data-a="copycode" data-x="${esc(code)}">Copier le code</button>`); addFriend(code).catch((e) => toast(e.message, 1)); }

// ---------- Démarrage ----------
try {
  EX = await (await fetch('data/exercises.json')).json();
  const raw = await DB.get('state'); if (raw) { const n = DB.normalize(raw); if (!n) throw new Error('données illisibles'); S = n; }
  monde = ((await DB.get('monde').catch(() => 0)) || []).map(C.cleanCard).filter(Boolean); rebuild(); await Sync.load().catch(() => {}); const m = location.hash.match(/^#ami=/); if (m) friendLink(); else render();
  if (S.profile.on) { navigator.storage?.persist?.(); backup().then(() => refresh()); }
} catch (e) { errors.push(e.message); $('#app').innerHTML = `<div style="padding:30vh 0;text-align:center"><p>L'app n'a pas pu démarrer : ${esc(e.message)}</p><p style="margin-top:12px"><a href="./">Réessayer</a></p></div>`; }
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
