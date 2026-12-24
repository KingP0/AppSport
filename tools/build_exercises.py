"""Convertit free-exercise-db (domaine public) vers data/exercises.json et img/ex/*.webp.
Usage : python3 build_exercises.py <dossier free-exercise-db>"""
import json,os,sys
from multiprocessing import Pool
from PIL import Image
SRC=sys.argv[1];HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.join(HERE,'..')
MUS={'chest':'pecs','lats':'dos','middle back':'dos','lower back':'lombaires','shoulders':'epaules','biceps':'biceps','triceps':'triceps','forearms':'avantbras','abdominals':'abdos','quadriceps':'quadriceps','hamstrings':'ischios','glutes':'fessiers','calves':'mollets','traps':'trapezes','adductors':'adducteurs','abductors':'fessiers','neck':'trapezes'}
EQ={'body only':'corps','barbell':'barre','dumbbell':'halteres','cable':'poulie','machine':'machine','kettlebells':'kettlebell','bands':'elastique','medicine ball':'autre','exercise ball':'autre','foam roll':'autre','e-z curl bar':'barre','other':'autre',None:'autre'}
LV={'beginner':1,'intermediate':2,'expert':3}
def img(t):
    a,b=t
    if not os.path.exists(b):
        im=Image.open(a).convert('RGB');im.thumbnail((420,420),Image.LANCZOS);im.save(b,quality=58,method=4)
def main():
    db={x['id']:x for x in json.load(open(SRC+'/dist/exercises.json',encoding='utf8'))}
    os.makedirs(ROOT+'/img/ex',exist_ok=True);os.makedirs(ROOT+'/data',exist_ok=True);fr={}
    for l in open(HERE+'/exercices_fr.txt',encoding='utf8'):
        if l[0]=='#' or not l.strip():continue
        i,n,r,o,t=l.rstrip('\n').split('|');assert i in db,i;fr[i]=(n,float(r),o,t)
    out,jobs=[],[]
    for i in list(fr)+[k for k in db if k not in fr]:
        x=db[i];e={'id':i,'n':x['name'],'m':list(dict.fromkeys(MUS[m] for m in x['primaryMuscles'])),'q':EQ[x['equipment']],'l':LV[x['level']]}
        s=[m for m in dict.fromkeys(MUS[m] for m in x['secondaryMuscles']) if m not in e['m']]
        if s:e['s']=s
        if x['images']:
            e['i']=1
            for k in(0,1):jobs.append((f"{SRC}/exercises/{x['images'][k]}",f"{ROOT}/img/ex/{i}_{k}.webp"))
        if i in fr:
            n,r,o,t=fr[i];e.update(fr=1,en=x['name'],n=n,c=t)
            if r:e['r']=r
            if 'd' in o:e['d']=1
            if 't' in o:e['t']=1
            if o[0]=='b':e['b']=float(o[1:])
        else:
            e['c']=x['instructions']
            if x['equipment']=='body only':e['b']=.5
            if x['force']=='static' or x['category'] in('stretching','cardio'):e['t']=1
            if x['category']=='stretching':e['st']=1
        out.append(e)
    json.dump(out,open(ROOT+'/data/exercises.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
    with Pool(2) as p:p.map(img,jobs,chunksize=40)
    print(len(out),'exercices dont',len(fr),'en français,',len(jobs),'images')
main()
