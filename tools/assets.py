"""Asset archive 0x1CD064 (2626 entries): list, decode, encode. usage: assets.py list | png N OUT"""
import struct,sys
from emu import SRC
ROM=open(SRC[0],'rb').read(); B=0x1cd064; N=2626
u32=lambda a:struct.unpack_from('<I',ROM,a)[0]
OFF=[u32(B+i*4) for i in range(N)]
def unlz(b,n):
    """ECD LZSS: 1 KB ring starting at 0x3BE, flag bits LSB first, 1 = literal; pair = lo, hi2:len6"""
    ring=bytearray(1024); r=0x3be; o=bytearray(); p=0; fl=0
    while len(o)<n:
        fl>>=1
        if p>=len(b): break
        if not fl&0x100: fl=b[p]|0xff00; p+=1
        if p>=len(b): break
        if fl&1:
            c=b[p];p+=1; o.append(c); ring[r]=c; r=(r+1)&1023
        else:
            a=b[p]|(b[p+1]&0xc0)<<2; l=(b[p+1]&63)+3; p+=2
            for k in range(l):
                c=ring[(a+k)&1023]; o.append(c); ring[r]=c; r=(r+1)&1023
    return bytes(o[:n])
def get(i,rom=ROM):
    a=B+struct.unpack_from('<I',rom,B+i*4)[0]
    if rom[a:a+4]==b'ECD\1':
        raw,csz,n=struct.unpack_from('>III',rom,a+4)
        head=rom[a+16:a+16+raw]; return head+unlz(rom[a+16+raw:a+16+csz],n-raw)   # csz includes the raw header bytes; the game stops there
    e=min([o for o in OFF if o>OFF[i]] or [0x3bf8a0]); return rom[a:B+e] if rom is ROM else rom[a:a+0x20000]
def enc(data,raw=8):
    """ECD encoder (greedy). data includes the uncompressed header bytes"""
    s=data[raw:]; hist=bytearray(1024)+b''; o=bytearray(); i=0; n=len(s); buf=bytearray(1024)+s; pos={}
    flags=0;bit=0;grp=bytearray()
    def flush():
        nonlocal flags,bit,grp
        o.append(flags); o.extend(grp); flags=0;bit=0;grp=bytearray()
    while i<n:
        best=0;ba=0; key=bytes(s[i:i+3])
        if len(key)==3:
            for j in reversed(pos.get(key,[])):
                if i-j>1024-66: break
                l=3
                while l<66 and i+l<n and s[j+l]==s[i+l]: l+=1
                if l>best: best=l;ba=j
                if l==66: break
        if best>=3:
            a=(0x3be+ba)&1023; grp+=bytes([a&255,(a>>2)&0xc0|(best-3)]); st=best
        else: flags|=1<<bit; grp.append(s[i]); st=1
        bit+=1
        for k in range(i,i+st):
            if k+3<=n: pos.setdefault(bytes(s[k:k+3]),[]).append(k)
        i+=st
        if bit==8: flush()
    if bit: flush()
    body=bytes(o); assert unlz(body,n)==bytes(s)
    return b'ECD\1'+struct.pack('>III',raw,raw+len(body),len(data))+data[:raw]+body
def img(i,pal=None):
    """IMG entry -> (w,h in tiles, list of rows of colour indexes)"""
    d=get(i); assert d[:3]==b'IMG'; bpp=8 if d[4] else 4; w,h=d[5],d[6]; t=d[8:]
    px=[[0]*(w*8) for _ in range(h*8)]
    for k in range(w*h):
        for y in range(8):
            for x in range(8):
                if bpp==4:
                    q=k*32+y*4+x//2
                    if q>=len(t): continue
                    v=t[q]>>(4*(x&1))&15
                else:
                    q=k*64+y*8+x
                    if q>=len(t): continue
                    v=t[q]
                px[k//w*8+y][k%w*8+x]=v
    return w,h,px
def palette(i):
    d=get(i); assert d[:3]==b'PLT'; n=struct.unpack_from('<H',d,4)[0]
    return [tuple(((c>>s)&31)*255//31 for s in (0,5,10)) for c in struct.unpack_from('<%dH'%n,d,8)]
def frames(i,d=None):
    """PAT entry -> [[(attr,x,y,tile,w,h in tiles)]]. attr bits: 0-1 log2 w, 2-3 log2 h, 4-7 OBJ size/shape,
    8 hflip, 9 vflip, 13 position present. tile: 10-bit index on a 32-wide 2-D sheet + palette bits"""
    d=d or get(i); n=struct.unpack_from('<H',d,4)[0]; F=[]
    for o in struct.unpack_from('<%dI'%n,d,8):
        c=struct.unpack_from('<H',d,o)[0]; o+=2; L=[]
        for _ in range(c):
            a=struct.unpack_from('<H',d,o)[0]; o+=2; x=y=0
            if a&0x2000: x,y=struct.unpack_from('<hh',d,o); o+=4
            t=struct.unpack_from('<H',d,o)[0]; o+=2
            L.append((a,x,y,t,1<<(a&3),1<<(a>>2&3)))
        F.append(L)
    return F
def pat(F):
    """inverse of frames()"""
    b=bytearray(); off=[]
    for L in F:
        off.append(8+4*len(F)+len(b)); b+=struct.pack('<H',len(L))
        for a,x,y,t,*_ in L:
            b+=struct.pack('<H',a)
            if a&0x2000: b+=struct.pack('<hh',x,y)
            b+=struct.pack('<H',t)
    return b'PAT\0'+struct.pack('<HH',len(F),0)+struct.pack('<%dI'%len(F),*off)+bytes(b)
def kind(i): return get(i)[:3].decode('latin1')
if __name__=='__main__':
    if sys.argv[1]=='list':
        for i in range(N):
            d=get(i); print(i,'%06X'%(B+OFF[i]),d[:3],len(d),tuple(d[4:8]))
