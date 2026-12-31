"""Font simulation. Draws text straight from the outlines and advance widths in the Fusion Pixel font file (not from the
converted glyphs of font.py) and requires the running game to show exactly the same pixels.
fontsim.py glyphs                    every glyph and width in the built ROM against the font file
fontsim.py script WORKER NWORKERS SECONDS [right]
                                     plays every script part; each page of each line that is drawn must equal the simulation
fontsim.py report                    sums the script logs (work/shots/sim*.json)
fontsim.py again                     plays the pages again that the logs list as never matched, without pressing on
fontsim.py screens [NAME...]         cold boots, loads the save of a playtest state, opens the main screens and checks every
                                     string on them. Pictures: work/ui/fontsim/NAME.png, simulation left, game right
A string passes when all its pixels have one colour and no other pixel inside its letter cells has that colour."""
import sys,json,time,glob,os;sys.path.insert(0,__file__.replace('\\','/').rsplit('/',1)[0])
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from PIL import Image
import engine
from emu import ROOT,Emu,SRC
from warp import rom
T=TTFont(ROOT+'/tools/font/fusion10/fusion-pixel-10px-proportional-latin.otf'); CM=T.getBestCmap(); GS=T.getGlyphSet(); U=T['head'].unitsPerEm//10
BASE=9        # pixel row of the first row above the baseline
CODE={0xA1:'\u2026',0xA2:'\u201c',0xA3:'\u201d',0xA4:'\u2019',0xA5:'\u2018',0xA6:'\u2014',0xA7:'\u00e9',0xA8:'\u00a5',0xA9:'%',0xAB:'\u2192',0xAC:'\u00b1',0xAD:'\u2605',0xAE:'\u266a'}
_c={}
def glyph(b):
    """game byte -> (12-row bool array as wide as the advance or the ink, advance), from the outlines"""
    if b in _c: return _c[b]
    blank=b==0xAA; n=CM[ord('0' if blank else CODE.get(b,chr(b)))]; adv=T['hmtx'][n][0]//U; a=np.zeros((12,16),bool)
    pen=DecomposingRecordingPen(GS); GS[n].draw(pen); C=[]
    for op,p in pen.value:
        if op=='moveTo': C.append([p[0]])
        elif op=='lineTo': C[-1].append(p[0])
        elif op not in('closePath','endPath'): raise ValueError(op)
    for y in range(-3,13):
        for x in range(-2,17):
            X,Y=x*U+U//2,y*U+U//2; w=0
            for q in C:
                for (x0,y0),(x1,y1) in zip(q,q[1:]+q[:1]):
                    if x0==x1 and x0>X and min(y0,y1)<Y<max(y0,y1): w+=1 if y1>y0 else -1
            if w and not blank: a[BASE-y,x]=1; assert 0<=x<16 and 0<=BASE-y<12
    _c[b]=a,adv; return _c[b]
def line(bs):
    """bytes -> 12-row bool array"""
    w=sum(glyph(b)[1] for b in bs); o=np.zeros((12,w+16),bool); x=0
    for b in bs: a,v=glyph(b); o[:,x:x+16]|=a; x+=v
    return o[:,:w]
def find(im,m,box=None):
    """im: 160x240 colour numbers. -> (x,y,strict) of the first place that shows m, or None"""
    P=np.argwhere(m)
    if not len(P): return 0,0,True
    h,w=im.shape; y1,x1=P.max(0); y0,x0=P.min(0)
    if y1-y0>=h or x1-x0>=w: return None
    ys,xs=np.mgrid[-y0:h-y1,-x0:w-x1]; ys=ys.ravel(); xs=xs.ravel()
    if box is not None:
        k=(xs>=box[0])&(xs<=box[2])&(ys>=box[1])&(ys<=box[3]); ys,xs=ys[k],xs[k]
    c=im[ys+P[0][0],xs+P[0][1]]
    for i in np.random.RandomState(1).permutation(len(P)):
        k=im[ys+P[i][0],xs+P[i][1]]==c; ys,xs,c=ys[k],xs[k],c[k]
        if not len(ys): return None
    soft=None
    for y,x,q in zip(ys,xs,c):
        Y,X=max(0,y),max(0,x); s=im[Y:y+12,X:x+m.shape[1]]; M=m[Y-y:Y-y+s.shape[0],X-x:X-x+s.shape[1]]
        n=((s==q)&~M).sum()
        if not n: return int(x),int(y),True
        if n<=len(P)//5 and len(P)>=40: soft=soft or (int(x),int(y),False)     # a few stray pixels only: a plain area is no match
    return soft
def page(im,L):
    """all lines of a page: the same left edge, 16 rows apart. -> None, or True when every line passes strictly"""
    a=find(im,L[0])
    if not a: return None
    f=[a]+[find(im,m,(a[0],a[1]+16*n,a[0],a[1]+16*n)) for n,m in enumerate(L[1:],1)]
    return all(q[2] for q in f) if all(f) else None
def pix(e):
    a=np.asarray(e.img()).astype(np.int32); return a[:,:,0]<<16|a[:,:,1]<<8|a[:,:,2]
