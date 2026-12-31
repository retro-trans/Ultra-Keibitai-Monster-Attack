"""Extract all text. Writes work/source/script.json (event scripts) and
work/source/strings.json (pointer-referenced strings). Japanese stays local."""
import struct,json,re,os
from emu import SRC,ROOT
d=open(SRC[0],'rb').read()
u32=lambda a:struct.unpack_from('<I',d,a)[0]; u16=lambda a:struct.unpack_from('<H',d,a)[0]
BANKS=(0x58c914,0x5b5d14); END=0x5ba078
TEXT_OPS={0x7147:6,0x7149:2,0x714D:2,0x714E:2,0x714F:2}
def dec(b):
    """bytes -> text; 05 newline -> \\n, other controls -> {xx}"""
    o='';i=0
    while i<len(b):
        c=b[i]
        if c==5:o+='\n';i+=1
        elif c<0x20:
            n={3:2,6:3,9:1}.get(c,0); o+='{'+b[i:i+1+n].hex()+'}'; i+=1+n
        elif 0x81<=c<=0x9f or 0xe0<=c<=0xfc:
            o+=b[i:i+2].decode('cp932');i+=2
        elif c<0x7f:o+=chr(c);i+=1
        else:raise ValueError(hex(c))
    return o
def script():
    R=[];cover=[]
    tab=[]
    for bi,b in enumerate(BANKS):
        n=u32(b)//4; off=[u32(b+i*4) for i in range(n)]
        off=[o for o in off if o]
        for i,o in enumerate(off):
            tab.append((b+o,bi,i))
    tab.sort(); starts=[t[0] for t in tab]+[END]
    for k,(a,bi,i) in enumerate(tab):
        e=starts[k+1]; p=a
        while p<e-2:
            w=u16(p)
            if w in TEXT_OPS:
                t=p+TEXT_OPS[w]; q=t
                while q<e and d[q]>1:q+=1
                raw=d[t:q]
                try:s=dec(raw)
                except Exception:s=None
                if s and len(raw)>=1 and (w!=0x7147 or u16(p+4)<0x200):
                    R.append(dict(id='%06X'%t,block='%d.%d'%(bi,i),op='%02X'%(w&255),spk=u16(p+4) if w==0x7147 else None,seq=u16(p+2) if w==0x7147 else None,end=d[q],len=len(raw),jp=s))
                    cover.append((t,q)); p=q+1; p+=(p-a)&1; continue
            p+=2
    return R,cover,tab
QTAB,QSTR,QEND=0x5b5da4,0x5b64c6,0x5ba06d
def quotes():
    """battle quotes: 01-terminated strings reached by self-relative u16 offsets"""
    ptr={}
    for a in range(0x5b5d24,QSTR,2):
        t=a+u16(a)
        if QSTR<=t<QEND: ptr.setdefault(t,[]).append(a)
    R=[];p=QSTR
    while d[p]:
        q=d.index(b'\1',p); R.append(dict(id='%06X'%p,block='quote',len=q-p,end=1,refs=['%06X'%x for x in ptr.get(p,[])],jp=dec(d[p:q]))); p=q+1
    return R
S0,S1=0x57900,0x5bc00          # pointer-referenced string area
SKIP={0x584d4,0x584dc,0x584e0,0x584e4,0x584e8,0x584f0,0x584f4,0x584f8,0x584fc,0x58500,0x5bbe4}  # byte tables, not text
def strings():
    """strings reached by an aligned 32-bit pointer. Empty strings are kept out."""
    refs={}
    for a in range(0,0x5ba078,4):
        v=u32(a)-0x8000000
        if S0<=v<S1 and v not in SKIP: refs.setdefault(v,[]).append(a)
    R=[]
    for t in sorted(refs):
        if d[t]==0: continue
        if d[t-1]!=0 and t!=0x58504: continue             # mid-string false hit
        R.append(dict(id='%06X'%t,block='str',len=d.index(b'\0',t)-t,end=0,refs=['%06X'%x for x in refs[t]],jp=dec(d[t:d.index(b'\0',t)])))
    return R
if __name__=='__main__':
    R,cover,tab=script()
    json.dump(R,open(ROOT+'/work/source/script.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    Q=quotes(); json.dump(Q,open(ROOT+'/work/source/quotes.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    print('quotes',len(Q),'unreferenced',[q['id'] for q in Q if not q['refs']][:20])
    P=strings(); json.dump(P,open(ROOT+'/work/source/strings.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    print('strings',len(P))
    from collections import Counter
    print(len(R),Counter(r['op'] for r in R),'chars',sum(len(r['jp']) for r in R),'blocks',len(set(r['block'] for r in R)),'/',len(tab))
    print('spk',Counter(r['spk'] for r in R).most_common(60))
    print('ctl',Counter(m for r in R for m in re.findall(r'\{..',r['jp'])))
    # unscanned SJIS inside banks
    S=set()
    for a,b in cover:S.update(range(a,b))
    miss=[]
    for m in re.finditer(rb'(?:[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){2,}',d[BANKS[0]:END]):
        if m.start()+BANKS[0] not in S and m.end()+BANKS[0]-1 not in S: miss.append((hex(m.start()+BANKS[0]),m.group().decode('cp932','replace')))
    print('uncovered',len(miss),miss[:40])
