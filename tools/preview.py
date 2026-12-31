"""Font preview at the game's native size, from the converted glyphs and width table (tools/font.py).
preview.py text "Hayata: Some line" OUT.png      one message, every page, in a copy of the dialogue box
preview.py compare STAGE.PART[,STAGE.PART...] OUT.png [SECONDS]
    plays those parts in the English build, and checks every finished dialogue page pixel by pixel against the
    preview. OUT.png holds pairs: preview (left), game (right)."""
import sys,json,time
sys.path.insert(0,__file__.replace('\\','/').rsplit('/',1)[0])
from PIL import Image,ImageDraw
import font,build
BX,BY,BW,BH=48,120,192,40            # dialogue box on screen
TX,LINE=1,16                         # text start inside the box, line pitch
def draw(lines,oy=4,ox=TX):
    """1-bit mask of the text inside the dialogue box"""
    m=Image.new('1',(BW,BH),0)
    for n,l in enumerate(lines):
        x=ox
        for c in font.enc(l):
            for y in range(12):
                r=font.GL[c*24+y*2]<<8|font.GL[c*24+y*2+1]
                for i in range(16):
                    if r&0x8000>>i and 0<=x+i<BW and 0<=oy+n*LINE+y<BH: m.putpixel((x+i,oy+n*LINE+y),1)
            x+=font.WD[c]
    return m
def box(m): return Image.composite(Image.new('RGB',(BW,BH),(255,255,255)),Image.new('RGB',(BW,BH),0),m)
def crop(m):
    b=m.getbbox(); return (m.crop(b).tobytes(),m.crop(b).size,b[:2]) if b else None
def mask(im,top):
    """white text of the upper (top=0) or lower (top=120) box; frame edges and the page arrow are left out"""
    r=im.crop((44,top,234,top+40)); m=Image.new('1',r.size,0); q=r.load(); o=m.load()
    for y in range(3,38):
        for x in range(190):
            if min(q[x,y])>=246 and not(x>=170 and y>=32): o[x,y]=1
    return m
def compare(parts,out,limit=50):
    from part import begin
    import engine; from emu import SRC
    RES=engine.patch(bytearray(open(SRC[0],'rb').read()))['resolve']
    S=json.load(open('work/source/script.json',encoding='utf8')); T={r['id']:r['en'] for r in json.load(open('work/translation/en/script.en.json',encoding='utf8'))}
    ROM=open(build.output(),'rb').read(); idx={}
    for s in S:
        a=int(s['id'],16)
        if ROM[a]==8 and s['op'] in build.DIALOG: idx[(ROM[a+1]-128)+96*(ROM[a+2]-128)]=s['id']
    ok={};bad={};pairs=[];offs=set(); t0=time.time()
    for sp in parts:
        e=begin(*map(int,sp.split('.'))); cur=[]
        def cb(em,pc):
            a=em.reg(0)
            if em.l.rmem(a,1)==8:
                x=(em.l.rmem(a+1,1)-128)+96*(em.l.rmem(a+2,1)-128)
                if x in idx: cur.append(idx[x]); del cur[:-3]
            return 0
        e.setbp([RES],cb); quiet=0
        while time.time()-t0<limit and quiet<12:
            e.frames(150); im=e.img(); quiet+=1        # 150 frames: the typewriter has finished by then
            for top in (0,120):
                c=crop(mask(im,top))
                if not c or not cur: continue
                for i in cur:
                    for n,p in enumerate(build.dialog(T[i])[1]):
                        w=crop(draw(p))
                        if w[:2]==c[:2]:
                            quiet=0
                            if (i,n) not in ok:
                                ok[i,n]=1; offs.add((44+c[2][0]-w[2][0],top+c[2][1]-w[2][1])); pairs.append((box(draw(p)),im.crop((44,top,44+BW,top+BH))))
                            break
                    else: continue
                    break
                else: bad[cur[-1],top]=im.crop((44,top,44+BW,top+BH))
            e.press('A',3,1)
    print(parts,'pages equal to the preview',len(ok),'offsets',sorted(offs),'not matched',list(bad)[:10])
    pairs=[(box(draw(build.dialog(T[i])[1][0])),im) for (i,_),im in bad.items()]+pairs
    if not pairs: return
    pairs=pairs[:24]; o=Image.new('RGB',(2*(2*BW+12),(len(pairs)+1)//2*(BH+4)),(255,0,255))
    for i,(a,b) in enumerate(pairs): x=i%2*(2*BW+12); y=i//2*(BH+4); o.paste(a,(x,y)); o.paste(b,(x+BW+4,y))
    o.save(out)
if __name__=='__main__':
    if sys.argv[1]=='text':
        P=build.dialog(sys.argv[2])[1]; o=Image.new('RGB',(BW,len(P)*(BH+4)),(255,0,255))
        for i,p in enumerate(P): o.paste(box(draw(p)),(0,i*(BH+4))); print(p,[font.width(l) for l in p],'max',build.BOX_W)
        o.save(sys.argv[3])
    else: compare(sys.argv[2].split(','),sys.argv[3],float(sys.argv[4]) if len(sys.argv)>4 else 50)
