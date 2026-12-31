"""uishots.py [NAME] : opens the main screens of the English build from the saved states, writes for each one
work/ui/NAME.png (native capture and, below it, the same picture with numbered boxes) and work/ui/ui.json
(id, text, x, y, width, height, background layer, VRAM address, source row). Boxes come from the game's own draw calls."""
import sys,json
from overlap import *
from PIL import ImageDraw
SCREENS=dict(
 map_unit_menu=('map1','A - B -'),map_unit_panel=('map1','B B B -'),map_terrain_panel=('map1','B B B - L -'),
 map_command_menu=('map1','B B LEFT LEFT A -'),our_forces=('map1','B B LEFT LEFT A - DOWN A - -'),
 objective=('map1','B B LEFT LEFT A - DOWN DOWN A - -'),system_menu=('map1','B B LEFT LEFT A - UP A - -'),
 unit_status=('map1','B UP A - -'),unit_weapons=('map1','B UP A - - R - -'),
 war_units=('war_room','A - A - -'),war_unit_info=('war_room','A - A - - A - -'),war_crew=('war_room','A - RIGHT A - -'),
 war_upgrade=('war_room','RIGHT A - A - -'),war_upgrade_info=('war_room','RIGHT A - A - - A - -'),
 war_database=('war_room','RIGHT RIGHT A - RIGHT A - - -'),war_save=('war_room','RIGHT RIGHT A - RIGHT RIGHT A - - -'),
 stage_select=('war_room','START - - -'))
def rows():
    from strip_jp import EN
    return {r['en']:r['id'] for r in json.load(open(EN+'strings.en.json',encoding='utf8'))}
def places(e,d,n):
    """screen rectangles that show the tiles of one drawn string"""
    dc=e.u16(0x4000000); o=[]
    for b in range(4):
        if not dc>>(8+b)&1: continue
        c=e.u16(0x4000008+2*b); cb=0x6000000+(c>>2&3)*0x4000; sb=0x6000000+(c>>8&31)*0x800; size=c>>14
        w,h=(64 if size&1 else 32),(64 if size&2 else 32); t=(d-cb)//32
        if not 0<=t<1024: continue
        hx,hy=e.u16(0x4000010+4*b)&511,e.u16(0x4000012+4*b)&511
        W=n//64
        def cell(x,y): x%=w; y%=h; return e.u16(sb+((x//32)+(y//32)*(2 if size==3 else 1))*0x800+(y%32)*64+(x%32)*2)&1023
        for y in range(h):
            for x in range(w):      # the string's tiles run left to right, then the second row
                if cell(x,y)==t and (W<2 or cell(x+1,y)==t+1) and cell(x,y+1)==t+W: o.append((b,(x*8-hx)%(w*8),(y*8-hy)%(h*8)))
    return [q for q in o if q[1]<240 and q[2]<160]
def shoot(name):
    st,keys=SCREENS[name]; e=Emu(rom()); e.restore(ROOT+'/work/states/%s.st'%st); c=Checker(e); play(e,keys); im=e.img(); R=rows(); it=[]
    for (d,n),t in c.live.items():
        s=show(t)
        for b,x,y in places(e,d,n): it.append(dict(id='%s.%02d'%(name,len(it)+1),text=s,x=x,y=y,width=min(n//64*8,240-x),height=16,layer='BG%d'%b,vram='%08X'%d,row=R.get(s) or R.get('C2'+s)))
    big=im.resize((720,480),0); a=big.copy(); g=ImageDraw.Draw(a)
    for i,q in enumerate(it):
        g.rectangle([q['x']*3,q['y']*3,(q['x']+q['width'])*3-1,(q['y']+q['height'])*3-1],outline=(255,0,255)); g.text((q['x']*3+2,q['y']*3+1),str(i+1),fill=(255,255,0))
    o=Image.new('RGB',(720,964)); o.paste(big,(0,0)); o.paste(a,(0,484)); o.save(ROOT+'/work/ui/%s.png'%name); return it,im
if __name__=='__main__':
    U={};im=[]
    for n in sys.argv[1:] or SCREENS:
        U[n],i=shoot(n); im.append(i); print(n,len(U[n]))
    if len(sys.argv)<2:
        json.dump(U,open(ROOT+'/work/ui/ui.json','w',encoding='utf8',newline='\n'),ensure_ascii=False,indent=1); sheet(im,5,ROOT+'/work/ui/overview.png')