def glyphs():
    r=open(rom(),'rb').read(); G,W=engine.GLYPH-0x8000000,engine.WIDTH-0x8000000; bad=[]
    codes=list(range(0x20,0x7f))+list(CODE)+[0xAA]
    for b in codes:
        a,v=glyph(b); g=np.array([[bool((r[G+b*24+y*2]<<8|r[G+b*24+y*2+1])&0x8000>>x) for x in range(16)] for y in range(12)])
        if v!=r[W+b] or (a!=g).any(): bad.append((hex(b),CODE.get(b,chr(b)),v,r[W+b]))
    print(os.path.basename(rom()),len(codes),'glyphs and widths checked, different:',bad); return bad
def pool(r,x):
    p=int.from_bytes(r[engine.PTRTAB-0x8000000+x*4:][:4],'little')-0x8000000; q=p
    while r[q]>1: q+=1
    return bytes(r[p:q])
def split(b):
    """text bytes -> pages -> lines; control codes 2-7 end a line, 4 clears the box"""
    P=[]
    for g in b.split(b'\x04'): P.append([l for l in g.replace(b'\x02',b'').replace(b'\x03',b'').split(b'\x05') if l.strip()])
    return [p for p in P if p]
def script(w,n,limit,alt):
    from part import begin
    from playall import parts
    R=open(rom(),'rb').read(); RES=engine.patch(bytearray(open(SRC[0],'rb').read()))['resolve']; t0=time.time()
    jobs=[tuple(map(int,q.split('.'))) for q in ONLY or ['%d.%d'%(s,p) for s in range(1,31) for p in range(parts(s))]][w::n]; out=dict(ok={},soft={},miss={},left=[])
    for s,p in jobs:
        if time.time()-t0>limit: out['left'].append((s,p)); continue
        e=begin(s,p); todo={}; seen=set(); clock=[0,0]
        def cb(em,pc):
            a=em.reg(0)
            if em.l.rmem(a,1)==8:
                x=(em.l.rmem(a+1,1)-128)+96*(em.l.rmem(a+2,1)-128)
                if x not in seen:
                    seen.add(x); clock[1]=clock[0]
                    for i,g in enumerate(split(pool(R,x))): todo[x,i]=[line(l) for l in g]
            return 0
        e.setbp([RES],cb); prev=None; same=0
        while clock[0]<9000 and clock[0]-clock[1]<900:
            for _ in range(14):                                  # let the page finish before the next button press
                e.frames(12); clock[0]+=12
                if not todo:
                    if clock[0]-clock[1]>24: break                # everything drawn so far has matched
                    continue
                im=pix(e)
                for k,L in list(todo.items())[-6:]:
                    f=page(im,L)
                    if f is not None:
                        out['ok' if f else 'soft']['%d.%d'%k]='%d.%d'%(s,p); del todo[k]; clock[1]=clock[0]
                same=same+1 if prev is not None and (im==prev).all() else 0; prev=im
                if same>=3: break
            if alt: e.frames(4,16); e.frames(3,0)
            e.frames(4,1); e.frames(6,0); clock[0]+=10
        for k in todo: out['miss']['%d.%d'%k]='%d.%d'%(s,p)
    json.dump(out,open(ROOT+'/work/shots/sim%s%d.json'%('alt' if alt else '',w),'w')); print(w,{k:len(v) for k,v in out.items()},'%ds'%(time.time()-t0))
ONLY=json.load(open(ROOT+'/work/shots/simparts.txt')) if os.path.exists(ROOT+'/work/shots/simparts.txt') else None     # optional list of parts
def report():
    R=open(rom(),'rb').read(); O=dict(ok={},soft={},miss={}); left=[]
    for f in glob.glob(ROOT+'/work/shots/sim*.json'):
        j=json.load(open(f)); left+=j['left']
        for k in O: O[k].update(j[k])
    soft=set(O['soft'])-set(O['ok']); miss=set(O['miss'])-set(O['ok'])-soft
    print('pages equal to the simulation',len(O['ok']),'| equal, but the picture behind has the text colour',len(soft),'| drawn and never matched',len(miss),'| parts not played',len(left))
    for k in sorted(miss,key=lambda q:tuple(map(int,q.split('.')))):
        x,i=map(int,k.split('.')); print(' ',O['miss'][k],k,[l.decode('latin1') for l in split(pool(R,x))[i]])
