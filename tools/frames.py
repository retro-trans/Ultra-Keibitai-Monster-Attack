"""frames.py RUN NAME[:FROM-TO] ... : put frames of playtest routes side by side in RUN/x1.png"""
import sys,json
from PIL import Image,ImageDraw
sys.path.insert(0,__file__.replace('\\','/').rsplit('/',1)[0])
from emu import ROOT
R=ROOT+'/work/playtests/'+sys.argv[1]; L=[]
for a in sys.argv[2:]:
    n,_,r=a.partition(':'); j=json.load(open(R+'/frames/%s.json'%n,encoding='utf8')); k=len(j['route'])
    x,_,y=(r or '0-999').partition('-'); L+=[(n,i) for i in range(int(x),min(k,int(y or x)+1))]
    print(n,j['build'],k)
o=Image.new('RGB',(9*244,(len(L)+8)//9*176),(255,0,255)); g=ImageDraw.Draw(o)
for k,(n,i) in enumerate(L):
    o.paste(Image.open(R+'/frames/%s_%02d.png'%(n,i)),(k%9*244,k//9*176+12)); g.text((k%9*244,k//9*176),'%s %d'%(n,i))
o.save(R+'/x1.png')
