"""Build the English ROM. usage: build.py [VERSION]
Checks fingerprints, wraps text, inserts it, verifies the result by re-extraction and
writes work/output/Ultra Keibitai - Monster Attack (English vVERSION).gba"""
import struct,json,sys,re,os,hashlib
import font,engine,assets,gfx
from emu import SRC,ROOT
from strip_jp import load,fp,EN
VERSION=sys.argv[1] if len(sys.argv)>1 and __name__=='__main__' else '0.8.0'
BOX_W=184; BOX_LINES=2; LINE_BYTES=46; ROW_W=204
MAXARG=31   # %s arguments are copied to a 32-byte buffer
DIALOG={'47','49'}
GFX=0x680000     # redrawn images, ROM offset; the archive's offset table points here
class Err(list):
    def __call__(s,*a): s.append(' '.join(map(str,a)))
err=Err()
def wrap(t,w=BOX_W):
    L=[];c=''
    for word in t.split(' '):
        n=word if not c else c+' '+word
        if font.width(n)<=w and len(font.enc(n))<=LINE_BYTES: c=n
        else:
            if c: L.append(c)
            c=word
            if font.width(word)>w: err('word too wide',word)
    L.append(c); return L
def balance(t,n):
    """narrowest width that still gives n lines, so lines are even"""
    lo=60;hi=BOX_W
    for w in range(lo,hi+1,4):
        if max(font.width(x) for x in t.split(' '))>w: continue
        L=wrap(t,w)
        if len(L)<=n: return L
    return wrap(t)
def pages(t):
    """list of pages, each a list of <=2 lines. Splits after punctuation when that works."""
    L=wrap(t)
    if len(L)<=BOX_LINES: return [L]
    words=t.split(' '); need=(len(L)+BOX_LINES-1)//BOX_LINES; best=None
    for strong in (r'[.!?…♪]["”)]?$',r'[,;:]$',''):
        for i in range(1,len(words)):
            if strong and not re.search(strong,words[i-1]): continue
            if i==1 and words[0].endswith(':'): continue
            a,b=' '.join(words[:i]),' '.join(words[i:])
            la=wrap(a)
            if len(la)>BOX_LINES: break
            rest=pages(b)
            s=(len(rest),abs(font.width(a)-font.width(b)/len(rest)))
            if len(rest)+1<=need+(1 if strong.startswith('[.') else 0) and (best is None or s<best[0]): best=(s,[la]+rest)
        if best: return best[1]
    return [L[:BOX_LINES]]+pages(' '.join(L[BOX_LINES:]))
def dialog(t):
    P=pages(re.sub(r'\bNo\. (?=\d)','No.\xa0',t)); P=[[l.replace('\xa0',' ') for l in p] for p in P]     # keep "No. 1" on one line
    return b'\x02\x04'.join(b'\x05'.join(font.enc(l) for l in p) for p in P),P
def compile_text():
    out={}
    for kind in ('script','quotes','strings'):
        S=load(kind); T={r['id']:r for r in json.load(open(EN+kind+'.en.json',encoding='utf8'))}
        for r in S:
            t=T.get(r['id'])
            if not t: err('no translation',kind,r['id']); continue
            if t['src']!=fp(r['jp']): err('source changed',kind,r['id']); continue
            out[r['id']]=(kind,r,t['en'])
            old=[c for c in t['en'] if ord(c)>126 and c not in font.ENC and c!='\u3000']      # would be drawn in the original Japanese font
            if old: err('no Fusion Pixel glyph',kind,r['id'],old)
    return out
def build():
    rom=bytearray(open(SRC[0],'rb').read()); src=bytes(rom)
    sym=engine.patch(rom); D=compile_text()
    p=engine.POOL-0x8000000; idx=0; seen={}; stat=dict(paged=0,stubs=0,ptr=0,kept=0); expect={}
    def pool(b):
        nonlocal p
        if b in seen: return seen[b]
        a=p; assert not any(rom[a:a+len(b)]),hex(a); rom[a:a+len(b)]=b; p+=len(b); seen[b]=a+0x8000000; return seen[b]
    pt={}
    for k,(kind,r,en) in D.items():
        a=int(k,16)
        if kind=='strings':
            b=font.enc(en); codes=re.findall(r'%RI\d\d\d|%0?\d?[sd]R\d|C\d',r['jp']); mine=re.findall(r'%RI\d\d\d|%0?\d?[sd]R\d|C\d',en)
            if sorted(re.sub(r'%0\d','%',c) for c in codes)!=sorted(re.sub(r'%0\d','%',c) for c in mine): err('format codes differ',k,codes,mine)
            if len(b)>63: err('string too long',k,len(b))
            v=pool(b+b'\0')
            for x in r['refs']: struct.pack_into('<I',rom,int(x,16),v)
            stat['ptr']+=1; expect[k]=b; continue
        if not en.strip('\u3000'):
            if r['jp'].strip('\u3000'): err('blank translation',k)
            stat['kept']+=1; expect[k]=None; continue
        if kind=='quotes' or r['op'] in DIALOG:
            b,P=dialog(en); stat['paged']+=len(P)>1
            for l in sum(P,[]):
                if font.width(l)>BOX_W or len(font.enc(l))>LINE_BYTES: err('line too long',k,l)
        else:
            b=font.enc(en)
            if font.width(en)>ROW_W: err('row too wide',k,font.width(en),en)
            if len(b)>62: err('row too long',k)
        if r['len']<3: err('no room for stub',k); continue
        v=pool(b+(b'\1' if r['end']==1 else b'\0'))
        if v not in pt:
            pt[v]=idx; struct.pack_into('<I',rom,engine.PTRTAB-0x8000000+idx*4,v); idx+=1
        rom[a:a+r['len']]=engine.stub(pt[v])+b' '*(r['len']-3); assert rom[a+r['len']]==r['end']; stat['stubs']+=1; expect[k]=b
    assert idx<=engine.NIDX and p<len(rom)
    g=GFX; new=gfx.build(); assert p<=GFX
    for i,d in sorted(new.items()):
        if assets.ROM[assets.B+assets.OFF[i]:][:3]==b'ECD': d=assets.enc(d)
        d+=bytes(-len(d)%16); assert not any(rom[g:g+len(d)]); rom[g:g+len(d)]=d
        struct.pack_into('<I',rom,assets.B+i*4,g-assets.B); g+=len(d)
    build.gfx=new; stat.update(images=sum(assets.kind(i)=='IMG' for i in new),gfx_end=hex(g+0x8000000)); assert g<len(rom)
    stat.update(entries=idx,pool_end=hex(p+0x8000000))
    return rom,src,D,expect,stat
