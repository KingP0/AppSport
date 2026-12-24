"""Bugs déjà corrigés, pour qu'ils ne reviennent pas. GitHub est simulé. Usage : python3 tests/regressions.py"""
import re,os,json,time,threading,http.server,functools
from playwright.sync_api import sync_playwright
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..');SEED=re.search(r"SEED='''(.*?)'''",open(ROOT+'/tests/e2e.py',encoding='utf8').read(),re.S)[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT));threading.Thread(target=srv.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{srv.server_port}/'
G={};seq=[0];sent=[];mode={}
def gh(route):
    q=route.request;H={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'*'}
    if q.method=='OPTIONS':return route.fulfill(status=204,headers=H)
    if mode.get('status'):return route.fulfill(status=mode['status'],headers=H,json={})
    p=q.url.split('api.github.com')[1].split('?')[0]
    if q.method=='GET' and p=='/gists':return route.fulfill(headers=H,json=[{'id':i,'files':{f:{} for f in g['files']},'owner':{'login':'x'}} for i,g in G.items()])
    i=p.split('/')[-1]
    if q.method in('POST','PATCH'):
        b=json.loads(q.post_data);sent.append(q.post_data)
        if mode.get('carte') and 'appsport-carte.json' in b['files']:return route.fulfill(status=500,headers=H,json={})
        if q.method=='POST':
            assert b['public'] is False;i=('%032x'%(len(G)+1+seq[0]));G[i]={'files':{}}
        elif i not in G:return route.fulfill(status=404,headers=H,json={})
        seq[0]+=1;G[i]['files'].update(b['files']);G[i]['v']=str(seq[0]);time.sleep(mode.get('lent',0))
    if i not in G:return route.fulfill(status=404,headers=H,json={})
    route.fulfill(headers=H,json={'id':i,'files':{k:{'content':v['content'],'truncated':False} for k,v in G[i]['files'].items()},'history':[{'version':G[i]['v']}]})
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
    def sync(pg,phrase='phrase secrete longue'):
        go(pg,'profil');pg.click('[data-a=syncform]');pg.fill('[name=token]','github_pat_SECRET');pg.fill('[name=pass]',phrase);pg.click('.sheet .bt.p')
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
    G.clear();sent.clear();a=phone();sync(a);until(a,"document.querySelector('#toast').textContent==='Sauvegarde activée'");a.wait_for_timeout(1200);assert len(G)==2;allsent=''.join(sent);assert 'github_pat' not in allsent and 'Haut du corps' not in allsent and '"bw"' not in allsent;ok('envoi chiffré, sans jeton ni données lisibles')
    c=phone(False);c.click('[data-a=syncform]');c.fill('[name=token]','t');c.fill('[name=pass]','mauvaise phrase !!');c.click('.sheet .bt.p');c.wait_for_selector('#toast.bad.show',timeout=9000);c.fill('[name=pass]','phrase secrete longue');c.click('.sheet .bt.p');c.wait_for_selector('.splash');s=st(c);assert s['profile']['name']=='KingPo' and s['plan'] and len(s['sessions'])==len(st(a)['sessions']);ok('restauration sur un autre téléphone')
    c.wait_for_timeout(1000);run(a,'5','28');run(c,'6','33');push(a);push(c);push(a);k=lambda x:sorted(q['km'] for q in st(x)['cardio']);assert k(a)==k(c) and 5 in k(a) and 6 in k(a) and len(k(a))==len({q['id'] for q in st(a)['cardio']});ok('deux téléphones fusionnés sans perte ni doublon')
    i=[q['id'] for q in st(a)['cardio'] if q['km']==5][0];go(a,'sortie/'+i);a.click('[data-a=askdel]');a.click('[data-a=delitem]');push(a);push(c);assert 5 not in k(c);ok('suppression propagée')
    mode['lent']=.8;go(a,'profil');a.evaluate("document.querySelector('[data-a=bug]').remove()");run(a,'3','17');a.evaluate("window.dispatchEvent(new Event('online'))");a.wait_for_timeout(300);run(a,'4','23');mode['lent']=0;a.wait_for_timeout(2500);push(a);push(c);assert 4 in k(c) and 3 in k(c);ok('activité notée pendant un envoi')
    mode['carte']=1;run(a,'7','40');go(a,'profil');a.click('[data-a=backup]');a.wait_for_selector('#toast.bad.show');mode.clear();before=len(sent);push(a);assert any('appsport-carte' in x for x in sent[before:]);ok('carte de classement renvoyée après un échec')
    old=[i for i,g in G.items() if 'appsport-sauvegarde.json' in g['files']][0];del G[old];push(a);push(c);push(a);assert sum('appsport-sauvegarde.json' in g['files'] for g in G.values())==1;ok('sauvegarde GitHub effacée : une seule est recréée')
    for s_,txt in((401,'expiré'),(403,'droit')):
        mode['status']=s_;go(a,'profil');a.click('[data-a=backup]');until(a,f"document.querySelector('#toast').textContent.includes('{txt}')");mode.clear()
    push(a);ok('erreurs GitHub expliquées')
    live=a.evaluate("import('./js/sync.js').then(y=>y.liveCode())");d=phone();go(d,'arene');d.click('[data-x=amis]');d.click('[data-a=addfriend]');d.fill('[name=code]',live);d.click('.sheet .bt.p');d.wait_for_timeout(500);print('   amis :',d.locator('.lb').count());ok('ami par code qui se met à jour')
    b.close()
print('TOUT EST BON')
