"""session.py RUN STATE|boot OUTSTATE "KEYS" [COLS] : play from a state of a playtest run (work/playtests/RUN/states) and continue.
KEYS: A B UP DOWN LEFT RIGHT L R START SELECT (X*n repeats), '-' = 60 frames, '.' = 15, 'T*n' = n times: let the message
finish, capture, press A. 'cap' = capture now. +NAME after a token archives that frame under NAME (underscores = spaces).
'go:X:Y' = move the map cursor to a tile, 'reset' = power cycle (the cartridge save stays), 'w*n' = n seconds without capture.
'mv:X:Y:X2:Y2:DIR' = move a unit, face DIR and stop at the menu; 'et:X:Y' = end the turn from an empty tile.
'hp:SLOT:VALUE' / 'en:SLOT:VALUE' / 'poke:ADDR:VALUE' (16 bit) and 'pos:X:Y:X2:Y2' (put a unit on another tile) are cheats and are written to the route log.
Writes a numbered contact sheet to RUN/sheet.png and every frame to RUN/frames/OUTSTATE_NN.png. After looking at it:
session.py RUN add OUTSTATE STAGE "NN=label#note" "NN=[B01,before]label#note" ... puts the chosen frames in the gallery. Environment: PT_STAGE = stage name for the gallery."""
import sys,os,subprocess,time;sys.path.insert(0,__file__.replace('\\','/').rsplit('/',1)[0])
from warp import *
from PIL import ImageDraw
import hashlib,json,re
GAL=os.environ.get('PT_GALLERY') or os.path.expanduser('~/.claude/skills/playtest-retro-trans-game/scripts/gallery.py')     # screenshot archiver, not part of this repo
def units(e):
    o=[]
    for i in range(40):
        b=0x2034030+i*0x4c
        if e.u32(b) or e.u32(b+4) or e.u32(b+8):
            u=e.l.rmem(b+14,1); q=0x202F390+u*36
            o.append('#%d id%d side%d (%d,%d) hp%d en%d'%(u,e.l.rmem(q,1),e.l.rmem(b+17,1),e.u16(b+5)//16,e.u16(b+9)//16,e.u16(q+4),e.u16(q+8)))
    return o
def add(run,out,stage,items):
    R=ROOT+'/work/playtests/'+run; info=json.load(open(R+'/frames/%s.json'%out,encoding='utf8'))
    for it in items:
        n,lab=it.split('=',1); m=re.match(r'\[(B\d+),(\w+)\](.*)',lab); x=['--bug',m[1],'--result',m[2]] if m else []
        lab,_,note=(m[3] if m else lab).partition('#')
        r=subprocess.run([sys.executable,GAL,R,'add',R+'/frames/%s_%02d.png'%(out,int(n)),'--stage',stage,'--screen',lab,'--build',info['build'],'--route',info['route'][int(n)][-300:],'--note',note]+x,capture_output=True,text=True)
        print(r.stdout.split('\n')[0] or r.stderr,lab)
def main():
    if sys.argv[2]=='add': return add(sys.argv[1],sys.argv[3],sys.argv[4],sys.argv[5:])
    run,st,out,keys=sys.argv[1:5]; cols=int(sys.argv[5]) if len(sys.argv)>5 else 6
    R=ROOT+'/work/playtests/'+run; os.makedirs(R+'/states',exist_ok=True)
    f=os.environ.get('PT_ROM') or rom(); d=open(f,'rb').read(); 
    build=re.search(r'v([\d.]+)\)',f)[1]+'-'+hashlib.sha1(d).hexdigest()[:8]
    e=Emu(f)
    if st!='boot': e.restore(R+'/states/%s.st'%st)
    im=[];last=[b''];route=[];ro=[]
    def cap(name=''):
        a=e.img(); b=a.tobytes()
        if b!=last[0] or name: im.append((a,name)); ro.append(st+' > '+' '.join(route+[tok])); last[0]=b
        if name:
            p=R+'/cap.png'; a.save(p); lab=name.replace('_',' '); bug={}
            m=re.match(r'\[(B\d+),(\w+)\](.*)',lab)
            x=['--bug',m[1],'--result',m[2]] if m else []; lab=m[3] if m else lab; lab,_,note=lab.partition('#')
            r=subprocess.run([sys.executable,GAL,R,'add',p,'--stage',os.environ.get('PT_STAGE','-'),'--screen',lab,'--build',build,'--route',(st+' > '+' '.join(route))[-300:],'--note',note]+x,capture_output=True,text=True)
            print(r.stdout.split('\n')[0] or r.stderr,lab)
    def settle():
        k=0;p=None
        for _ in range(60):
            e.frames(5); q=(e.u32(0x2031654),e.u32(0x2031678))
            k=k+1 if q==p else 0; p=q
            if k>=5: return
    keys=re.sub(r'mv:(\d+):(\d+):(\d+):(\d+):(\w+)',r'go:\1:\2 w A w A w go:\3:\4 A w w \5 A w',keys)
    keys=re.sub(r'et:(\d+):(\d+)',r'go:\1:\2 w A w A w A',keys)
    for tok in keys.split():
        tok,_,name=tok.partition('+'); k,_,n=tok.partition('*')
        if k.startswith('go:'):
            _,X,Y=k.split(':')
            for ad,T,m,q in ((0x20338d9,int(X),'LEFT','RIGHT'),(0x20338dd,int(Y),'UP','DOWN')):
                for _ in range(40):
                    c=e.u16(ad)//16
                    if c==T: break
                    e.press(m if c>T else q,4,12)
            e.frames(30); route.append(k); cap(name); continue
        if k.startswith('pos:'):  # cheat: put the unit standing on tile X,Y on tile X2,Y2
            _,X,Y,X2,Y2=k.split(':'); route.append(k)
            G=e.u32(0x2033fb4); ob=[(i,b,e.u16(b+5)//16,e.u16(b+9)//16) for i in range(40) for b in [0x2034030+i*0x4c] if e.u32(b) or e.u32(b+4)]
            W=max(range(8,65),key=lambda w:sum(e.l.rmem(G+y*w+x,1)==i for i,b,x,y in ob))  # map width
            for i,b,x,y in ob:
                if (x,y)==(int(X),int(Y)):
                    x2,y2=int(X2),int(Y2); e.l.wmem(G+y*W+x,255,1); e.l.wmem(G+y2*W+x2,i,1); e.w16(b+5,x2*16+e.u16(b+5)%16); e.w16(b+9,y2*16+e.u16(b+9)%16); break
            continue
        if ':' in k:
            c,s,v=k.split(':'); route.append(k)
            a={'hp':0x202F394,'en':0x202F398}.get(c); a=a+0x24*int(s) if a else int(s,16); e.w16(a,int(v,0)); continue
        for i in range(int(n or 1)):
            nm=name if i==int(n or 1)-1 else ''
            if k=="reset": e.l.reset(1)
            elif k=='w': e.frames(60)
            elif k=='-': e.frames(60); cap(nm)
            elif k=='.': e.frames(15); cap(nm)
            elif k=='cap': cap(nm)
            elif k=='T': settle(); cap(nm); e.press('A',4,12)
            else: e.press(k,4,40); cap(nm)
        route.append(tok)
    e.save(R+'/states/%s.st'%out)
    open(R+'/route.log','a',encoding='utf8').write('%s %s -> %s : %s\n'%(build,st,out,keys))
    os.makedirs(R+'/frames',exist_ok=True)
    for i,(a,nm) in enumerate(im): a.save(R+'/frames/%s_%02d.png'%(out,i))
    json.dump(dict(build=build,route=ro),open(R+'/frames/%s.json'%out,'w'))
    o=Image.new('RGB',(cols*244,((len(im)+cols-1)//cols)*164),(255,0,255))
    for i,(a,nm) in enumerate(im):
        o.paste(a,(i%cols*244,i//cols*164)); g=ImageDraw.Draw(o); x,y=i%cols*244,i//cols*164+148; g.rectangle([x,y,x+18,y+11],fill=(0,0,0)); g.text((x+1,y),str(i),fill=(255,255,0))
    o.save(R+'/sheet.png'); print(len(im),'frames; stage',e.l.rmem(0x202EFED,1),'cursor',(e.u16(0x20338d9)//16,e.u16(0x20338dd)//16),'units',*units(e))
main()
