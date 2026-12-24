"""Génère img/hero/*.webp, img/boss/*.webp et les icônes. Usage : python3 render_all.py <binaire hero>"""
import subprocess,sys,os
from PIL import Image,ImageDraw,ImageFilter
B=sys.argv[1];root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..');W,H=720,960
os.makedirs(root+'/img/hero',exist_ok=True);os.makedirs(root+'/img/boss',exist_ok=True)
def ren(k,r,W=W,H=H):
    subprocess.run([B,str(k),str(r),str(W),str(H),'2','/tmp/h.rgba'],check=True)
    return Image.frombytes('RGBA',(W,H),open('/tmp/h.rgba','rb').read())
for r in range(8):
    for k,n in((0,'m'),(1,'f')):ren(k,r).save(f'{root}/img/hero/{n}{r}.webp',quality=84,method=4)
for b in range(4):ren(2,b).save(f'{root}/img/boss/{b}.webp',quality=84,method=4)
h=ren(0,5,1200,1600)
bg=Image.new('RGB',(512,512));d=ImageDraw.Draw(bg)
for y in range(512):
    t=y/511;d.line([(0,y),(511,y)],fill=(int(18+60*t),int(12+22*t),int(48+130*t)))
gl=Image.new('RGBA',(512,512));ImageDraw.Draw(gl).ellipse((90,60,422,470),fill=(120,90,255,190));gl=gl.filter(ImageFilter.GaussianBlur(50));bg.paste(gl,(0,0),gl)
box=h.getbbox();cx=600;c=h.crop((cx-250,box[1]-60,cx+250,box[1]+440)).resize((470,470),Image.LANCZOS);bg.paste(c,(21,42),c)
bg.save(root+'/img/icon-512.png');bg.resize((192,192),Image.LANCZOS).save(root+'/img/icon-192.png');bg.resize((180,180),Image.LANCZOS).save(root+'/img/icon-180.png')
