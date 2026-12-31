"""Redraws every image that contains Japanese lettering. build() -> {asset id: new decoded bytes}.
Run directly to write before/after previews to work/ui/."""
import sys,struct,os
from PIL import Image,ImageDraw,ImageFont
from assets import *
from emu import ROOT
FD=ROOT+'/tools/font/'
F10=ImageFont.truetype(FD+'fusion10/fusion-pixel-10px-proportional-latin.otf',10)
BAR=lambda s:ImageFont.truetype(FD+'barlow/BarlowSemiCondensed-BoldItalic.ttf',s)
SIZE={(4,2):0x2066,(2,2):0x2015,(1,2):0x2084,(4,4):0x202A,(2,4):0x20A9,(1,4):0x2098,(4,1):0x2052,(2,1):0x2041,(1,1):0x2000}
def mask(t,font=F10,bold=0,thr=128):
    """text -> list of rows of 0/1, cropped horizontally only"""
    w=int(font.getlength(t))+40; im=Image.new('L',(w,64),0); d=ImageDraw.Draw(im)
    if font is F10: d.fontmode='1'
    x=8
    for ch in t if bold and font is F10 else [t]:
        d.text((x,8),ch,255,font=font); x+=int(font.getlength(ch))+1
    im=im.point(lambda v:255 if v>=thr else 0)
    x0,y0,x1,y1=im.getbbox(); W=x1-x0+(1 if bold else 0)
    ref=8 if font is F10 else y0; H=14 if font is F10 else y1-y0
    return [[int(bool(im.getpixel((x0+x,ref+y)) if x0+x<w else 0) or (bold and x>0 and bool(im.getpixel((x0+x-1,ref+y))))) for x in range(W)] for y in range(H)]
def double(m): return [[v for v in r for _ in(0,1)] for r in m for _ in(0,1)]
def split(w):
    """tile width -> list of piece widths"""
    r=[]
    while w:
        k=4 if w>=4 else 2 if w>=2 else 1; r.append(k); w-=k
    return r
