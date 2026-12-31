"""banner.py 0|1|2 : force the MISSION END / FAILED / CLEAR banner after a won battle; pictures in work/shots/bnN.png"""
import sys;sys.path.insert(0,'tools')
from overlap import *
v=int(sys.argv[1]); e=Emu(rom()); e.restore('work/states/last_hit.st'); e.w16(0x202f394,100); hit=[0]
def cb(em,pc): em.w16(0x2035630,v); hit[0]=1; return 0
e.setbp([0x803d064],cb); play(e,'A')
for i in range(400):
    e.frames(15)
    if hit[0]: break
    if i>40: e.press('A',3,3)
im=[]
for i in range(10): e.frames(14); im.append(e.img())
print(v,hit,i); sheet(im,5,'work/shots/bn%d.png'%v)