def verify(rom,src,D,expect):
    """read every record back the way the engine does and diff everything else"""
    allowed=bytearray(len(rom))
    def ok(a,n): allowed[a:a+n]=b'\1'*n
    ok(engine.CODE-0x8000000,engine.CODE_END-engine.CODE); ok(engine.DATA-0x8000000,len(rom)-(engine.DATA-0x8000000))
    for a,n in ((0x52a0,10),(0x5004+0x10000,10),(0x1503c,10),(0x149d6,4),(0x49a6a,4),(0x49c30,4),(0x49ce2,4),(0x147fc,4),(0x14e2a,4),(0x15734,10),(0x14bd2,4),(0x14ce0,0x140)): ok(a,n)
    # monster database: the species title must stay in its red box, the origin must stop before the picture
    at={int(x,16):en for kind,r,en in D.values() if kind=='strings' for x in r['refs']}
    for i in range(43):
        for off,mx in ((0,86),(12,92)):
            t=at.get(0x1cacc8+i*28+off)
            if t and font.width(t)>mx: err('database entry',i+1,'too wide:',t,font.width(t),'>',mx)
    n=0
    for k,(kind,r,en) in D.items():
        a=int(k,16)
        if kind=='strings':
            for x in r['refs']:
                x=int(x,16); ok(x,4); t=struct.unpack_from('<I',rom,x)[0]-0x8000000
                if bytes(rom[t:rom.index(b'\0',t)])!=expect[k]: err('readback',k)
        elif expect[k] is None:
            if rom[a:a+r['len']+1]!=src[a:a+r['len']+1]: err('blank row changed',k)
        else:
            ok(a,r['len']); i=(rom[a+1]-0x80)+96*(rom[a+2]-0x80)
            if rom[a]!=8 or min(rom[a:a+r['len']])<2: err('bad stub',k)
            t=struct.unpack_from('<I',rom,engine.PTRTAB-0x8000000+i*4)[0]-0x8000000
            if bytes(rom[t:t+len(expect[k])])!=expect[k] or rom[t+len(expect[k])]!=r['end']: err('readback',k)
        n+=1
    for i,d in build.gfx.items():
        ok(assets.B+i*4,4)
        if assets.get(i,bytes(rom))[:len(d)]!=d: err('image readback',i)
    ok(0x30062,2); ok(0x3011c,2)       # command menu text position
    for a in (0x1cab84,0x1cab8c,0x1cab94,0x1cab9c): ok(a,1)     # opening credits position
    for a in (0x36e5e,0x36e64,0x36e6a,0x36e70): ok(a,2)     # battle button icons
    ok(0x47c34,1)     # opening credits clear width
    for a in engine.LABEL_X: ok(a-0x8000000,1)
    diff=[i for i in range(len(rom)) if rom[i]!=src[i] and not allowed[i]]
    if diff: err('unexpected change at',[hex(x) for x in diff[:10]],len(diff))
    return n
def output(): return ROOT+'/work/output/Ultra Keibitai - Monster Attack (English v%s).gba'%VERSION
if __name__=='__main__':
    import strip_jp     # the build reads the *.en.json copies, so write them from the .txt files first
    if strip_jp.main(): sys.exit('strip_jp failed')
    rom,src,D,expect,stat=build(); n=verify(rom,src,D,expect)
    print(stat,'read back',n)
    for e in err[:400]: print('ERR',e)
    print(len(err),'errors')
    if not err or '-f' in sys.argv:
        os.makedirs(ROOT+'/work/output',exist_ok=True); open(output(),'wb').write(rom); print(output(),hashlib.sha1(rom).hexdigest())
    sys.exit(bool(err))
