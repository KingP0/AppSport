"""Génère les boss, img/boss/*.webp. Usage : python3 render_all.py <binaire hero>"""
import subprocess,sys,os
from PIL import Image
B=sys.argv[1];root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..');W,H=720,960
os.makedirs(root+'/img/boss',exist_ok=True)
def ren(k,r,W=W,H=H):
    subprocess.run([B,str(k),str(r),str(W),str(H),'2','/tmp/h.rgba'],check=True)
    return Image.frombytes('RGBA',(W,H),open('/tmp/h.rgba','rb').read())
for b in range(4):ren(2,b).save(f'{root}/img/boss/{b}.webp',quality=84,method=4)
