"""coverage.py : which relocated script lines were drawn by playall.py"""
import json,glob,sys
sys.path.insert(0,'tools')
from warp import *
r=open(rom(),'rb').read(); S=json.load(open('work/source/script.json',encoding='utf8')); Q=json.load(open('work/source/quotes.json',encoding='utf8'))
idx={}
for k in S+Q:
    a=int(k['id'],16)
    if r[a]==8: idx[(r[a+1]-128)+96*(r[a+2]-128)]=k['id']
O={}
for f in sorted(glob.glob('work/shots/all?.json')+glob.glob('work/shots/alt?.json')): O.update({(k,f[11:14]):v for k,v in json.load(open(f)).items()})
shown={x for v in O.values() for x in v['seen']}
num=lambda k:(r[int(k['id'],16)+1]-128)+96*(r[int(k['id'],16)+2]-128)
tot=[k for k in S if r[int(k['id'],16)]==8]; hit=[k for k in tot if num(k) in shown]     # equal lines share one number
print('parts',len(O),'bad pc',[k for k,v in O.items() if not v['ok']],'script lines shown',len(hit),'/',len(tot))
if __name__=='__main__' and '-v' in sys.argv: print([i for i,k in enumerate(S) if k in tot and k not in hit])