def again():
    """pages that report lists as never matched: play up to the line, press nothing more, compare"""
    from part import begin
    R=open(rom(),'rb').read(); RES=engine.patch(bytearray(open(SRC[0],'rb').read()))['resolve']; O={}; ok={}
    F=glob.glob(ROOT+'/work/shots/sim*.json')
    for f in F: j=json.load(open(f)); ok.update(j['ok']); ok.update(j['soft']); O.update(j['miss'])
    for k,part in O.items():
        if k in ok: continue
        x,i=map(int,k.split('.')); L=[line(l) for l in split(pool(R,x))[i]]; e=begin(*map(int,part.split('.'))); hit=[0]; r=None
        def cb(em,pc):
            a=em.reg(0); hit[0]+=em.l.rmem(a,1)==8 and (em.l.rmem(a+1,1)-128)+96*(em.l.rmem(a+2,1)-128)==x; return 0
        e.setbp([RES],cb)
        for n in range(1500):
            e.frames(12)
            if hit[0]:
                f=page(pix(e),L); hit[0]+=1
                if f is not None: r='equal' if f else 'soft'; break
                if hit[0]>30:
                    if hit[0]>30*(i+2): break
                    if hit[0]%30==0: e.press('A',4,6)
            elif n%4==0: e.press('A',4,6)
        print(part,k,r or 'NOT EQUAL')
        if r:
            j=json.load(open(F[0])); j['ok' if r=='equal' else 'soft'][k]=part; json.dump(j,open(F[0],'w'))
RUN=ROOT+'/work/playtests/ultra-keibitai-20261231b/states/'
LOAD='reset w*3 START w START w START w START w RIGHT w A w*3 A w w A w*6 '      # power cycle, then load the save file
WAR={'war_units':'A w A w*3','war_unit_info':'A w A w*3 A w*3','war_unit_weapons':'A w A w*3 A w*3 RIGHT w*2','war_crew':'A w RIGHT w A w*3','war_crew_info':'A w RIGHT w A w*3 A w*3',
 'war_crew_weapons':'A w RIGHT w A w*3 A w*3 RIGHT w*2','upgrade_units':'RIGHT w A w A w*3','upgrade_units_page':'RIGHT w A w A w*3 A w*3','upgrade_weapons':'RIGHT w A w RIGHT w A w*3',
 'upgrade_weapons_page':'RIGHT w A w RIGHT w A w*3 A w*3','settings':'RIGHT w RIGHT w A w A w*3','database':'RIGHT w RIGHT w A w RIGHT w A w*4','database_monsters':'RIGHT w RIGHT w A w RIGHT w A w*4 A w*3',
 'database_monster':'RIGHT w RIGHT w A w RIGHT w A w*4 A w*3 A w*3','database_mecha':'RIGHT w RIGHT w A w RIGHT w A w*4 RIGHT w*2 A w*3','database_craft':'RIGHT w RIGHT w A w RIGHT w A w*4 RIGHT w*2 A w*3 A w*3',
 'database_crew':'RIGHT w RIGHT w A w RIGHT w A w*4 RIGHT w RIGHT w*2 A w*3','save':'RIGHT w RIGHT w A w RIGHT w RIGHT w A w*3','load':'RIGHT w RIGHT w A w RIGHT w RIGHT w RIGHT w A w*3','stage_select':'START w*5'}
def screens(names,save='g2'):
    """each screen from its own power cycle, so no text drawn by an older build can be on it"""
    from overlap import Checker,show
    from uishots import places
    OUT=ROOT+'/work/ui/fontsim/'; os.makedirs(OUT,exist_ok=True); tot=bad=0
    for name in names or WAR:
        e=Emu(rom()); e.restore(RUN+save+'.st')
        def go(keys):
            for t in keys.split():
                k,_,n=t.partition('*')
                for _ in range(int(n or 1)):
                    if k=='reset': e.l.reset(1)
                    elif k=='w': e.frames(60)
                    else: e.press(k,4,40)
        go(LOAD); c=Checker(e); go(WAR[name]); r=check(e,c); tot+=r[0]; bad+=len(r[1]); pair(e.img(),r[2]).save(OUT+name+'.png')
        print(name,r[0],'strings',r[1])
    print('strings',tot,'different',bad)
def check(e,c):
    """every string the game drew and that is on screen -> (count, [problems], [(x,y,mask)])"""
    from overlap import show
    from uishots import places
    im=pix(e); n=0; bad=[]; got=[]
    for (d,size),t in c.live.items():
        if not t.strip(b' \xaa') or any(b>0x7e and b not in CODE and b!=0xAA for b in t): continue
        m=line(t)
        for b,x,y in places(e,d,size):
            n+=1; f=find(im,m,(x-1,y-1,x+8,y+7))
            if f and f[2]: got.append((f[0],f[1],m))
            else: bad.append((show(t),x,y,m.shape[1],'behind has the text colour' if f else 'NOT EQUAL')); f and got.append((f[0],f[1],m))
    return n,bad,got
def pair(im,got,s=3):
    a=np.zeros((160,240),bool)
    for x,y,m in got:
        for r,q in np.argwhere(m):
            if 0<=y+r<160 and 0<=x+q<240: a[y+r,x+q]=1
    o=Image.new('RGB',(484,160),(255,0,255)); o.paste(Image.fromarray((a*255).astype(np.uint8)),(0,0)); o.paste(im,(244,0)); return o.resize((484*s,160*s),0)
if __name__=='__main__':
    m=sys.argv[1]
    if m=='glyphs': sys.exit(bool(glyphs()))
    elif m=='script': script(int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),'right' in sys.argv)
    elif m=='report': report()
    elif m=='again': again()
    elif m=='screens': screens(sys.argv[2:])
