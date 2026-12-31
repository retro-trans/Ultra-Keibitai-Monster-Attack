"""Start any stage directly. usage: warp.py STAGE(0-29) [PRESSES] [OUT.png] [STATE.st]
Writes the stage number (0x0202EFED) right after New Game is chosen, before the title card loads.
The roster is the one of a new game, so later stages may lack units: use for text and layout checks only."""
import sys,glob,os
from emu import *
STAGE=0x202EFED
def rom(): return sorted(glob.glob(ROOT+'/work/output/*(English v*).gba'))[-1]
def menu(r=None):
    e=Emu(r or rom()); e.frames(60)
    for _ in range(12): e.press('START',4,60)
    e.frames(390)
    for _ in range(2): e.press('START',4,50)
    return e
def start(e,s):
    """returns the title card picture"""
    e.press('START',4,1)
    for _ in range(54): e.l.wmem(STAGE,s,1); e.frames(1)
    e.frames(100); return e.img()
if __name__=='__main__':
    s=int(sys.argv[1]); n=int(sys.argv[2]) if len(sys.argv)>2 else 20
    e=menu(); im=[start(e,s)]
    for i in range(n):
        e.press('A',4,40)
        if i%4==3 or n<30: im.append(e.img())
    if len(sys.argv)>3: sheet(im,6,sys.argv[3])
    if len(sys.argv)>4: e.save(sys.argv[4])
