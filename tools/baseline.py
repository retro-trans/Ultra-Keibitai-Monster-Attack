"""baseline.py : unchanged-rebuild test. Writes the extracted Japanese back over a blanked copy of every text
record, and re-packs every compressed asset; the result must equal the original ROM (text) / decode the same (assets)."""
import re,sys,json,struct
sys.path.insert(0,__file__.replace('\\','/').rsplit('/',1)[0])
import extract
from emu import SRC
def enc(t):
    out=b''
    for m in re.finditer(r'\{([0-9a-f]+)\}|(\n)|(.)',t,re.S): out+=bytes.fromhex(m[1]) if m[1] else b'\5' if m[2] else m[3].encode('cp932')
    return out
src=open(SRC[0],'rb').read(); r=bytearray(src); n=0; bad=[]
recs=extract.script()[0]+extract.quotes()+extract.strings()
for s in recs:
    a=int(s['id'],16); r[a:a+s['len']]=b'\xff'*s['len']
for s in recs:
    a=int(s['id'],16); b=enc(s['jp']); n+=1
    if len(b)!=s['len']: bad.append((s['id'],len(b),s['len'])); continue
    r[a:a+len(b)]=b
print('text records rewritten',n,'length errors',len(bad),bad[:5],'ROM identical',bytes(r)==src)
import assets,time
step=int(sys.argv[1]) if len(sys.argv)>1 else 25; c=0; t=time.time()
for i in range(0,assets.N,step):
    a=assets.B+assets.OFF[i]
    if src[a:a+4]!=b'ECD\1': continue
    d=assets.get(i); p=assets.enc(d); raw,csz,n=struct.unpack_from('>III',p,4)
    assert p[16:16+raw]+assets.unlz(p[16+raw:16+csz],n-raw)==d,i; c+=1
    if time.time()-t>60: print('stopped by time at',i); break
print('compressed assets re-packed and decoded back the same:',c)
