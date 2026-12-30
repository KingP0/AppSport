"""Test complet dans Chrome, écran de téléphone. Usage : python3 tests/e2e.py [largeur hauteur] [dossier captures]"""
import sys,os,threading,http.server,functools,json
from playwright.sync_api import sync_playwright
W,H=int(sys.argv[1]) if len(sys.argv)>1 else 390,int(sys.argv[2]) if len(sys.argv)>2 else 844
OUT=sys.argv[3] if len(sys.argv)>3 else '/tmp/shots';os.makedirs(OUT,exist_ok=True)
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{srv.server_port}/'
SEED='''async()=>{const C=await import('./js/core.js');const s=C.emptyState(),n=Date.now(),D=C.DAY;s.profile={...s.profile,name:'KingPo',bw:76,birth:2002,on:true};s.game.rank=2;
const mk=(id,k,r,w)=>({id,lo:8,hi:12,sets:[0,1,2].map(()=>({k,r,w,done:true}))});let i=0;
for(let d=62;d>=1;d-=2){const p=(62-d)/62,a=(d/2)%2<1;s.sessions.push({id:'s'+d,start:n-d*D-36e5,end:n-d*D,name:a?'Haut du corps 1':'Bas du corps 1',bw:76,ex:a?[mk('Barbell_Bench_Press_-_Medium_Grip',60+Math.round(p*8)*2.5,8,8),mk('Bent_Over_Barbell_Row',55+Math.round(p*6)*2.5,10,8),mk('Pullups',0,8+Math.round(p*4),9)]:[mk('Barbell_Squat',80+Math.round(p*10)*2.5,8,8),mk('Romanian_Deadlift',70+Math.round(p*8)*2.5,10,7),mk('Plank',0,60,0)]})}
for(let d=50;d>1;d-=7)s.cardio.push({id:'c'+d,date:n-d*D,sport:d%2?'run':'swim',km:d%2?8:1.2,min:d%2?44-(50-d)/8:28,hr:152});
for(let d=60;d>=0;d-=10)s.measures.push({date:n-d*D,bw:78-(60-d)/30,arm:36+(60-d)/40});
const p=C.PROGRAMS[1];for(const[k,r]of Object.entries(p.r))s.routines.push({id:'ul-'+k,n:r.n,ex:r.ex});for(const[d,L]of Object.entries(p.plan))s.plan[d]=L.map(x=>'ul-'+x);
s.friends.push({code:'S.'+'a'.repeat(30),at:n,card:{v:1,i:'leoleoleo',n:'<b>Léo</b>',k:'f',r:3,l:12,t:'pr1',s:[210,180,220],w:5,m:C.monthKey(n),d:38000,at:n}});s.upd=n;
const DB=await import('./js/store.js');await DB.set('state',s)}'''
bad=[];log=[]
def check(pg,name):
    pg.wait_for_timeout(250);pg.screenshot(path=f'{OUT}/{name}.png')
    r=pg.evaluate('''()=>{const o=[];const W=innerWidth;if(document.documentElement.scrollWidth>W+1)o.push('débordement horizontal '+document.documentElement.scrollWidth);
    const root=document.querySelector('#layer').firstChild?document.querySelector('#layer'):document.body;for(const e of root.querySelectorAll('button,input,select,a')){const b=e.getBoundingClientRect();if(!b.width||e.closest('.chips,.lad,svg'))continue;if(b.left<-1||b.right>W+1)o.push('hors écran : '+(e.textContent||e.name).trim().slice(0,30));if(b.height<34&&!e.closest('p,li'))o.push('cible trop petite '+Math.round(b.height)+' : '+(e.textContent||e.ariaLabel||'').trim().slice(0,30))}
    for(const e of root.querySelectorAll('h1,h2,h3,.num,.bt,b,span')){if(e.scrollWidth>e.clientWidth+2&&e.clientWidth>0&&getComputedStyle(e).display!=='inline'&&!e.closest('.splash,.lad,.av,.fig'))o.push('texte coupé : '+e.textContent.trim().slice(0,40))}
    if(/undefined|NaN|\\[object/.test(document.body.innerText))o.push('texte invalide : '+document.body.innerText.match(/.{0,30}(undefined|NaN|\\[object).{0,20}/)[0]);
    for(const i of document.images)if((i.complete&&!i.naturalWidth)||(!i.complete&&i.closest('.boss')))o.push('image absente '+i.src);return[...new Set(o)]}''')
    bad.extend(f'{name}: {x}' for x in r)
