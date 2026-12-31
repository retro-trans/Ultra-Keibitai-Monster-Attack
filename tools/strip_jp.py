"""Compile the working translation (*.txt) into commit-safe JSON without Japanese.
Reads work/source/{script,quotes,strings}.json + work/translation/en/{b*,quotes,strings}.txt,
writes work/translation/en/{script,quotes,strings}.en.json: [{id, src, en}] where src is
the first 12 hex digits of the SHA-1 of the Japanese record. usage: strip_jp.py
strip_jp.py unpack : the other way round, for a fresh clone. Writes the *.txt files to edit from the *.en.json files
(needs work/source from extract.py, never overwrites a file)"""
import json,glob,hashlib,os,sys
from emu import ROOT
EN=ROOT+'/work/translation/en/'
fp=lambda s:hashlib.sha1(s.encode('utf8')).hexdigest()[:12]
def load(kind): return json.load(open(ROOT+'/work/source/%s.json'%kind,encoding='utf8'))
def rows(files):
    T={}
    for f in files:
        for n,l in enumerate(open(f,encoding='utf8'),1):
            l=l.rstrip('\n')
            if not l: continue
            k,t=l.split('|',1)
            if k in T: sys.exit('duplicate %s in %s:%d'%(k,f,n))
            T[k]=t
    return T
def unpack():
    if glob.glob(EN+'*.txt'): sys.exit('working files are already there: '+EN)
    for kind,name in (('script','b01.txt'),('quotes','quotes.txt'),('strings','strings.txt')):
        T=json.load(open(EN+kind+'.en.json',encoding='utf8')); S=load(kind); assert [r['id'] for r in S]==[r['id'] for r in T],kind
        bad=[r['id'] for r,t in zip(S,T) if fp(r['jp'])!=t['src']]
        if bad: sys.exit('%s: the source text differs at %s'%(kind,bad[:5]))
        open(EN+name,'w',encoding='utf8',newline='\n').write(''.join('%s|%s\n'%(t['id'] if kind=='strings' else i,t['en']) for i,t in enumerate(T))); print(name,len(T))
def main():
    if not glob.glob(EN+'*.txt'): print('no *.txt files, building from the *.en.json files'); return 0
    bad=0
    for kind,files in (('script',sorted(glob.glob(EN+'b*.txt'))),('quotes',[EN+'quotes.txt']),('strings',[EN+'strings.txt'])):
        S=load(kind); T=rows(files); out=[]
        for i,r in enumerate(S):
            t=T.pop(r['id'] if kind=='strings' else str(i),None)
            if t is None: print('MISSING',kind,i,r['id']); bad+=1; continue
            out.append(dict(id=r['id'],src=fp(r['jp']),en=t))
        if T: print('EXTRA',kind,list(T)[:10]); bad+=1
        json.dump(out,open(EN+kind+'.en.json','w',encoding='utf8',newline='\n'),ensure_ascii=False,indent=0)
        print(kind,len(out),'/',len(S))
    return bad
if __name__=='__main__':
    if sys.argv[1:]==['unpack']: unpack()
    else: sys.exit(1 if main() else 0)
