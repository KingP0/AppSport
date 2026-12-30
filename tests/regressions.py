"""Bugs déjà corrigés, pour qu'ils ne reviennent pas. GitHub est simulé. Usage : python3 tests/regressions.py"""
import re,os,json,time,threading,http.server,functools
from playwright.sync_api import sync_playwright
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..');SEED=re.search(r"SEED='''(.*?)'''",open(ROOT+'/tests/e2e.py',encoding='utf8').read(),re.S)[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT));threading.Thread(target=srv.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{srv.server_port}/'
G={};seq=[0];sent=[];mode={};JETON='github_pat_SECRETSECRET'
def gh(route):
    q=route.request;H={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'*'}
    if q.method=='OPTIONS':return route.fulfill(status=204,headers=H)
    if mode.get('coupe'):return route.abort()
    if mode.get('status') and (mode.get('sauf')!=q.headers.get('authorization')):return route.fulfill(status=mode['status'],headers=H,json={})
    if mode.get('lecture') and q.method!='GET':return route.fulfill(status=403,headers=H,json={})
    p=q.url.split('api.github.com')[1].split('?')[0];qui=(q.headers.get('authorization') or '').split('SECRETSECRET')[-1] if mode.get('comptes') else 'x'
    if q.method=='GET' and p.startswith('/users/'):return route.fulfill(headers=H,json=[{'id':i,'files':{f:{} for f in g['files']},'owner':{'login':g.get('de','x')}} for i,g in G.items() if g.get('pub') and g.get('de')==p.split('/')[2]])
    if q.method=='GET' and p=='/gists':return route.fulfill(headers=H,json=[] if mode.get('compte neuf') else [{'id':i,'files':{f:{} for f in g['files']},'owner':{'login':'x'},'updated_at':'2026-12-26T10:00:00Z'} for i,g in G.items() if not mode.get('comptes') or g.get('de')==qui])
    if '/comments/' in p:
        g=G[p.split('/')[2]];k=int(p.split('/')[-1]);assert g['com'][k-1]['user']['login']==qui;g['com'][k-1]['body']='';return route.fulfill(status=204,headers=H)
    if p.endswith('/comments'):
        g=G.get(p.split('/')[2]);
        if not g:return route.fulfill(status=404,headers=H,json={})
        if q.method=='POST':
            if mode.get('muet'):return route.fulfill(status=403,headers=H,json={})
            g.setdefault('com',[]).append({'body':json.loads(q.post_data)['body'],'created_at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'id':len(g.get('com',[]))+1,'user':{'login':qui if mode.get('comptes') else mode.get('login','x')}});return route.fulfill(status=201,headers=H,json={})
        return route.fulfill(headers=H,json=g.get('com',[]))
    i=p.split('/')[-1]
    if q.method in('POST','PATCH'):
        b=json.loads(q.post_data);sent.append(q.post_data)
        if mode.get('carte') and 'appsport-carte.json' in b['files']:return route.fulfill(status=500,headers=H,json={})
        if q.method=='POST':
            assert b['public'] is False or list(b['files'])==['appsport-joueurs.json'];i=('%032x'%(len(G)+1+seq[0]));G[i]={'files':{},'de':qui,'pub':b['public']}
        elif i not in G:return route.fulfill(status=404,headers=H,json={})
        seq[0]+=1;G[i]['files'].update(b['files']);G[i]['v']=str(seq[0]);time.sleep(mode.get('lent',0))
    if i not in G:return route.fulfill(status=404,headers=H,json={})
    if q.method=='DELETE':del G[i];return route.fulfill(status=204,headers=H)
    route.fulfill(headers=H,json={'id':i,'owner':{'login':G[i].get('de','x') if mode.get('comptes') else 'x'},'files':{k:{'content':v['content'],'truncated':False} for k,v in G[i]['files'].items()},'history':[{'version':G[i]['v']}]})
def until(pg,js,t=9000):
    for _ in range(t//100):
        if pg.evaluate(js):return
        pg.wait_for_timeout(100)
    raise AssertionError('attente : '+js+' / '+pg.locator('#toast').inner_text())
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    def phone(seed=True):
        cx=b.new_context(viewport={'width':390,'height':844},locale='fr-FR',timezone_id='Europe/Paris',service_workers='block');cx.route('https://api.github.com/**',gh);pg=cx.new_page();pg.on('pageerror',lambda e:(_ for _ in()).throw(e));pg.goto(U);pg.wait_for_selector('form')
        if seed:pg.evaluate(SEED);pg.goto(U+'?s#/qg');pg.wait_for_selector('.splash')
        return pg
    st=lambda pg:pg.evaluate("import('./js/store.js').then(d=>d.get('state'))");go=lambda pg,h:(pg.evaluate(f"location.hash='#/{h}'"),pg.wait_for_timeout(200))
    def run(pg,km,m,day=None):
        pg.click('nav .go');pg.click('[data-a=cardio][data-x=run]');pg.fill('[name=km]',km);pg.fill('[name=m]',m)
        if day:pg.fill('[name=date]',day)
        pg.click('.sheet .bt.p');pg.wait_for_selector('.scene');pg.click('.scene .bt');pg.wait_for_timeout(100)
    cle=lambda pg:pg.evaluate("import('./js/sync.js').then(y=>y.rescue())");ferme=lambda pg:(pg.click('.sheet header [data-a=close]'),pg.wait_for_timeout(100))
    def sync(pg):go(pg,'profil');pg.click('[data-a=syncform]');pg.fill('[name=token]',JETON);pg.click('.sheet .bt.p');pg.wait_for_selector('.sheet [data-a=copykey]',timeout=9000);k=cle(pg);ferme(pg);return k
    def retrouve(pg,k):pg.click('[data-a=restore]');pg.fill('[name=token]',k);pg.click('.sheet .bt.p');pg.wait_for_selector('.splash',timeout=9000);pg.wait_for_timeout(300)
    def zero(pg):go(pg,'profil');pg.click('[data-a=askreset]');pg.click('[data-a=reset]');until(pg,"/remises à zéro/.test(document.querySelector('#toast').textContent)");pg.wait_for_timeout(150)
    def push(pg):go(pg,'profil');pg.click('[data-a=backup]');until(pg,"document.querySelector('#toast').textContent==='Sauvegarde envoyée'");pg.wait_for_timeout(150)
    ok=lambda n:print('ok',n)
    # --- interface
    a=phone();go(a,'modele/ul-H1');a.fill('[data-x="ul-H1,1,hi"]','15');a.keyboard.press('Tab');e=st(a)['routines'][0]['ex'][1];assert (e['lo'],e['hi'])==(6,15);a.fill('[data-x="ul-H1,1,lo"]','20');a.keyboard.press('Tab');e=st(a)['routines'][0]['ex'][1];assert (e['lo'],e['hi'])==(20,20);ok('fourchette de reps')
    go(a,'qg');a.click('[data-a=exam]');a.click('.sheet .bt.p');run(a,'8','34','2025-01-10');assert st(a)['game']['rank']==2;ok('examen : sortie ancienne refusée')
    go(a,'seances');a.click('[data-a=start][data-x=ul-H1]');a.wait_for_selector('.set');a.fill('[data-x="0,0,k"]','60');a.fill('[data-x="0,0,r"]','8');a.click('[data-a=check][data-x="0,0"]');a.fill('[data-x="0,1,r"]','8')
    for _ in range(2):a.click('[data-a=finish]');a.wait_for_selector('[data-a=finishforce]');a.click('.two [data-a=close]')
    a.click('[data-a=rest][data-x="15"]');a.click('[data-a=finish]');a.click('[data-a=finishforce]');a.wait_for_selector('.scene');a.click('.scene .bt');n=len(st(a)['sessions']);assert st(a)['sessions'][-1]['ex'][0]['sets'].__len__()==1;ok('séries non cochées signalées à chaque fois')
    a.go_back();a.wait_for_timeout(300);assert 'seance/' not in a.url and not a.url.endswith('#/seance');ok('bouton Retour après une séance')
    sid=st(a)['sessions'][-1]['id'];go(a,'detail/'+sid);a.click('[data-a=editsess]');a.click('[data-a=addex]');a.click('[data-a=pick] >> nth=0');a.click('[data-a=canceledit]');a.wait_for_timeout(300);assert a.url.endswith('detail/'+sid);ok('annuler une modification')
    with a.expect_download() as dl:go(a,'profil');a.click('[data-a=export]')
    dl.value.save_as('/tmp/exp.json');go(a,'detail/'+sid);a.click('[data-a=askdel]');a.click('[data-a=delitem]');assert len(st(a)['sessions'])==n-1
    go(a,'profil')
    with a.expect_file_chooser() as fc:a.click('[data-a=import]')
    fc.value.set_files('/tmp/exp.json');a.wait_for_timeout(400);assert len(st(a)['sessions'])==n;ok('importer récupère une séance supprimée')
    evil=json.load(open('/tmp/exp.json'));evil['profile'].update(hrmax='<button data-a=wipe>x',birth='<b>');evil['plan']={'0':'run'};evil['friends']=[{}];json.dump(evil,open('/tmp/evil.json','w'))
    with a.expect_file_chooser() as fc:a.click('[data-a=import]')
    fc.value.set_files('/tmp/evil.json');a.wait_for_timeout(300);a.reload();a.wait_for_selector('#app .win');assert a.locator('[data-a=wipe]').count()==0
    for h in('qg','arene','profil','planning'):go(a,h);assert a.locator('.top,.splash').count()
    ok('fichier importé piégé sans effet')
    # --- sauvegarde, deux téléphones
    G.clear();sent.clear();a=phone();k0=sync(a);a.wait_for_timeout(300);assert len(G)==2;allsent=''.join(sent);assert k0.startswith('AppSport1.') and not any(x in allsent for x in('github_pat','AppSport1','Haut du corps','"bw"','KingPo"}'));ok('activation avec le jeton seul, envoi chiffré sans jeton, ni clé, ni données lisibles')
    c=phone(False);c.click('[data-a=restore]')
    for faux,txt in(('bonjour','ni une clé'),(k0[:60],'incomplète')):c.fill('[name=token]',faux);c.click('.sheet .bt.p');until(c,f"document.querySelector('#toast').textContent.includes('{txt}')")
    ferme(c);retrouve(c,' '+k0[:50]+'\n'+k0[50:]);s=st(c);assert s['profile']['name']=='KingPo' and s['plan'] and len(s['sessions'])==len(st(a)['sessions']) and not c.locator('.sheet').count();ok('restauration sur un autre téléphone avec la clé')
    c.wait_for_timeout(1000);run(a,'5','28');run(c,'6','33');push(a);push(c);push(a);k=lambda x:sorted(q['km'] for q in st(x)['cardio']);assert k(a)==k(c) and 5 in k(a) and 6 in k(a) and len(k(a))==len({q['id'] for q in st(a)['cardio']});ok('deux téléphones fusionnés sans perte ni doublon')
    i=[q['id'] for q in st(a)['cardio'] if q['km']==5][0];go(a,'sortie/'+i);a.click('[data-a=askdel]');a.click('[data-a=delitem]');push(a);push(c);assert 5 not in k(c);ok('suppression propagée')
    mode['lent']=.8;go(a,'profil');a.evaluate("document.querySelector('[data-a=bug]').remove()");run(a,'3','17');a.evaluate("window.dispatchEvent(new Event('online'))");a.wait_for_timeout(300);run(a,'4','23');mode['lent']=0;a.wait_for_timeout(2500);push(a);push(c);assert 4 in k(c) and 3 in k(c);ok('activité notée pendant un envoi')
    mode['carte']=1;run(a,'7','40');go(a,'profil');a.click('[data-a=backup]');a.wait_for_selector('#toast.bad.show');mode.clear();before=len(sent);push(a);assert any('appsport-carte' in x for x in sent[before:]);ok('carte de classement renvoyée après un échec')
    old=[i for i,g in G.items() if 'appsport-sauvegarde.json' in g['files']][0];del G[old];push(a);push(c);push(a);assert sum('appsport-sauvegarde.json' in g['files'] for g in G.values())==1;ok('sauvegarde GitHub effacée : une seule est recréée')
    for s_,txt in((401,'expiré'),(403,'droit')):
        mode['status']=s_;go(a,'profil');a.click('[data-a=backup]');until(a,f"document.querySelector('#toast').textContent.includes('{txt}')");mode.clear()
    push(a);ok('erreurs GitHub expliquées')
    live=a.evaluate("import('./js/sync.js').then(y=>y.liveCode())");d=phone();go(d,'arene');d.click('[data-x=amis]');d.click('[data-a=addfriend]');d.fill('[name=code]',live);d.click('.sheet .bt.p');d.wait_for_timeout(500);print('   amis :',d.locator('.lb').count());ok('ami par code qui se met à jour')
    # --- remise à zéro
    G.clear();mode.clear();a=phone();k0=sync(a);c=phone(False);retrouve(c,k0);n=len(st(a)['sessions']);assert n and len(st(c)['sessions'])==n
    zero(a);s=st(a);assert not s['sessions'] and not s['cardio'] and s['game']['rank']==0 and s['zero'] and len(s['quests'])<=1 and s['profile']['name']=='KingPo' and s['plan'] and s['routines'] and s['measures'] and a.url.endswith('#/qg');ok('remise à zéro : stats effacées, profil et programme gardés')
    run(c,'9','50');push(c);assert [q['km'] for q in st(c)['cardio']]==[9] and not st(c)['sessions'] and st(c)['game']['rank']==0;push(a);assert [q['km'] for q in st(a)['cardio']]==[9] and not st(a)['sessions'];ok('un autre téléphone ne ramène rien d\'ancien et garde ce qui est noté après')
    go(a,'profil');a.click('[data-a=askwipe]');a.click('[data-a=wipe]');a.wait_for_selector('[data-a=restore]');a.wait_for_timeout(300);assert not st(a);retrouve(a,k0);s=st(a);assert not s['sessions'] and [q['km'] for q in s['cardio']]==[9] and s['profile']['name']=='KingPo';ok('téléphone effacé puis restauré : les anciennes stats ne reviennent pas')
    go(c,'profil');mode['coupe']=1;run(c,'2','12');zero(c);assert 'suivra' in c.locator('#toast').inner_text();mode.clear();push(c);d=phone(False);retrouve(d,k0);assert not st(d)['cardio'] and st(d)['profile']['name']=='KingPo';ok('remise à zéro hors ligne, envoyée au retour du réseau')
    d=phone();n=len(st(d)['sessions']);rang=st(d)['game']['rank'];zero(d);assert not st(d)['sessions'];run(d,'3','15');go(d,'profil');d.click('[data-a=snaps]');d.click('.sheet [data-x^=avant-]');d.click('[data-a=dosnap]');d.wait_for_timeout(300);assert len(st(d)['sessions'])==n and st(d)['game']['rank']==rang and rang;ok('retour à la copie d\'avant la remise à zéro')
    G.clear();a=phone();k0=sync(a);c=phone(False);retrouve(c,k0);zero(a);push(c);assert not st(c)['sessions'];go(a,'profil');a.click('[data-a=snaps]');a.click('.sheet [data-x^=avant-]');a.click('[data-a=dosnap]');push(a);push(c);assert len(st(a)['sessions'])==n and len(st(c)['sessions'])==n;ok('retour en arrière envoyé aussi à l\'autre téléphone')
    # --- clé de secours et connexions plus anciennes
    a.evaluate("""async()=>{const D=await import('./js/store.js');const s=await D.get('sync');delete s.siv;delete s.sct;delete s.kept;await D.set('sync',s)}""");go(a,'qg');a.reload();a.wait_for_selector('.splash');a.wait_for_timeout(500);assert cle(a) is None;a.click('.lk[data-a=mykey]');a.click('[data-a=makekey]');a.wait_for_selector('.sheet [data-a=copykey]',timeout=9000);k1=cle(a);assert k1 and k1!=k0;ferme(a)
    run(c,'4','20');go(c,'profil');c.click('[data-a=backup]');until(c,"/incorrecte/.test(document.querySelector('#toast').textContent)");d=phone(False);retrouve(d,k1);assert len(st(d)['sessions'])==n and 4 not in [q['km'] for q in st(d)['cardio']];ok('clé créée pour une ancienne connexion, l\'ancien accès ne peut plus rien écraser')
    go(c,'profil');c.click('#app [data-a=restore]');c.fill('[name=token]',k1);c.click('.sheet .bt.p');until(c,"/Données retrouvées/.test(document.querySelector('#toast').textContent)");push(a);assert all(4 in [q['km'] for q in st(x)['cardio']] and len(st(x)['sessions'])==n for x in(a,c));ok('l\'autre téléphone reprend avec la nouvelle clé, sans perdre ce qu\'il avait noté')
    G.clear();a=phone();a.evaluate("""async(j)=>{const Y=await import('./js/sync.js'),D=await import('./js/store.js');await Y.connect(j,'phrase secrete longue',await D.get('state'));await Y.push(await D.get('state'),()=>({}))}""",JETON);assert any('appsport-sauvegarde.json' in g['files'] for g in G.values())
    d=phone(False);d.click('[data-a=restore]');d.fill('[name=token]',JETON);d.click('.sheet .bt.p');d.wait_for_selector('[name=pass]');d.fill('[name=pass]','mauvaise phrase !!');d.click('.sheet .bt.p');until(d,"/incorrecte/.test(document.querySelector('#toast').textContent)");d.fill('[name=pass]','phrase secrete longue');d.click('.sheet .bt.p');d.wait_for_selector('.sheet [data-a=copykey]',timeout=9000);assert len(st(d)['sessions'])==n;k2=cle(d);ferme(d);e=phone(False);retrouve(e,k2);assert len(st(e)['sessions'])==n;ok('ancienne sauvegarde ouverte avec sa phrase, puis avec une seule clé')
    e=phone();zero(e);go(e,'profil');e.click('[data-a=syncform]');e.fill('[name=token]',JETON);e.click('.sheet .bt.p');e.wait_for_selector('[data-a=askneuf]');e.click('[data-a=askneuf]');e.click('[data-a=neuf]');e.wait_for_selector('.sheet [data-a=copykey]',timeout=9000);k3=cle(e);ferme(e);assert sum('appsport-sauvegarde.json' in g['files'] for g in G.values())==1;d=phone(False);retrouve(d,k3);assert not st(d)['sessions'];ok('phrase oubliée : nouvelle sauvegarde à la place de l\'ancienne')
    mode.update(status=401,sauf='Bearer github_pat_NOUVEAUNOUVEAU');go(e,'profil');e.click('[data-a=backup]');until(e,"document.querySelector('#toast').textContent.includes('expiré')");e.click('[data-a=syncform]');e.fill('[name=token]','github_pat_NOUVEAUNOUVEAU');e.click('.sheet .bt.p');e.wait_for_selector('.sheet [data-a=copykey]',timeout=9000);k4=cle(e);assert k4!=k3;ferme(e);assert 'Tout est sauvegardé' in e.locator('#app').inner_text();d=phone(False);retrouve(d,k4);ok('jeton expiré : on le remplace, rien d\'autre à refaire')
    d=phone(False);d.click('[data-a=restore]');d.fill('[name=token]',k3);d.click('.sheet .bt.p');until(d,"/expiré/.test(document.querySelector('.sheet h2')?.textContent||'')");d.fill('[name=token]','github_pat_NOUVEAUNOUVEAU');d.click('.sheet .bt.p');d.wait_for_selector('.splash',timeout=9000);assert st(d)['profile']['name']=='KingPo';mode.clear();ok('vieille clé au jeton expiré : un nouveau jeton suffit, sans phrase')
    G.clear();mode['lecture']=1;d=phone();go(d,'profil');d.click('[data-a=syncform]');d.fill('[name=token]',JETON);d.click('.sheet .bt.p');until(d,"document.querySelector('#toast').textContent.includes('droit')");assert d.locator('.sheet').count() and not d.evaluate("import('./js/sync.js').then(y=>y.status().on)");mode.clear();ok('jeton sans le bon droit : refusé tout de suite')
    d.fill('[name=token]',JETON);d.click('.sheet .bt.p');d.wait_for_selector('.sheet [data-a=copykey]',timeout=9000);k5=cle(d);ferme(d);e=phone(False);e.evaluate("k=>{Object.defineProperty(navigator,'credentials',{value:{get:async()=>({password:k}),store:async()=>{}},configurable:true})}",k5);e.click('[data-a=restore]');e.wait_for_selector('.splash',timeout=9000);assert len(st(e)['sessions'])==n;ok('clé prise dans les mots de passe : un seul geste')
    go(d,'profil');d.click('[data-a=askwipe]');d.click('[data-a=wipeall]');d.wait_for_selector('[data-a=restore]',timeout=9000);assert not G and not st(d);ok('tout effacer, sauvegarde comprise')
    # --- ajout d'ami dans les deux sens
    def joueur(nom,pid,sauve=True):
        global G
        pg=phone();pg.evaluate("async([n,i])=>{const D=await import('./js/store.js');const s=await D.get('state');s.profile.name=n;s.profile.pid=i;s.friends=[];await D.set('state',s)}",[nom,pid]);go(pg,'qg');pg.reload();pg.wait_for_selector('.splash')
        if sauve:
            mode['compte neuf']=1;sync(pg);pg.wait_for_timeout(300);mode.pop('compte neuf',0)
        return pg
    G.clear();mode.clear();seq[0]=1000
    noms=lambda pg:sorted(f['card']['n'] for f in st(pg)['friends']);code=lambda pg:pg.evaluate("import('./js/sync.js').then(y=>y.liveCode())")
    def ajoute(pg,c_):go(pg,'arene');pg.click('[data-x=amis]');pg.click('[data-a=addfriend]');pg.fill('[name=code]',c_);pg.click('.sheet .bt.p')
    def rouvre(pg):go(pg,'qg');pg.reload();pg.wait_for_selector('.splash');pg.wait_for_timeout(1200)
    a=joueur('Alice','alicealice');b1=joueur('Bruno','brunobruno');assert code(a)!=code(b1);ajoute(b1,code(a));until(b1,"/prochaine ouverture/.test(document.querySelector('#toast').textContent)");assert noms(b1)==['Alice'] and noms(a)==[];rouvre(a);assert noms(a)==['Bruno'] and "t'a ajouté" in a.locator('#toast').inner_text();rouvre(a);assert noms(a)==['Bruno'];ok('un seul ajout suffit, les deux sont amis')
    n0=sum(len(g.get('com',[])) for g in G.values());rouvre(b1);rouvre(a);assert sum(len(g.get('com',[])) for g in G.values())==n0;ok('pas de message en boucle')
    a.wait_for_timeout(1100);go(a,'arene');a.click('[data-x=amis]');a.click('[data-a=friend]');a.click('[data-a=unfriend]');rouvre(a);rouvre(b1);rouvre(a);assert noms(a)==[];ok('ami retiré : il ne revient pas tout seul');a.wait_for_timeout(1100)
    ajoute(b1,code(a));until(b1,"/prochaine ouverture/.test(document.querySelector('#toast').textContent)");rouvre(a);assert noms(a)==['Bruno'];ok('ami rajouté : il revient')
    mode['login']='pirate';d=joueur('Dora','doradorado');ajoute(d,code(a));d.wait_for_timeout(600);mode.clear();rouvre(a);assert noms(a)==['Bruno'];ok('carte déposée par un autre compte : refusée')
    mode['muet']=1;d=joueur('Emma','emmaemmaem');ajoute(d,code(b1));d.wait_for_selector('.sheet [data-a=sharecode]');assert '#ami=G.' in d.locator('.sheet [data-a=sharecode]').get_attribute('data-x');ferme(d);mode.clear();rouvre(d);rouvre(b1);assert noms(b1)==['Alice','Emma'];ok('GitHub refuse : lien à renvoyer, puis nouvel essai à l\'ouverture')
    d=joueur('Fred','fredfredfr',False);ajoute(d,code(b1));d.wait_for_selector('.sheet [data-a=sharecode]');assert 'un seul ajout suffit' in d.locator('.sheet').inner_text() and noms(d)==['Bruno'];ferme(d);mode['compte neuf']=1;sync(d);mode.pop('compte neuf',0);d.wait_for_timeout(2500);rouvre(b1);assert 'Fred' in noms(b1);ok('ami sans sauvegarde : ajouté en retour dès qu\'il l\'active')
    go(b1,'profil');assert 'Crédits' not in b1.locator('#app').inner_text()
    # --- raid : inscription, minimum, victoire commune
    G.clear();mode.clear();a=joueur('Alice','alicealice');b1=joueur('Bruno','brunobruno');d=joueur('Dora','doradorado')
    raid=lambda pg:pg.evaluate("async()=>{const D=await import('./js/store.js'),C=await import('./js/core.js');const s=await D.get('state'),e=await(await fetch('data/exercises.json')).json(),m=Object.fromEntries(e.map(x=>[x.id,x]));const k=C.monthKey(Date.now()),d=C.derive(s,i=>m[i]);return {r:s.raid[k]||null,share:C.raidShare(d,k),dmg:d.raidMonth[k]||0,xp:d.xp}}")
    def combats(pg):rouvre(pg);go(pg,'arene');pg.click('[data-x=combats]');pg.wait_for_timeout(500);return pg.locator('.boss').last.inner_text()
    ajoute(b1,code(a));b1.wait_for_timeout(500);ajoute(d,code(a));d.wait_for_timeout(500);rouvre(a);assert noms(a)==['Bruno','Dora'];t=combats(a);assert "M'inscrire" in t and '0 / 2 joueurs actifs' in t
    # vie fixée pour que chacun soit à mi-chemin de sa part, quel que soit le jour où le test tourne
    for x in(a,b1):x.evaluate("async()=>{const D=await import('./js/store.js'),C=await import('./js/core.js');const s=await D.get('state'),e=await(await fetch('data/exercises.json')).json(),m=Object.fromEntries(e.map(x=>[x.id,x])),k=C.monthKey(Date.now());s.cardio.push({id:'jour1',date:Date.now()-5e3,sport:'run',km:8,min:45,hr:0});s.hp={[k]:Math.round(C.derive(s,i=>m[i]).raidMonth[k]/C.REG.raidDur/.5)};s.upd=Date.now();await D.set('state',s)}")
    for x in(a,b1):combats(x);x.click('[data-a=joinraid]');x.wait_for_timeout(700);assert raid(x)['r']['in'] and not x.locator('[data-a=joinraid]').count()
    t=combats(a);assert 'Bruno' in t and 'Dora' not in t and '2 joueurs actifs' in t;ok('raid : inscription visible chez l\'ami, un ami non inscrit ne compte pas')
    x0=raid(a)['xp'];part=raid(a);plus=int(part['share']/600)
    for x in(a,b1):
        x.evaluate("async(km)=>{const D=await import('./js/store.js');const s=await D.get('state');for(let i=0;i<4;i++)s.cardio.push({id:'gros'+i,date:Date.now()-1000*i,sport:'run',km:km/4,min:km*1.5,hr:0});s.upd=Date.now();await D.set('state',s)}",plus);rouvre(x)
    t=combats(a);assert raid(a)['r'].get('won') and 'Vaincu ensemble' in t;t=combats(b1);assert 'Vaincu ensemble' in t;assert raid(a)['xp']-x0>1000;ok('raid gagné à deux, chacun reçoit son XP');zero(a);assert not raid(a)['r'];ok('remise à zéro : le raid aussi')
    # --- raids du mois entre tous les joueurs, en janvier : liste commune, groupes, solo, victoire partagée
    G.clear();mode.clear();seq[0]=5000;mode['comptes']=1;heure=[0]
    from datetime import datetime,timedelta;T0=datetime(2027,1,4,9)
    def compte(login,nom,pid,kg,sauve=True):
        cx=b.new_context(viewport={'width':390,'height':844},locale='fr-FR',timezone_id='Europe/Paris',service_workers='block');cx.route('https://api.github.com/**',gh);pg=cx.new_page();pg.on('pageerror',lambda e:(_ for _ in()).throw(e));pg.clock.install(time=T0);pg.goto(U);pg.wait_for_selector('form')
        pg.evaluate("async([n,i,kg])=>{const C=await import('./js/core.js'),D=await import('./js/store.js'),s=C.emptyState();s.profile={...s.profile,name:n,pid:i,on:true,start:1};for(let d=1;d<30;d+=2){const t=new Date(2026,11,d,18).getTime();s.sessions.push({id:'d'+d,start:t,end:t+36e5,name:'Jambes',bw:75,ex:[{id:'Barbell_Squat',sets:[1,2,3,4].map(()=>({k:kg,r:10,done:true}))}]})}s.upd=Date.now();await D.set('state',s)}",[nom,pid,kg]);pg.goto(U+'?s#/qg');pg.wait_for_selector('.splash')
        if sauve:
            go(pg,'profil');pg.click('[data-a=syncform]');pg.fill('[name=token]',JETON+login);pg.click('.sheet .bt.p');pg.wait_for_selector('.sheet [data-a=copykey]',timeout=9000);pg.click('.sheet header [data-a=close]');pg.wait_for_timeout(300)
        return pg
    def jour(pg,n,h=9):pg.clock.set_system_time(T0+timedelta(days=n,hours=h-9))
    def ouvre(pg):go(pg,'qg');pg.reload();pg.wait_for_selector('.splash');pg.wait_for_timeout(1300)
    def raids(pg):ouvre(pg);go(pg,'arene');pg.click('[data-x=combats]');pg.wait_for_timeout(300)
    def seance(pg,d,kg,n=1): # l'app est au repos sur l'accueil, on écrit, puis on recharge
        jour(pg,d,14+n);ouvre(pg)
        pg.evaluate("async([L,kg])=>{const D=await import('./js/store.js');const s=await D.get('state');for(const[t,id]of L)s.sessions.push({id,start:t,end:t+36e5,name:'Jambes',bw:75,ex:[{id:'Barbell_Squat',sets:[1,2,3,4].map(()=>({k:kg,r:10,done:true}))}]});s.upd=Date.now();await D.set('state',s)}",[[[int((T0+timedelta(days=d,hours=1+k)).timestamp()*1000),f's{d}-{k}'] for k in range(n)],kg]);pg.reload();pg.wait_for_selector('.splash');pg.wait_for_timeout(1300)
    rd=lambda pg,r:st(pg)['raids'].get('2027-01',{}).get(str(r));cent=lambda pg:pg.locator('#app').inner_text()
    k=compte('KingP0','Roi','roiroiroi',150);ouvre(k);H=[i for i,g in G.items() if g.get('pub')];assert len(H)==1 and list(G[H[0]]['files'])==['appsport-joueurs.json'];ouvre(k);assert len([1 for g in G.values() if g.get('pub')])==1;ok('liste commune créée une seule fois, sur le compte de l\'app')
    raids(k);assert k.locator('.raidbt').count()==3;mini=[x.split() for x in k.locator('.raidbt').all_inner_texts()];assert [m[0] for m in mini]==['E','B','S'];go(k,'raid/3');assert '2 à 5' in cent(k);go(k,'raid/0');assert '1 à 3' in cent(k)
    go(k,'raid/3');k.click('[data-a=askraid]');t=k.locator('.sheet').inner_text();assert 'publiquement' in t and 'solo' not in t;assert not G[H[0]].get('com');k.click('[data-a=joinnow]');until(k,"!document.querySelector('[data-a=askraid],[data-a=joinnow]')&&!!document.querySelector('[data-a=askquit]')");k.wait_for_timeout(600);assert rd(k,3)['g']==0 and len(G[H[0]]['com'])==1;ok('inscription seulement après accord')
    go(k,'raid/0');assert k.locator('[data-a=askraid]').is_disabled();ok('un seul raid à la fois')
    z=compte('zoe','Zoé','zoezoezoe',150);assert not G[H[0]]['com'][1:];raids(z);assert '1 / 5 joueurs' in cent(z);go(z,'raid/3');assert 'Roi' in cent(z) and 'En attente' in cent(z);z.click('[data-a=askraid]');z.click('[data-a=joinnow]');until(z,"!document.querySelector('[data-a=askraid],[data-a=joinnow]')&&!!document.querySelector('[data-a=askquit]')");z.wait_for_timeout(600);assert rd(z,3)['g']==0 and not st(z)['friends'];ok('raid rejoint sans être amis')
    seance(z,1,150);jour(k,1,20);raids(k);assert 'Zoé' in cent(k) and '2 / 5' in cent(k);n=0
    while not rd(k,3).get('won'):n+=1;assert n<9;seance(k,1+n,150,2)
    assert rd(k,3)['n']==2 and 'Terminé' in (go(k,'arene'),k.click('[data-x=combats]'),k.wait_for_timeout(200),cent(k))[-1];jour(z,2+n,20);ouvre(z);assert rd(z,3).get('won');go(z,'raid/3');assert 'Vaincu' in cent(z) and not z.locator('[data-a=askraid]').count();ok('une seule séance suffit, victoire partagée, raid impossible à refaire')
    s=compte('sam','Sam','samsamsam',150,False);raids(s);go(s,'raid/3');s.click('[data-a=askraid]');assert not s.locator('[data-a=joinsolo]').count() and 'sauvegarde' in s.locator('.sheet').inner_text();s.click('.sheet header [data-a=close]');go(s,'raid/0');s.click('[data-a=askraid]');s.click('[data-a=joinsolo]');until(s,"!document.querySelector('[data-a=askraid],[data-a=joinnow]')&&!!document.querySelector('[data-a=askquit]')");assert rd(s,0)['solo'];n=0
    while not rd(s,0).get('won'):n+=1;assert n<15;seance(s,n,150)
    assert n>=6;ok(f'raid à son rang gagné en solo, sans sauvegarde, en {n} séances')
    go(k,'raid/0');k.click('[data-a=askraid]');k.wait_for_timeout(600);assert rd(k,0) and not k.locator('.sheet').count();go(k,'raid/0');k.click('[data-a=askquit]');k.click('[data-a=quitraid]');k.wait_for_timeout(300);assert rd(k,0)['out'];go(k,'raid/0');assert k.locator('[data-a=askraid]').is_enabled();ok('quitter un raid, puis pouvoir en reprendre un')
    go(z,'profil');z.evaluate("import('./js/sync.js').then(y=>y.erase())");z.wait_for_timeout(800);assert [c_['body']=='' for c_ in G[H[0]]['com']]==[False,True];ok('tout effacer : retiré de la liste commune')
    for g in G.values():
        for x in g['files']:assert x in('appsport-sauvegarde.json','appsport-carte.json','appsport-joueurs.json')
    for i_,g in G.items():
        if 'appsport-carte.json' in g['files']:assert not re.search('bw|sessions|squat',g['files']['appsport-carte.json']['content'],re.I)
    ok('carte publique : ni poids ni séances')
    b.close()
print('TOUT EST BON')
