"""Headless GBA driver (ctypes over tools/gbacore/gba.dll). See docs/debug_tools.md."""
import ctypes as C, struct, glob, os, zlib
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC=glob.glob(os.path.join(ROOT,'work','source','*(Japan).gba'))
KEY=dict(A=1,B=2,SELECT=4,START=8,RIGHT=16,LEFT=32,UP=64,DOWN=128,R=256,L=512)
class Emu:
    def __init__(s,rom=None):
        s.l=C.CDLL(os.path.join(ROOT,'tools','gbacore','gba.dll'))
        for f in ('state','frame','wlogp','ringbuf'): getattr(s.l,f).restype=C.c_void_p
        for f in ('reg','rmem','ringpos','frameno'): getattr(s.l,f).restype=C.c_uint32
        s.l.rmem.argtypes=[C.c_uint32,C.c_int]; s.l.wmem.argtypes=[C.c_uint32,C.c_uint32,C.c_int]
        s.l.setreg.argtypes=[C.c_int,C.c_uint32]
        s.load(rom or SRC[0]); s.bp=[]; s.onbp=None
        s.l.reset(0)
    def load(s,rom):
        d=rom if isinstance(rom,(bytes,bytearray)) else open(rom,'rb').read()
        s.rom=bytes(d); s.l.init(s.rom,len(s.rom))
    def frames(s,n=1,keys=0):
        """Run n frames. On a breakpoint calls s.onbp(emu,pc); truthy return stops."""
        s.l.keys(keys)
        for _ in range(n):
            while s.l.run():
                if s.onbp and s.onbp(s,s.l.reg(15)): return s.l.reg(15)
        return 0
    def press(s,k,hold=4,rel=8):
        m=0
        for x in k.split('+'): m|=KEY[x]
        s.frames(hold,m); return s.frames(rel,0)
    def setbp(s,l,cb=None):
        a=(C.c_uint32*max(1,len(l)))(*l); s.l.setbps(a,len(l)); s.onbp=cb
    def reg(s,i): return s.l.reg(i)
    def mem(s,a,n): return bytes(s.l.rmem(a+i,1) for i in range(n))
    def u32(s,a): return s.l.rmem(a,4)
    def u16(s,a): return s.l.rmem(a,2)
    def w32(s,a,v): s.l.wmem(a,v,4)
    def w16(s,a,v): s.l.wmem(a,v,2)
    def img(s):
        b=C.string_at(s.l.frame(),240*160*4); return Image.frombuffer('RGBA',(240,160),b,'raw','RGBA',0,1).convert('RGB')
    def shot(s,p,scale=1):
        i=s.img(); (i.resize((240*scale,160*scale),0) if scale>1 else i).save(p); return p
    def save(s,p=None):
        b=C.string_at(s.l.state(),s.l.state_size())
        if p: open(p,'wb').write(zlib.compress(b,1))
        return b
    def restore(s,b):
        if isinstance(b,str): b=zlib.decompress(open(b,'rb').read())
        C.memmove(s.l.state(),b,len(b))
    def watch(s,lo,hi,rw=3,i=0): s.l.watch(i,C.c_uint32(lo),C.c_uint32(hi),rw)
    def wlog(s):
        n=s.l.wlogn(); b=C.string_at(s.l.wlogp(),n*24); s.l.wclr()
        return [struct.unpack_from('<6I',b,i*24) for i in range(n)]
def sheet(imgs,cols,path,scale=1):
    w,h=240*scale,160*scale; rows=(len(imgs)+cols-1)//cols
    o=Image.new('RGB',(cols*(w+4),rows*(h+4)),(255,0,255))
    for i,m in enumerate(imgs): o.paste(m.resize((w,h),0),((i%cols)*(w+4),(i//cols)*(h+4)))
    o.save(path); return path
