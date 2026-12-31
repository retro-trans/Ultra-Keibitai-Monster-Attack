"""dbshots.py STATE OUTDIR [KIND]: unlock every database entry (memory only) from a War Room save state and save each page.
Writes OUTDIR/<kind>_NNN.png and OUTDIR/<kind>.png (contact sheet). Kinds: monsters mecha crew. DB_ROM=file uses another ROM. Without KIND all three run side by side."""
import sys,os,subprocess
sys.path.insert(0,'tools')
def run(st,out,kind):
    from warp import Emu,rom
    from PIL import Image
    e=Emu(os.environ.get('DB_ROM') or rom()); e.restore(st); os.makedirs(out,exist_ok=True)
    P=lambda k,n=1,w=16:[e.press(k,4,w) for _ in range(n)]
    P('RIGHT',2,40); P('A',1,40); P('RIGHT',1,40)
    for a in range(0x2030464,0x203047C): e.l.wmem(a,255,1)
    P('A',1,150); P('RIGHT',{'monsters':0,'mecha':1,'crew':2}[kind],60); P('A',1,150); P('A',1,150)
    if kind=='mecha': P('A',1,150)
    im=[];k=0
    while k<130:
        a=e.img().convert('RGB')
        if im and a.tobytes() in (im[-1].tobytes(),im[0].tobytes()): break
        a.save(f'{out}/{kind}_{k:03d}.png'); im.append(a); k+=1; P('RIGHT',1,45)
    W=8; s=Image.new('RGB',(W*244,(len(im)+W-1)//W*164),(255,0,255))
    for i,a in enumerate(im): s.paste(a,(i%W*244,i//W*164))
    s.save(f'{out}/{kind}.png'); print(kind,len(im))
if __name__=='__main__':
    if len(sys.argv)>3: run(*sys.argv[1:4])
    else:
        p=[subprocess.Popen([sys.executable,__file__]+sys.argv[1:3]+[k]) for k in('monsters','mecha','crew')]
        [x.wait() for x in p]