class Sheet:
    def __init__(s,ii,pi,grow=0):
        s.ii,s.pi=ii,pi; s.w,s.h,s.px=img(ii); s.F=frames(pi); s.head=get(ii)[:8]; s.free=set(); s.words=[]; s.cache={}
        if grow:   # sheets sit on a 32-column VRAM grid; a sibling sheet in the same slot already uses all 32 columns
            s.px=[r+[0]*((grow-s.w)*8) for r in s.px]; s.free={(x,y) for x in range(s.w,grow) for y in range(s.h)}; s.w=grow; s.head=s.head[:5]+bytes([grow])+s.head[6:]
        s.extra=b''
    def word(s,tiles,**k):
        """register: consecutive pieces with these tile numbers -> new text"""
        s.words.append((tuple(tiles),k))
    def alloc(s,w,h=2):
        for y in range(s.h-h+1):
            for x in range(s.w-w+1):
                r={(x+i,y+j) for i in range(w) for j in range(h)}
                if r<=s.free: s.free-=r; return x,y
        return None
    def run(s):
        s.words.sort(key=lambda t:-len(t[0])); hits=[]; used=set()
        for f,L in enumerate(s.F):
            i=0; N=[]
            while i<len(L):
                for T,k in s.words:
                    if tuple(c[3]&1023 for c in L[i:i+len(T)])==T:
                        N.append(('w',T,k,L[i:i+len(T)])); i+=len(T); break
                else: N.append(L[i]); i+=1
            hits.append(N)
        seen={n[1] for N in hits for n in N if n[0]=='w'}
        for T,k in s.words:
            assert T in seen,(s.ii,[hex(t) for t in T],'not found')
        keep={(((c[3]&31)+x),((c[3]&1023)>>5)+y) for N in hits for c in N if c[0]!='w' for x in range(c[4]) for y in range(c[5])}
        orig=[r[:] for r in s.px]
        for N in hits:
            for n in N:
                if n[0]=='w':
                    for c in n[3]: s.free|={((c[3]&31)+x,((c[3]&1023)>>5)+y) for x in range(c[4]) for y in range(c[5])}
        s.free-=keep; s.free={(x,y) for x,y in s.free if x<s.w and y<s.h}
        for x,y in s.free:
            for q in range(8): s.px[y*8+q][x*8:x*8+8]=[0]*8
        for f,N in enumerate(hits):
            out=[]
            for n in N:
                if n[0]!='w':
                    out.append((n[0],n[1]+getattr(s,'shift',{}).get(n[3]&1023,0))+n[2:]); continue
                _,T,k,P=n; key=(T,k['t']) 
                X0=min(c[1] for c in P); Y0=min(c[2] for c in P); X1=max(c[1]+c[4]*8 for c in P)
                parts=[k] if 'draw' in k else [dict(k,t=q) for q in k['t'].split('|')]
                got=[s.place(q,orig,P) for q in parts]; mw=sum(g[0] for g in got)+4*(len(got)-1); a=k.get('a','l')
                x=X0 if a=='l' else X1-mw if a=='r' else (X0+X1-mw)//2
                x+=k.get('dx',0); pal=P[0][3]&0xf000
                for gw,mh,pcs in got:
                    for px,t,pw in pcs: out.append((SIZE[pw,mh],x+px,Y0+k.get('dy',0),t|pal,pw,mh))
                    x+=gw+4
            s.F[f]=out
        for f,n in getattr(s,'wide',{}).items(): s.F[f]=widen(s.F[f],n)
        return s
    def place(s,k,orig,P):
        """draw one word once per sheet; returns (pixel width, tile height, [(x, tile, tile width)])"""
        key=(k['t'],k.get('bold',0))
        if key not in s.cache:
            m=k['draw'](k,orig,P) if 'draw' in k else plain(k)
            pcs=[]; x=0; todo=split((len(m[0])+7)//8)
            while todo:
                pw=todo.pop(0); at=s.alloc(pw,len(m)//8)
                if not at:
                    if pw==1: raise RuntimeError('sheet %d: no room for %s, free %d tiles, placed %s'%(s.ii,k['t'],len(s.free),[(q[0],v[0]) for q,v in s.cache.items()]))
                    todo[:0]=[pw//2,pw//2]; continue
                tx,ty=at
                for yy,r in enumerate(m):
                    for xx in range(pw*8): s.px[ty*8+yy][tx*8+xx]=r[x*8+xx] if x*8+xx<len(r) else 0
                pcs.append((x*8,ty*32+tx,pw)); x+=pw
            s.cache[key]=(len(m[0]),len(m)//8,pcs)
        return s.cache[key]
    def result(s):
        t=bytearray(32*s.w*s.h)
        for y,r in enumerate(s.px):
            for x,v in enumerate(r): t[((y>>3)*s.w+(x>>3))*32+(y&7)*4+((x&7)>>1)]|=v<<(4*(x&1))
        return {s.ii:s.head+bytes(t)+s.extra,s.pi:pat(s.F)}
def widen(L,n):
    """lengthen a title pill by n*16 px: pieces 44 (body), 8+21 (end cap), 60/42 (shadow)"""
    o=[]
    for c in L:
        t=c[3]&1023
        if c[2] in(-80,-64) and t in(8,0x21,0x42) and c[1]<0: o.append((c[0],c[1]+16*n)+c[2:])
        else: o.append(c)
        if t==0x44:
            for i in range(n):
                o.append((SIZE[2,2],-56+16*i,-80,0x46,2,2)); o.append((SIZE[2,1],-56+16*i,-64,0x60,2,1))
    return o
def plain(k):
    m=mask(k['t'],bold=k.get('bold',0)); c=k.get('c',7); top=k.get('top',0)
    W=len(m[0])+k.get('sh',0); o=[[0]*W for _ in range(16)]
    for y,r in enumerate(m):
        for x,v in enumerate(r):
            if v:
                if k.get('sh') and y+top+1<16: o[y+top+1][x+1]=k['shc']
    for y,r in enumerate(m):
        for x,v in enumerate(r):
            if v and y+top<16: o[y+top][x]=c
    return o
def bar(k,px,P):
    """R-button caption: white text on the black strip of the original"""
    c=max(P,key=lambda q:q[1]); sx=(c[3]&31)*8+c[4]*8-1; sy=((c[3]&1023)>>5)*8; W=k['w']
    o=[[7 if px[sy+y][sx]==7 else 0]*W for y in range(16)]
    m=mask(k['t']); assert len(m[0])+1<=W,(k['t'],len(m[0]))
    for y,r in enumerate(m):
        for x,v in enumerate(r):
            if v: o[y+k.get('top',2)][x+(W-len(m[0])+1)//2]=9
    return o
def inpaint(k,px,P):
    """keep the original plate, remove the dark lettering and write new text on it"""
    x0=min(c[1] for c in P); W=max(c[1]+c[4]*8 for c in P)-x0; o=[[0]*W for _ in range(16)]
    for c in P:
        for y in range(16):
            for x in range(c[4]*8): o[y][c[1]-x0+x]=px[((c[3]&1023)>>5)*8+y][(c[3]&31)*8+x]
    lo,hi=k['span']
    for y in range(16):
        if 'plate' in k: o[y]=[px[k['plate']//32*8+y][0]]*W; continue
        g=[v for v in o[y][lo:hi] if v in k['bg']]
        src=[(x,o[y][x]) for x in range(W) if o[y][x] in k['bg']]
        for x in range(lo,hi):
            if o[y][x] not in k['bg'] and src: o[y][x]=min(src,key=lambda t:abs(t[0]-x))[1]
    m=mask(k['t'],bold=k.get('bold',0)); X=(lo+hi-len(m[0]))//2+k.get('ox',0)
    for y,r in enumerate(m):
        for x,v in enumerate(r):
            if v: o[y+k.get('top',2)][X+x]=k['c']
    return o
def outline(k,px,P):
    m=mask(k['t'],bold=k.get('bold',0)); W=len(m[0])+2; o=[[0]*W for _ in range(16)]; top=k.get('top',2)
    for y,r in enumerate(m):
        for x,v in enumerate(r):
            if v:
                for a in(-1,0,1):
                    for b in(-1,0,1):
                        if 0<=y+top+a<16: o[y+top+a][x+1+b]=k['oc']
    for y,r in enumerate(m):
        for x,v in enumerate(r):
            if v: o[y+top][x+1]=k['c']
    return o
def bigword(k,px,P):
    m=[r for r in double(mask(k['t'])) if any(r)]; W=(len(m[0])+9)//8*8; o=[[0]*W for _ in range(32)]; H=len(m); y0=(32-H)//2; x0=1
    assert len(m[0])+2<=W,(k['t'],len(m[0]),W)
    for dx,dy,c in [(a,b,3) for a in(-1,0,1) for b in(-1,0,1)]+[(0,0,1)]:
        for y,r in enumerate(m):
            for x,v in enumerate(r):
                if v: o[y0+y+dy][x0+x+dx]=c
    return o
def sprites():
    out={}
    def done(s): out.update(s.run().result())
    H=dict(bold=1,a='c')
    s=Sheet(560,562,32); s.shift={0x12:16}
    s.word([0xA,0xE],t='Our Forces',bold=1,a='c'); s.word([0x4A,0x4E],t='System',**H)
    s.word([0x14,0x18,0x1A],t='Switch',draw=bar,w=40,a='r'); s.word([0x50,0x52],t='Name'); s.word([0x57,0x59],t='Crew'); s.word([0x53],t='HP'); s.word([0x55],t='EN'); done(s)
    s=Sheet(564,566)
    s.word([0xA,0xE,0x51],t='Weapons',bold=1,a='c'); s.word([0x48,0x4A],t='Attack',dx=-6); s.word([0x4B,0x4D],t='Range',dx=-2); s.word([0x4E,0x50],t='Hit%')
    s.run()
    for f in(12,13): s.F[f][1]=(0x21a9,26)+s.F[f][1][2:4]+(2,4)     # 'Demo' button: 6 px wider to the right
    for f in(14,15): s.F[f][0]=(s.F[f][0][0],-1)+s.F[f][0][2:]      # its ON/OFF icon: 1 px left
    out.update(s.result())
    s=Sheet(568,570,32); s.shift={4:8}
    s.word([6,0xA,0xC],t='Crew Info',draw=bar,w=48,a='r'); s.word([0xA,0xC,0x44],t='Unit Info',draw=bar,w=48,a='r')
    s.word([0xD,0xF],t='Attack',dx=-6); s.word([0x48,0x4A],t='Range',dx=-2); s.word([0x4B,0x4D],t='Hit%'); s.word([0x4E,0x50],t='Budget',dx=-6); done(s)
    s=Sheet(572,574,32); s.wide={21:1,24:2}
    s.word([0x140,0x144],t='War Room',**H)
    for t,n in (([0x145,0x149],'Unit|Status'),([0x151,0x149],'Crew|Status'),([0x180,0x184],'Save|Data'),([0x180,0x188],'Load|Data')): s.word(t,t=n,**H)
    s.word([0x145,0x14D],t='Upgrade|Units',bold=1,dx=2); s.word([0x155,0x14D],t='Upgrade|Weapons',bold=1,dx=2)
    s.word([0xD4,0xD8],t='Support',dx=3); s.word([0xD1,0xD3],t='Budget',dx=-4)
    s.word([0x96,0x9A,0x9C,0x91,0x95],t='START: Next Mission',a='r',dx=6)
    s.word([0x86],t='Status',a='c'); s.word([0xC6],t='Upgrade',a='c'); s.word([0x8A,0x8E,0x90],t='System',a='c',dx=-3,dy=-2)
    for t,n in (([0x100,0x102],'Units'),([0x104,0x106],'Crew'),([0x108,0x10A],'Weapons'),([0x10C,0x10E],'Settings')): s.word(t,t=n,a='c',c=3,dx=-2 if n in('Settings','Weapons') else 0)
    s.word([0x110,0x112],t='Database',a='c',c=3,dx=-1)
    s.word([0x114,0x116,0x117,0x119],t='Save',a='c',c=3,dy=6); s.word([0x114,0x116,0x11A,0x11C],t='Load',a='c',c=3,dy=6)
    s.word([0xCA,0xCC],t='Name'); s.word([0xCD],t='HP'); s.word([0xCF],t='EN'); done(s)
    s=Sheet(576,578); s.word([0x4A,0x4E,0x50],t='Launch',a='r',bold=1,dx=-10)
    s.word([0xB,0xF,0x13],t='Status',draw=rbar,w=56,a='r'); s.word([0x14,0x16],t='Crew'); s.word([0x17,0x19],t='Unit'); done(s)
    s=Sheet(580,582,32)
    # engine.py leaves the small icons off these four buttons, so the whole word fits (button middle = 28 px, sprite x = 24)
    for t,n in (([0,2],'Attack'),([3,5],'Evade'),([0x40,0x42],'Counter'),([0x43,0x45],'Defend')): s.word(t,t=n,a='c',dx=-8)
    s.word([6],t='Demo')
    s.word([8,0x46],t='Start Battle',a='c'); done(s)
    s=Sheet(678,681); s.word([0x40,0x44,0x48],t='Stage Select',a='c',bold=1); done(s)
    s=Sheet(921,923)
    s.word([0,4],t='MISSION',draw=bigword,a='r',dx=4); s.word([0xC,8],t='CLEAR',draw=bigword,dx=14)
    s.word([0x10,0x14],t='FAILED',draw=bigword,dx=14); s.word([0x18,0x1C],t='END',draw=bigword,dx=14); done(s)
    s=Sheet(924,926)
    s.word([4,8,0xC,0x10],t='Allied Phase',draw=inpaint,span=(0,128),plate=0,c=1,bold=1)
    s.word([0x44,0x48,0x4C,0x50],t='Enemy Phase',draw=inpaint,span=(0,128),plate=64,c=1,bold=1); done(s)
    s=Sheet(2472,2474); s.word([0,0x40],t='1st Strike!',draw=outline,c=1,oc=5,bold=0,a='c'); done(s)
    s=Sheet(2569,2571); T=dict(c=1,sh=1,shc=11)
    s.word([0x1F,0x1B,0x17,0x13,0],t='\u00a92004 Rocket Company',a='c',**T); s.word([0,0x12,0xE,0xA,6,2],t='\u00a91966,1967,1971 Tsuburaya Prod.',a='c',**T)
    s.word([0x4E,0x4C,0x48,0x44,0x40],t='Press START',a='c',**T)
    s.word([0x5C,0x58],t='Continue',a='r',**T); s.word([0x57,0x55],t='Load',dx=4,**T); s.word([0x53,0x4F],t='New Game',**T); done(s)
    s=Sheet(317,320)
    s.word([0x13,0x17,0x1B],t='Database',bold=1,draw=inpaint,span=(3,87),bg=(1,2,3,4),c=7); s.run(); banners(s); out.update(s.result())
    return out
def banners(s):
    """encyclopedia tabs: word piece + shared blank columns + shared arrow head"""
    p=s.px
    for y in range(32,48):
        for x in range(48,64):
            if p[y][x] in(8,9,10): p[y][x]=11
    for y in range(32,48):
        for x in list(range(0,48))+list(range(64,144)): p[y][x]=12 if y==47 else 11
    # columns: 0-5 Monsters, 6-7 arrow, 8 blank, 10-13 Mecha, 14-17 Crew
    for t,cx in (('Monsters',0),('Mecha',10),('Crew',14)):
        for y,r in enumerate(mask(t)):
            for x,v in enumerate(r):
                if v: p[34+y][cx*8+4+x]=8
    def piece(x,t,w,pal): return (SIZE[w,2],x,0,t|pal,w,2)
    for f in range(1,7):
        pal=s.F[f][0][3]&0xf000; g=(f-1)//2
        s.F[f]=([piece(0,0x80,4,pal),piece(32,0x84,2,pal)] if g==0 else [piece(0,0x8A if g==1 else 0x8E,4,pal),piece(32,0x88,1,pal),piece(40,0x88,1,pal)])+[piece(48,0x86,2,pal)]
def rbar(k,px,P):
    b=[[0]*k['w'] for _ in range(16)]
    c=P[0]
    for y in range(16):
        for x in range(16): b[y][x]=px[((c[3]&1023)>>5)*8+y][(c[3]&31)*8+x]
    r=bar(dict(k,w=k['w']-16),px,P)
    for y in range(16): b[y][16:]=r[y]
    return b
def two(k,px,P):
    a,b=(mask(t) for t in k['t'].split('|')); W=max(len(a[0]),len(b[0])); o=[[0]*W for _ in range(32)]
    for m,y0 in((a,0),(b,10)):
        x0=(W-len(m[0]))//2
        for y,r in enumerate(m):
            for x,v in enumerate(r):
                if v: o[y0+y][x0+x]=3
    return o
CARDS={323:'Ultra Operation|No. 1',325:'Shoot the|Invaders',327:'The Lawless|Monster Zone',329:'My Home|Is Earth',331:'The Prince|of Monsters',
333:'The Forbidden|Words',335:'The Little Hero',337:'Farewell,|Ultraman',339:'The Invisible|Challenger',341:'The Targeted|Town',343:'Android Zero|Directive',
345:'The Suspicious|Neighbor',347:'The Man Who|Came from V3',349:'Westward,|Ultra Guard',351:'The Seven|Assassination Plan',353:'The Greatest|Invasion Ever',
355:'All Monsters|Attack',357:'Two Giant Monsters|Attack Tokyo',359:'Tsunami Monsters:|Tokyo Peril!',361:'Enter|Ultraseven!',363:'The Great Ultra|Suicide Mission',
365:'Between Devil|and Angel...',367:'Ultraman Dies|at Sunset',369:'The Five|Ultra Oaths',371:'Brothers from|Another Planet',373:'Underground|Go! Go! Go!',
375:'Ambassador of|the Nonmalt',377:"We'll Take|the Earth!",379:'Revenge of|Alien Baltan Jr.',381:"For Mankind's|Freedom and Joy"}
def cards():
    out={}
    for i,t in CARDS.items():
        L=t.split('|'); W=208; o=[[0]*W for _ in range(64)]; ms=[double(mask(x)) for x in L]; wd=max(len(m[0]) for m in ms)
        assert wd<=200,(t,wd)
        for n,m in enumerate(ms):
            w=len(m[0]); y0=(4 if n==0 else 34) if len(L)>1 else 20       # every row starts at the same height, so baselines agree
            x0=(W-w)//2 if len(L)==1 else (W-wd)//2-min(12,(W-wd)//2-2) if n==0 else (W+wd)//2-w+min(12,(W-wd)//2-2)
            for c,rad in ((1,1),(2,0)):                    # black outline, then white: some backgrounds are bright yellow
                for y,r in enumerate(m):
                    for q,v in enumerate(r):
                        if v:
                            for a in range(-rad,rad+1):
                                for b in range(-rad,rad+1):
                                    if 0<=y0+y+a<64 and (c==2 or o[y0+y+a][x0+q+b]!=2): o[y0+y+a][x0+q+b]=c
        out[i]=b'IMG\0\0'+bytes([26,8,0])+tiles(o)
        out[i+1]=pat([[(0x203F,-104,-32,0,8,8),(0x203F,-40,-32,8,8,8),(0x203F,24,-32,16,8,8),(0x20A9,88,-32,24,2,4),(0x20A9,88,0,0x98,2,4)]])
    return out
def tiles(o):
    b=bytearray()
    for ty in range(0,len(o),8):
        for tx in range(0,len(o[0]),8):
            for y in range(8):
                r=o[ty+y][tx:tx+8]; b+=bytes(r[i]|r[i+1]<<4 for i in range(0,8,2))
    return bytes(b)
MICRO={'A':'757755','T':'722222','K':'556655','C':'744447','R':'757655','D':'655556','E':'746447','F':'746444','V':'555552'}
def small():
    """battle icons (623) and the MISS! popup (848)"""
    w,h,p=img(623)
    for t,x0 in (('ATK',88),('CTR',104),('DEF',120),('EVD',136)):
        box=5 if t=='ATK' else 1
        for y in range(1,14):
            for x in range(x0+2,x0+15): 
                if p[y][x]!=10: p[y][x]=box
        for y in range(14,16):
            for x in range(x0+1,x0+16):
                if p[y][x]==4: p[y][x]=box
        for i,c in enumerate(t):
            for y,n in enumerate(MICRO[c]):
                for yy in ((y,) if y not in(1,4) else (y,)):
                    for b in range(3):
                        if int(n)>>(2-b)&1: p[4+yy][x0+2+i*4+b]=4
    a={623:get(623)[:8]+tiles(p)}
    w,h,p=img(848); G=['1000101011101110100','1101101010001000100','1010101011101110100','1000101000100010000','1000101011101110100']
    for y in range(24,32):
        for x in range(72,96): p[y][x]=0
    for c in(1,7):
        for y,r in enumerate(G):
            for x,v in enumerate(r):
                if v=='1':
                    for dy,dx in ([(a,b) for a in(-1,0,1) for b in(-1,0,1)] if c==1 else [(0,0)]): p[25+y+dy][74+x+dx]=c
    a[848]=get(848)[:8]+tiles(p); return a
def dedupe(o,limit,W):
    """rows of pixels -> (tile bytes, map) with tile 0 blank"""
    T=[bytes(32)]; M=[]
    for ty in range(0,len(o),8):
        for tx in range(0,len(o[0]),8):
            t=tiles([r[tx:tx+8] for r in o[ty:ty+8]])
            if t not in T: T.append(t)
            M.append(T.index(t))
    assert len(T)<=limit,(len(T),limit)
    # BG sheets are loaded into a 32-column grid
    return T,[k//W*32+k%W for k in M]
def copyright2():
    o=[[0]*240 for _ in range(32)]
    for t,y0 in (('\u00a92004 Rocket Company',1),('\u00a91966,1967,1971,1972 Tsuburaya Prod.',17)):
        m=mask(t); x0=(240-len(m[0]))//2; x0-=x0%8
        for q,c in((1,C2[1]),(0,C2[0])):
            for y,r in enumerate(m):
                for x,v in enumerate(r):
                    if v and y0+y+q<32: o[y0+y+q][x0+x+q]=c
    T,M=dedupe(o,76,19); T+=[bytes(32)]*(76-len(T))
    s=get(2624); return {2622:get(2622)[:8]+b''.join(T),2624:s[:8]+struct.pack('<120H',*M)}
C2=(1,11)
def tactics():
    """unused early logo; same palette: find white/red from the original"""
    w,h,p=img(2492); from collections import Counter
    pal=palette(2493); c=Counter(v for r in p for v in r if v); W=max(c,key=lambda v:(sum(pal[v]),0)); R=max(c,key=lambda v:(pal[v][0]-pal[v][1]))
    o=[[0]*240 for _ in range(160)]
    for t,y0 in (('ULTRAMAN',24),('TACTICS',82)):
        m=mask(t,BAR(50)); x0=(240-len(m[0]))//2
        for col,rad in((R,3),(W,0)):
            for y,r in enumerate(m):
                for x,v in enumerate(r):
                    if v:
                        for a in range(-rad,rad+1):
                            for b in range(-rad,rad+1):
                                if a*a+b*b<=rad*rad+1: o[y0+y+a][x0+x+b]=col
    return {2492:get(2492)[:8]+tiles(o)}
def logo_rgb():
    """original logo as (240x80 list of colour or None)"""
    w,h,px=img(2561); d=get(2568); m=struct.unpack_from('<330H',d,8); P=palette(2564)
    o=[[None]*240 for _ in range(80)]
    for k,t in enumerate(m[30:]):
        n=t&1023
        for y in range(8):
            for x in range(8):
                v=px[n//32*8+y][n%32*8+x] if n%32<30 and n//32<10 else 0
                if v: o[k//30*8+y][k%30*8+x]=P[(t>>12)*16+v]
    return o
def squeeze(t,W,H):
    f=BAR(240); b=f.getbbox(t); im=Image.new('L',(b[2]-b[0],b[3]-b[1]),0); ImageDraw.Draw(im).text((-b[0],-b[1]),t,255,font=f)
    im=im.crop(im.getbbox()).resize((W,H),Image.LANCZOS); return [[int(im.getpixel((x,y))>=128) for x in range(W)] for y in range(H)]
def logo_en():
    src=logo_rgb(); im=Image.new('RGBA',(240,80),(0,0,0,0))
    def grow(m,r):
        H,W=len(m)+2*r,len(m[0])+2*r; o=[[0]*W for _ in range(H)]
        for y,q in enumerate(m):
            for x,v in enumerate(q):
                if v:
                    for a in range(-r,r+1):
                        for b in range(-r,r+1):
                            if a*a+b*b<=r*r+1: o[y+r+a][x+r+b]=1
        return o
    parts=[squeeze('ULTRA',102,42),squeeze('GUARD',112,42)]; gap=8; S=232-gap
    W=sum(len(m[0]) for m in parts); assert W<=S,(W,S)
    x=(240-W-gap)//2+1; y0=9; pos=[(x,parts[0]),(x+len(parts[0][0])+gap,parts[1])]
    px=im.load()
    for rad,col,dx,dy in((5,(20,20,40),1,2),(5,None,0,0),(3,(255,255,255),0,0),(1,(30,10,20),0,0)):
        for n,(X,m) in enumerate(pos):
            c=col or ((200,20,40),(30,60,170))[n]
            for y,q in enumerate(grow(m,rad)):
                for xx,v in enumerate(q):
                    a,b=X-rad+xx+dx,y0-rad+y+dy
                    if v and 0<=a<240 and 0<=b<80: px[a,b]=c+(255,)
    for n,(X,m) in enumerate(pos):
        H=len(m)
        for y,q in enumerate(m):
            for xx,v in enumerate(q):
                if not v: continue
                k=y/(H-1); s=((xx+(H-y)*0.6)%46)/46            # vertical chrome plus diagonal glint
                L=0.95-0.75*k/0.48 if k<0.48 else 0.35+0.55*(k-0.48)/0.52
                if s<0.16: L=min(1,L+0.35)
                edge=y==0 or not m[y-1][xx] or xx==0 or not q[xx-1]
                if edge: L=1
                lo,md,hi=((90,0,16),(222,30,50),(255,215,220)) if n==0 else ((8,24,90),(30,110,205),(205,240,255))
                c=tuple(int(a+(b-a)*L*2) if L<0.5 else int(b+(e-b)*(L*2-1)) for a,b,e in zip(lo,md,hi))
                px[X+xx,y0+y]=c+(255,)
    for y in range(56,80):                                      # keep the original MONSTER ATTACK
        for x in range(37,203):
            if src[y][x] and not(y<59 and px[x,y][3]): px[x,y]=src[y][x]+(255,)
    for y in range(8):
        for x in range(8): px[x,y]=(0,0,0,0)
    return im
def logo():
    im=logo_en(); P=palette(2564); banks=[P[b*16:b*16+16] for b in range(12)]
    m=list(struct.unpack_from('<330H',get(2568),8)); o=[[0]*240 for _ in range(80)]; err=0
    dist=lambda a,b:2*(a[0]-b[0])**2+4*(a[1]-b[1])**2+3*(a[2]-b[2])**2
    for ty in range(10):
        for tx in range(30):
            q=[im.getpixel((tx*8+x,ty*8+y)) for y in range(8) for x in range(8)]; best=None
            for b,B_ in enumerate(banks):
                r=[]; e=0
                for c in q:
                    if not c[3]: r.append(0); continue
                    d,i=min((dist(c,B_[i]),i) for i in range(1,16)); r.append(i); e+=d
                if best is None or e<best[0]: best=(e,b,r)
            err+=best[0]
            for k,v in enumerate(best[2]): o[ty*8+k//8][tx*8+k%8]=v
            m[30+ty*30+tx]=ty*32+tx|best[1]<<12 if any(best[2]) else 0   # unused tiles are overwritten by other data
    # tile 0 also fills the blank first row, so its picture must stay empty
    assert not any(o[y][x] for y in range(8) for x in range(8))
    return {2561:get(2561)[:8]+tiles(o),2568:get(2568)[:8]+struct.pack('<330H',*m)}
def build():
    r={}
    for f in (sprites,cards,small,copyright2,tactics,logo): r.update(f())
    return r
