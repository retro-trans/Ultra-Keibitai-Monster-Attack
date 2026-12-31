# part.py STAGE PART PRESSES OUT [STATE]: play one stage part first (test copy of the ROM in memory only)
import sys;sys.path.insert(0,'tools')
from warp import *
import struct
def begin(stage,part,only=True):
    r=bytearray(open(rom(),'rb').read())
    p=struct.unpack_from('<I',r,0x19c3b8+stage*4)[0]&0xffffff
    r[p:p+2]=r[p+part*2:p+part*2+2]
    row=list(r[0x19c434+stage*7:0x19c434+stage*7+7])
    if part in row:
        k=row.index(part); row=[0]+row[k+1:]; row+= [0]*(7-len(row))
        r[0x19c434+stage*7:0x19c434+stage*7+7]=bytes(row)
    e=Emu(bytes(r)); e.restore('work/states/title_menu.st'); e.press('START',4,1)
    for _ in range(54): e.l.wmem(STAGE,stage,1); e.frames(1)
    return e
if __name__=='__main__':
    s,p,n=map(int,sys.argv[1:4]); e=begin(s,p); im=[]
    for i in range(n): e.frames(20); e.press('A',3,12); im.append(e.img())
    u=[]
    for a in im:
        if not u or a.tobytes()!=u[-1].tobytes(): u.append(a)
    sheet(u[:64],8,sys.argv[4])
    if len(sys.argv)>5: e.save(sys.argv[5])
