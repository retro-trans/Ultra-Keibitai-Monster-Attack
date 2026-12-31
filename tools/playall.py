"""playall.py WORKER NWORKERS FRAMES SECONDS [right] : play every script part of the English build with A pressed all the time
and log which relocated lines were drawn (work/shots/all*.json, with "right" alt*.json: RIGHT before each A, so the
second answer of every choice is taken). coverage.py sums the logs. Run the workers side by side."""
import sys,json,time;sys.path.insert(0,'tools');
from part import *; import engine
T=open(SRC[0],'rb').read()
sym=engine.patch(bytearray(T)); RES=sym['resolve']
def parts(s):
    p=struct.unpack_from('<I',T,0x19c3b8+s*4)[0]&0xffffff; r=[]
    while True:
        v=struct.unpack_from('<h',T,p)[0]
        if r and v==0: return len(r)
        r.append(v); p+=2
if __name__=='__main__':
    w,n,lim=map(int,sys.argv[1:4]); alt='right' in sys.argv; jobs=[(s,p) for s in range(1,31) for p in range(parts(s))][w::n]; out={}; t0=time.time()
    for s,p in jobs:
        if time.time()-t0>float(sys.argv[4]): print('time',len(out),'/',len(jobs)); break
        e=begin(s,p); seen=[]; last=[0]; ss=set()
        def cb(em,pc):
            a=em.reg(0)
            if em.l.rmem(a,1)==8:
                x=(em.l.rmem(a+1,1)-0x80)+96*(em.l.rmem(a+2,1)-0x80); last[0]=f
                if x not in ss: ss.add(x); seen.append(x)
            return 0
        f=0; e.setbp([RES],cb); im=None
        while f<lim and f-last[0]<700: alt and (e.frames(3,16),e.frames(2,0)); e.frames(3,1); e.frames(9-5*alt,0); f+=12
        pc=e.reg(15); ok=0x3000000<=pc<0x3008000 or 0x8000000<=pc<0x8800000 or pc<0x4000
        out['%d.%d'%(s,p)]=dict(seen=seen,frames=f,ok=ok)
    json.dump(out,open('work/shots/%s%d.json'%('alt' if alt else 'all',w),'w'))
