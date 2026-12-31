"""Runtime text-memory checker. Logs every string the game draws with its VRAM range and reports strings that
overwrite tiles of another string that is still on screen.
usage: overlap.py STATE "KEYS"      (KEYS as in warp tools: A B UP ... , '-' = 60 frames, X*n repeats)"""
import sys,struct
from warp import *
RET=(0x80149DA,0x8049A6E,0x8049C34,0x8049CE6)      # return addresses of the four calls to draw()
class Checker:
    def __init__(s,e): s.e=e; s.live={}; s.log=[]; s.hits=[]; s.obj=None; s.pend=[]; e.setbp([a-4 for a in RET]+list(RET),s.cb)
    def text(s,p):
        b=b''
        while len(b)<70:
            c=s.e.l.rmem(p,1)
            if not c: break
            b+=bytes([c]); p+=1
        return b
    def cb(s,e,pc):
        if pc in RET:
            o=s.obj; d=e.u32(o+0x10); n=e.u16(o+0x28); t=s.t; tile=e.u32(o+0xc)
            if 0x6000000<=d<0x6018000 and n:
                s.log.append((d,n,t))
                for (a,m),q in list(s.live.items()):
                    if a<d+n and d<a+m:
                        if a!=d: s.pend.append((d,n,t,a,m,q))
                        del s.live[a,m]
                s.live[d,n]=t
        else: s.obj=e.reg(0); s.t=s.text(e.u32(s.obj))
        return 0
    def check(s,e=None):
        """call once the screen has settled: an overlap counts when both strings are on screen"""
        for h in s.pend:
            lo,hi=max(h[0],h[3]),min(h[0]+h[1],h[3]+h[4])
            if s.shown(h[3],h[4],(lo,hi)) and s.shown(h[0],h[1],(lo,hi)): s.hits.append(h)
        s.pend=[]
    def shown(s,a,m,shared):
        """is a tile of a..a+m outside the shared range referenced by an enabled background map?"""
        e=s.e; dc=e.u16(0x4000000)
        for b in range(4):
            if not dc>>(8+b)&1: continue
            c=e.u16(0x4000008+2*b); cb=0x6000000+(c>>2&3)*0x4000; sb=0x6000000+(c>>8&31)*0x800; big=1<<(((c>>14)&1)+((c>>15)&1))
            T={(q-cb)//32 for q in range(a,a+m,32) if not shared[0]<=q<shared[1] and 0<=(q-cb)//32<1024}
            if T and T&{v&1023 for v in struct.unpack('<%dH'%(1024*big),e.mem(sb,2048*big))}: return True
        return False
def play(e,keys,after=None):
    for x in keys.split():
        k,_,n=x.partition('*')
        for _ in range(int(n or 1)):
            if k=='-': e.frames(60)
            else: e.press(k,4,45)
            if after: after(e)
def show(b): return b.decode('latin1')
if __name__=='__main__':
    e=Emu(rom()); st=sys.argv[1]; e.restore(st if os.path.exists(st) else ROOT+'/work/shots/%s.st'%st); c=Checker(e); play(e,sys.argv[2],c.check); e.frames(60); c.check()
    for h in c.hits: print('OVERLAP %X+%X %r over %X+%X %r'%(h[0],h[1],show(h[2]),h[3],h[4],show(h[5])))
    print(len(c.log),'draws',len(c.hits),'overlaps')
    if '-v' in sys.argv:
        for d,n,t in c.log: print('%X %X %r'%(d,n,show(t)))
