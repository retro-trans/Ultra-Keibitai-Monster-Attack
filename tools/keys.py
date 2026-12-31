# keys.py STATE "KEYS" OUT.png [SAVE]: press keys from a saved state (work/shots or work/states), one picture per change
import sys;sys.path.insert(0,'tools')
from warp import *
e=Emu(rom()); e.restore(next(f for f in ('work/%s/%s.st'%(d,sys.argv[1]) for d in ('states','shots')) if os.path.exists(f))); im=[]
for x in sys.argv[2].split():
    k,_,n=x.partition('*')
    for _ in range(int(n or 1)):
        if k=='-': e.frames(60)
        else: e.press(k,4,45)
        im.append(e.img())
o=[]
for a in im:
    if not o or a.tobytes()!=o[-1].tobytes(): o.append(a)
im=o
sheet(im,8,sys.argv[3])
if len(sys.argv)>4: e.save('work/shots/%s.st'%sys.argv[4])
