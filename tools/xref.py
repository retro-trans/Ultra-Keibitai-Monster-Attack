"""Find BL callers and literal references. usage: xref.py ADDR..."""
import sys,struct
from emu import SRC
d=open(SRC[0],'rb').read(); END=0x56000
def bl_target(i):
    a,b=struct.unpack_from('<HH',d,i)
    if a>>11==0x1e and b>>11==0x1f:
        o=((a&0x7ff)<<12)|((b&0x7ff)<<1)
        if o&0x400000:o-=0x800000
        return 0x8000000+i+4+o
_calls=None
def calls():
    global _calls
    if _calls is None:
        _calls={}
        for i in range(0,END,2):
            t=bl_target(i)
            if t:_calls.setdefault(t,[]).append(0x8000000+i)
    return _calls
def lits(v,end=0x5ba078): 
    p=struct.pack('<I',v); o=[]; i=d.find(p)
    while 0<=i<end:
        if i%4==0:o.append(0x8000000+i)
        i=d.find(p,i+1)
    return o
def func(a):
    """start of the function containing a (last push {..lr})"""
    i=(a&0x1ffffff)&~1
    while i>0:
        h=struct.unpack_from('<H',d,i)[0]
        if h&0xff00==0xb500:return 0x8000000+i
        i-=2
if __name__=='__main__':
    for x in sys.argv[1:]:
        a=int(x,16); print('%08X'%a,'bl:',['%X@%X'%(c,func(c)) for c in calls().get(a,[])],'lit:',['%X'%l for l in lits(a)+lits(a|1)])
