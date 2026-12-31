# showrow.py ID...: jump to the part that shows a record and photograph it (three pages)
import json,glob,sys
ids=sys.argv[1:]; sys.argv=['x']; sys.path.insert(0,'tools'); from coverage import *
from part import begin; import engine
from emu import *
RES=engine.patch(bytearray(open(SRC[0],'rb').read()))['resolve']; im=[]
inv={v:k for k,v in idx.items()}
for i in ids:
    n=inv[i]; w=[k for k,v in O.items() if n in v['seen'] and k[1]=='all']
    if not w: print(i,'unseen'); continue
    s,p=map(int,min(w,key=lambda k:O[k]['seen'].index(n))[0].split('.')); e=begin(s,p); hit=[0]
    def cb(em,pc):
        a=em.reg(0)
        if em.l.rmem(a,1)==8 and (em.l.rmem(a+1,1)-128)+96*(em.l.rmem(a+2,1)-128)==n: hit[0]=1
        return 0
    e.setbp([RES],cb); f=0
    while not hit[0] and f<6000: e.frames(3,1); e.frames(9,0); f+=12
    e.frames(200); im.append(e.img()); e.press('A',3,160); im.append(e.img()); e.press('A',3,160); im.append(e.img())
sheet(im,6,'work/shots/zz.png')