def until(pg,js,t=9000):
    for _ in range(t//100):
        if pg.evaluate(js):return
        pg.wait_for_timeout(100)
    raise AssertionError('attente : '+js+' / '+pg.locator('#toast').inner_text())
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome');cx=b.new_context(viewport={'width':W,'height':H},device_scale_factor=2,is_mobile=True,has_touch=True,locale='fr-FR',timezone_id='Europe/Paris');pg=cx.new_page()
    pg.on('pageerror',lambda e:bad.append('erreur JS : '+str(e)));pg.on('console',lambda m:m.type=='error' and bad.append('console : '+m.text))
    go=lambda h:(pg.evaluate(f"location.hash='#/{h}'"),pg.wait_for_timeout(200))
    # 1. Nouvel utilisateur
    pg.goto(URL);pg.wait_for_selector('form');check(pg,'01-accueil');pg.screenshot(path=f'{OUT}/01b-accueil-long.png',full_page=True)
    pg.click('[data-a=restore]');pg.wait_for_selector('.sheet');pg.click('.sheet summary');check(pg,'01c-retrouver');pg.click('.sheet header [data-a=close]')
    pg.fill('[name=name]','<i>Zoé</i>');pg.fill('[name=bw]','62,5');pg.click('.choose button:nth-child(2)');pg.click('.choose.deb button:nth-child(2)');assert pg.locator('.choose .on').count()==2,'un seul choix par groupe';pg.click('form .bt.p');pg.wait_for_selector('.splash');check(pg,'02-qg-vide');assert pg.locator('.splash .fig img').get_attribute('src').endswith('/f-e2.webp'),'silhouette de départ'
    assert pg.locator('.splash .id b').inner_text()=='<i>Zoé</i>'
    for h in('seances','progres','arene'):go(h);check(pg,'03-vide-'+h)
    go('programmes');check(pg,'04-programmes');pg.click('[data-a=program][data-x=full]');pg.wait_for_selector('.splash');go('seances');pg.click('[data-a=start] >> nth=0');pg.wait_for_selector('.set')
    check(pg,'05-seance');rows=pg.locator('[data-f=set][data-x$=",k"]');pg.fill('[data-x="0,0,k"]','20');pg.fill('[data-x="0,0,r"]','10');pg.click('[data-a=check][data-x="0,0"]');pg.wait_for_selector('.set.dn');check(pg,'06-seance-repos')
    pg.click('[data-a=check][data-x="0,1"]');pg.reload();pg.wait_for_selector('.set.dn') if pg.locator('.set').count() else None;go('seance');assert pg.locator('.set.dn').count()==2,'reprise après fermeture'
    pg.click('[data-a=addex]');pg.fill('[data-f=libq]','tractions');pg.wait_for_timeout(200);check(pg,'07-biblio');pg.click('[data-a=pick] >> nth=0');pg.wait_for_selector('.set')
    pg.click('[data-a=finish]');pg.wait_for_selector('.scene');pg.wait_for_timeout(700);check(pg,'08-resultats');pg.click('.scene .bt');assert pg.evaluate("import('./js/store.js').then(d=>d.get('state')).then(s=>s.sessions.length)")==1
    # 2. Utilisateur avec historique
    pg.evaluate(SEED);pg.goto(URL+'?2#/qg');pg.wait_for_selector('.splash');pg.wait_for_timeout(700);check(pg,'10-qg');pg.screenshot(path=f'{OUT}/10b-qg-long.png',full_page=True)
    pg.click('[data-a=exam]');check(pg,'11-examen');pg.click('.sheet .bt.p')
    go('seances');pg.screenshot(path=f'{OUT}/12-seances.png',full_page=True);check(pg,'12b');go('modele/ul-H1');check(pg,'13-modele');go('planning');check(pg,'14-planning')
    go('detail/s2');check(pg,'15-detail');go('sortie/c8');check(pg,'16-sortie')
    go('exercices');check(pg,'17-exercices');pg.click('[data-a=exinfo][data-x="Barbell_Squat"]');check(pg,'18-exercice');pg.click('.sheet [data-a=close]')
    pg.select_option('[data-f=liball]','1');pg.wait_for_timeout(200);check(pg,'19-catalogue')
    go('progres');pg.wait_for_timeout(200)
    for t in('vue','muscles','records','corps'):pg.click(f'[data-a=ptab][data-x={t}]');check(pg,'20-'+t);pg.screenshot(path=f'{OUT}/20-{t}-long.png',full_page=True)
    pg.click('[data-a=ptab][data-x=muscles]');pg.locator('.body .mu[data-x=dos]').last.dispatch_event('click');assert pg.locator('.body .mu.on').count()==2 and pg.locator('[data-a=mlib]').get_attribute('data-x')=='dos','muscle choisi, face et dos'
    for t in('vol','rang'):pg.click(f'[data-a=map][data-x={t}]');check(pg,'21-'+t)
    go('arene')
    for t in('rang','combats','amis'):pg.click(f'[data-a=atab][data-x={t}]');pg.wait_for_timeout(300);check(pg,'22-'+t);pg.screenshot(path=f'{OUT}/22-{t}-long.png',full_page=True)
    pg.click('[data-a=mycode]');pg.wait_for_selector('.sheet');check(pg,'23-code');own=pg.locator('[data-a=copycode]').get_attribute('data-x');code=pg.evaluate("async()=>{const C=await import('./js/core.js'),Y=await import('./js/sync.js');return Y.snapCode({v:1,i:'autrejoueur',n:'<img src=x onerror=alert(1)>',k:'m',r:5,l:20,t:'',s:[300,200,100],w:3,m:C.monthKey(Date.now()),d:5000,at:Date.now()})}");pg.click('.sheet [data-a=close]')
    pg.click('[data-a=addfriend]');pg.fill('[name=code]','nul');pg.click('.sheet .bt.p');pg.wait_for_selector('#toast.bad.show');pg.wait_for_timeout(3600);pg.fill('[name=code]',own);pg.click('.sheet .bt.p');pg.wait_for_selector('#toast.bad.show');pg.fill('[name=code]',code);pg.click('.sheet .bt.p');until(pg,"document.querySelectorAll('.lb').length===3");pg.wait_for_selector('.sheet [data-a=sharecode]');check(pg,'23b-lien-retour');pg.click('.sheet header [data-a=close]')
    go('profil');check(pg,'24-profil');pg.screenshot(path=f'{OUT}/24-profil-long.png',full_page=True);pg.click('[data-a=syncform]');check(pg,'25-sauvegarde')
    gist=lambda r:r.fulfill(json=[] if r.request.method=='GET' and 'per_page' in r.request.url else {'id':'0'*32,'files':{},'history':[{'version':'1'}]},headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'*'});cx.route('https://api.github.com/**',gist)
    ferme=lambda:pg.click('.sheet header [data-a=close]');pg.fill('[name=token]','github_pat_SIMULATION');pg.click('.sheet .bt.p');pg.wait_for_selector('.sheet [data-a=copykey]',timeout=9000);check(pg,'25-cle');ferme();check(pg,'25-profil-actif')
    for x in('askreset','askwipe','snaps','askoff','mykey'):pg.click(f'#app [data-a={x}]');check(pg,'25-'+x);ferme()
    pg.click('nav .go');check(pg,'26-plus');pg.click('[data-a=cardio][data-x=run]');pg.wait_for_selector('[data-f=cardio]');check(pg,'27-sortie');pg.fill('[name=km]','8,2');pg.fill('[name=m]','38');pg.click('.sheet .bt.p');pg.wait_for_selector('.scene');pg.wait_for_timeout(700);check(pg,'28-rang');assert 'Rang B' in pg.locator('.scene h1').inner_text();pg.click('.scene .bt')
    # 2b. Endurance dans une séance de muscu, dans un modèle, puis modification et suppression
    pg.evaluate(SEED);pg.goto(URL+'?3#/modele/ul-B1');pg.wait_for_selector('[data-a=askbout]');get=lambda js:pg.evaluate("import('./js/store.js').then(d=>d.get('state')).then(s=>"+js+")")
    pg.click('[data-a=askbout]');check(pg,'30-choix');pg.click('[data-a=addbout][data-x$=run]');pg.fill('[data-f=rbout][data-x$=km]','2');pg.locator('[data-f=rbout][data-x$=km]').blur();pg.fill('[data-f=rbout][data-x$=",m"]','12');pg.locator('[data-f=rbout][data-x$=",m"]').blur();check(pg,'31-modele-course');assert get("s.routines.find(r=>r.id=='ul-B1').cardio[0].km")==2
    n0=get('[s.sessions.length,s.cardio.length]');go('seances');check(pg,'32-seances');go('modele/ul-B1');pg.click('[data-a=start]');pg.wait_for_selector('[data-a=boutok]');check(pg,'33-seance-mixte');assert pg.locator('[data-f=bout][data-x="0,km"]').input_value()=='2'
    pg.fill('[data-f=bout][data-x="0,m"]','1');pg.click('[data-a=boutok]');pg.wait_for_selector('#toast.bad.show');assert not pg.locator('[data-a=boutok][aria-pressed=true]').count(),'vitesse impossible refusée'
    pg.fill('[data-f=bout][data-x="0,m"]','11');pg.fill('[data-f=bout][data-x="0,s"]','30');pg.click('[data-a=boutok]');pg.wait_for_selector('[data-a=boutok][aria-pressed=true]');pg.fill('[data-x="0,0,k"]','80');pg.fill('[data-x="0,0,r"]','8');pg.click('[data-a=check][data-x="0,0"]');pg.wait_for_selector('.set.dn')
    pg.click('[data-a=askbout]');pg.click('[data-a=addbout][data-x$=bike]');pg.fill('[data-f=bout][data-x="1,km"]','5');pg.fill('[data-f=bout][data-x="1,m"]','15');pg.locator('[data-a=boutok]').nth(1).click();pg.wait_for_timeout(200);pg.reload();pg.wait_for_selector('body');go('seance');assert pg.locator('[data-a=boutok][aria-pressed=true]').count()==2,'reprise après fermeture';pg.screenshot(path=f'{OUT}/34-mixte-long.png',full_page=True);check(pg,'34b')
    pg.locator('[data-a=boutmenu]').nth(1).click();check(pg,'35-options');pg.click('[data-a=mvbout]');pg.wait_for_timeout(150);pg.click('[data-a=finish]');pg.wait_for_timeout(300)
    if pg.locator('[data-a=finishforce]').count():pg.click('[data-a=finishforce]')
    pg.wait_for_selector('.scene');pg.wait_for_timeout(700);check(pg,'36-resultats');pg.click('.scene .bt');sid=get('s.sessions.at(-1).id');assert get('[s.sessions.length,s.cardio.length]')==[n0[0]+1,n0[1]+2] and get('s.cardio.slice(-2).every(c=>c.sid==s.sessions.at(-1).id)')
    go('seances');check(pg,'37-historique');go('detail/'+sid);check(pg,'38-detail');pg.screenshot(path=f'{OUT}/38-detail-long.png',full_page=True);assert '11:30' in pg.locator('#app').inner_text()
    pg.click('[data-a=editsess]');pg.wait_for_selector('[data-a=boutok]');pg.fill('[data-f=bout][data-x="0,km"]','2,5');pg.locator('[data-a=boutmenu]').nth(1).click();pg.click('[data-a=rmbout]');pg.click('[data-a=finish]');pg.wait_for_timeout(400)
    if pg.locator('[data-a=finishforce]').count():pg.click('[data-a=finishforce]');pg.wait_for_timeout(300)
    assert get('[s.sessions.length,s.cardio.length,s.cardio.at(-1).km]')==[n0[0]+1,n0[1]+1,2.5],get('[s.sessions.length,s.cardio.length,s.cardio.at(-1).km]')
    # séance avec seulement du vélo : elle devient une sortie, pas une séance vide
    pg.click('nav .go');pg.click('.sheet [data-a=start][data-x=""]');pg.wait_for_selector('[data-a=askbout]');check(pg,'39-libre');pg.click('[data-a=askbout]');pg.click('[data-a=addbout][data-x$=bike]');pg.fill('[data-f=bout][data-x="0,km"]','10');pg.fill('[data-f=bout][data-x="0,m"]','30');pg.click('[data-a=boutok]');pg.click('[data-a=finish]');pg.wait_for_selector('.scene');pg.wait_for_timeout(500);pg.click('.scene .bt');assert get('[s.sessions.length,s.cardio.length,s.sessions.at(-1).name]')==[n0[0]+2,n0[1]+2,'Vélo'] and get('(s.sessions.at(-1).end-s.sessions.at(-1).start)/6e4')>=(29.9 if get('new Date().getHours()')>1 else 0);check(pg,'39b')
    go('detail/'+sid);pg.click('[data-a=askdel]');pg.click('[data-a=delitem]');pg.wait_for_timeout(300);assert get('[s.sessions.length,s.cardio.length]')==[n0[0]+1,n0[1]+1],'la course part avec sa séance'
    # guide des rangs et succès
    go('arene');pg.click('[data-a=atab][data-x=rang]');pg.wait_for_timeout(300);check(pg,'40-rang');pg.screenshot(path=f'{OUT}/40-rang-long.png',full_page=True);pg.click('[data-a=ranghelp]');check(pg,'41-guide');pg.evaluate("document.querySelectorAll('.sheet, .sheet *').forEach(e=>e.scrollTop=9999)");check(pg,'41b-guide')
    for x in('haut','bas','run','bike','swim','cali'):pg.select_option('.sheet [data-f=disc]',x);pg.wait_for_timeout(60);assert pg.locator('.sheet .tab tbody tr').count()==7
    check(pg,'41c-cali');ferme();pg.click('[data-a=toprofil]');pg.wait_for_timeout(200);pg.click('.top [aria-label=Retour]');pg.wait_for_timeout(200);assert pg.evaluate('location.hash')=='#/arene','retour du profil';go('progres');pg.click('[data-x=succes]');check(pg,'42-succes')
    for k in pg.evaluate("[...document.querySelectorAll('details.cat')].map(d=>d.dataset.k)"):pg.click(f'details.cat[data-k={k}] summary');pg.wait_for_timeout(100);r=pg.evaluate("[...document.querySelectorAll('details.cat[open] .q')].filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>e.textContent)");bad.extend('succès coupé : '+x for x in r);pg.locator(f'details.cat[data-k={k}]').screenshot(path=f'{OUT}/42-{k}.png');pg.click(f'details.cat[data-k={k}] summary')
    # 3. Hors ligne
    go('qg');pg.evaluate('navigator.serviceWorker.ready');pg.wait_for_timeout(1500);pg.reload();pg.wait_for_selector('.splash');cx.set_offline(True);pg.reload();pg.wait_for_selector('.splash',timeout=8000);log.append('hors ligne OK');go('arene');pg.wait_for_timeout(300);assert pg.evaluate("(async()=>{const {FIG}=await import('./js/heros.js');const r=await Promise.all(Object.keys(FIG).map(n=>fetch(`img/hero/${n}.webp`).then(x=>x.ok,()=>false)));return r.length===38&&r.every(Boolean)})()"),'toutes les formes hors ligne';cx.set_offline(False)
    # 4. Raids du mois, en janvier 2027
    from datetime import datetime
    cy=b.new_context(viewport={'width':W,'height':H},device_scale_factor=2,is_mobile=True,has_touch=True,locale='fr-FR',timezone_id='Europe/Paris',service_workers='block');pg=cy.new_page();pg.on('pageerror',lambda e:bad.append('erreur JS : '+str(e)));pg.clock.install(time=datetime(2027,1,12,18));pg.goto(URL);pg.wait_for_selector('form');pg.evaluate(SEED)
    pg.evaluate('''async()=>{const C=await import('./js/core.js'),D=await import('./js/store.js'),n=Date.now(),J=C.DAY,m='2027-01';const j=(i,nm,r,g,dep,s,d)=>({v:1,i:i.repeat(9),n:nm,k:'m',r:2,l:8,s:[200,150,220],w:4,m,d,at:n,q:[],p:[[m,r,g,n-dep*J,s,d,0]]});await D.set('monde',[j('a','Alice',3,0,5,62000,41200),j('b','Bruno-le-Grand-Costaud',3,0,4,58000,20700),j('h','Hugo',5,0,6,110000,21300),j('e','Emma',5,0,1,90000,0)])}''')
    pg.goto(URL+'?4#/arene');pg.wait_for_timeout(500);pg.click('[data-x=combats]');pg.wait_for_timeout(400);check(pg,'50-combats');pg.screenshot(path=f'{OUT}/50-combats-long.png',full_page=True);assert pg.locator('.raidbt').count()==4,'mes trois raids, plus celui d\'Alice'
    for r in pg.evaluate("[...document.querySelectorAll('.raidbt')].map(x=>x.dataset.x)"):go(r);check(pg,'51-'+r.replace('/','-'));pg.screenshot(path=f'{OUT}/51-{r.replace("/","-")}-long.png',full_page=True)
    go('raid/2');pg.click('[data-a=askraid]');check(pg,'52-sans-sauvegarde');pg.click('[data-a=joinsolo]');pg.wait_for_selector('[data-a=askquit]');check(pg,'53-inscrit');go('arene');pg.screenshot(path=f'{OUT}/53-inscrit-long.png',full_page=True);assert pg.locator('.raidbt').count()==3
    go('raid/5');check(pg,'54-un-seul');assert pg.locator('[data-a=askraid]').is_disabled();go('raid/2');pg.click('[data-a=askquit]');check(pg,'55-quitter');pg.click('.sheet .bt >> nth=0')
    pg.evaluate("import('./js/store.js').then(async d=>{const s=await d.get('state');Object.assign(s.raids['2027-01'][2],{f:Date.now()-9*864e5,won:Date.now(),n:1});await d.set('state',s)})");pg.reload();pg.wait_for_timeout(500);go('raid/2');check(pg,'56-vaincu');pg.screenshot(path=f'{OUT}/56-vaincu-long.png',full_page=True);go('arene');check(pg,'57-termine');pg.screenshot(path=f'{OUT}/57-termine-long.png',full_page=True)
    b.close()
print(f'{W}x{H}',*log);print('\n'.join(dict.fromkeys(bad)) or 'AUCUN PROBLÈME');sys.exit(bool(bad))
