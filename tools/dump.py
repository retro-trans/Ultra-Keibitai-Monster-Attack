"""Print script records compactly for translation: dump.py FROM TO (record numbers)."""
import json,sys
from emu import ROOT
R=json.load(open(ROOT+'/work/source/script.json',encoding='utf8'))
def show(a,b):
    blk=None
    for i in range(a,min(b,len(R))):
        r=R[i]
        if r['block']!=blk: blk=r['block']; print('#',blk)
        p={'47':'','49':'+','4D':'~','4E':'~e','4F':'~f'}[r['op']]
        print('%d%s %s'%(i,p,r['jp'].replace('\n\u3000','/').replace('\n','/')))
if __name__=='__main__': show(int(sys.argv[1]),int(sys.argv[2]))
