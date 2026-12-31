"""review.py FIRST LAST : source and translation side by side, in script order (local reading only)."""
import sys,json,glob,re
def load():
    T={}
    for f in sorted(glob.glob('work/translation/en/b0*.txt')):
        for l in open(f,encoding='utf8'):
            m=re.match(r'(\d+)\|(.*)',l.rstrip('\n'))
            if m: T[int(m[1])]=m[2]
    return json.load(open('work/source/script.json',encoding='utf8')),T
if __name__=='__main__':
    S,T=load(); b=None
    for i in range(int(sys.argv[1]),int(sys.argv[2])+1):
        s=S[i]
        if s['block']!=b: b=s['block']; print('#'+b)
        j=re.sub(r'\s+','',s['jp']); print('%d %s=%s'%(i,j,T.get(i,'<<MISSING>>')))
