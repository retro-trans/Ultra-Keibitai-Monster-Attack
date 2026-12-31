"""loadtest.py : save in the War Room, reset, load the file again; pictures in work/shots/zd.png"""
import sys;sys.path.insert(0,'tools')
from overlap import *
e=Emu(rom()); e.restore('work/states/war_room.st'); play(e,'RIGHT RIGHT A RIGHT RIGHT A - A - UP A - - -')
fl=e.save(); e2=e
e.l.reset(1); c=Checker(e); im=[]
e.frames(1200); 
for k in 'START - - START - - - RIGHT - A - - - A - - A - - - - - A - -'.split():
    play(e,k); im.append(e.img())
c.check(); print(c.hits,[show(q[2]) for q in c.log]); sheet(im,8,'work/shots/zd.png')
