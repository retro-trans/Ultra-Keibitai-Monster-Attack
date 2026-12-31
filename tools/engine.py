"""VWF engine patch (Thumb, assembled with Keystone). Code goes into the glyph
routines it replaces (0x8005388-0x8006183), tables into the empty ROM tail."""
import struct,re
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
import font
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
CODE,CODE_END=0x8005388,0x8006184
DATA=0x85BA080                 # tables: glyphs, widths, expand; then pointer table + pool
GLYPH=DATA; WIDTH=GLYPH+256*24; EXPAND=WIDTH+256; PTRTAB=EXPAND+1024
NIDX=96*96; POOL=PTRTAB+NIDX*4
def asm_at(t): return bytes(ks.asm(t)[0])
def stub(i):
    """escape sequence for relocated string i (no byte <=1, no 0x71)"""
    return bytes([8,0x80+i%96,0x80+i//96])
SYM=dict(alloc=0x80035b4,sjisidx=0x8005350,GLYPH=GLYPH,WIDTH=WIDTH,EXPAND=EXPAND,PTRTAB=PTRTAB)
FUNCS=[('nextch','''
  ldrb r0,[r2]
  adds r2,#1
  cmp r0,#0x80
  bls 2f
  cmp r0,#0xA0
  blo 1f
  cmp r0,#0xE0
  blo 2f
1: ldrb r1,[r2]
  adds r2,#1
  lsls r0,r0,#8
  orrs r0,r1
  ldr r3,=0x853f
  movs r1,#8
  cmp r0,r3
  bls 3f
  movs r1,#12
3: bx lr
2: ldr r3,=WIDTH
  ldrb r1,[r3,r0]
  bx lr
'''),('resolve','''
  ldrb r1,[r0]
  cmp r1,#8
  bne 1f
  ldrb r1,[r0,#1]
  ldrb r2,[r0,#2]
  subs r1,#0x80
  subs r2,#0x80
  movs r0,#96
  muls r2,r0
  adds r1,r1,r2
  lsls r1,r1,#2
  ldr r0,=PTRTAB
  ldr r0,[r0,r1]
1: bx lr
'''),('strw','''
  push {r4,lr}
  bl resolve
  adds r2,r0,#0
  movs r4,#0
1: ldrb r0,[r2]
  cmp r0,#0
  beq 2f
  bl nextch
  adds r4,r4,r1
  b 1b
2: adds r0,r4,#0
  pop {r4}
  pop {r1}
  bx r1
'''),('strtiles','''
  push {r4,lr}
  mov r4,r8
  bl strw
  subs r1,r4,r0
  movs r2,#7
  ands r1,r2
  adds r0,r0,r1
  adds r0,#7
  lsrs r0,r0,#3
  lsls r0,r0,#1
  pop {r4}
  pop {r1}
  bx r1
'''),('measure','''
  push {r4,r5,r6,r7,lr}
  adds r6,r1,#0
  adds r7,r2,#0
  push {r3}
  ldr r2,[r0]
  movs r4,#0
  movs r5,#0
1: ldrb r0,[r2]
  cmp r0,#0
  beq 2f
  bl nextch
  adds r4,r4,r1
  adds r5,#1
  b 1b
2: str r4,[r6]
  adds r4,#7
  lsrs r4,r4,#3
  str r4,[r7]
  pop {r3}
  str r5,[r3]
  pop {r4,r5,r6,r7}
  pop {r0}
  bx r0
'''),('putbyte','''
  push {r4,r5,lr}
  lsrs r3,r1,#3
  cmp r3,r6
  bhs 9f
  mov ip,r3
  lsls r4,r3,#5
  adds r0,r0,r4
  lsls r2,r2,#2
  ldr r3,=EXPAND
  ldr r2,[r3,r2]
  movs r4,#7
  ands r1,r4
  lsls r1,r1,#2
  adds r4,r2,#0
  lsls r4,r1
  ldr r5,[r0]
  bics r5,r4
  mov r3,r11
  ands r3,r4
  orrs r5,r3
  str r5,[r0]
  cmp r1,#0
  beq 9f
  movs r4,#32
  subs r4,r4,r1
  lsrs r2,r4
  beq 9f
  mov r3,ip
  adds r3,#1
  cmp r3,r6
  bhs 9f
  ldr r5,[r0,#32]
  bics r5,r2
  mov r3,r11
  ands r2,r3
  orrs r5,r2
  str r5,[r0,#32]
9: pop {r4,r5}
  pop {r0}
  bx r0
'''),('draw','''
  push {r4,r5,r6,r7,lr}
  mov r4,r8
  mov r5,r9
  mov r6,r10
  mov r7,r11
  push {r4,r5,r6,r7}
  sub sp,#28
  adds r7,r0,#0
  mov r8,r0
  mov r1,sp
  add r2,sp,#4
  add r3,sp,#8
  bl measure
  ldrb r1,[r7,#0x18]
  movs r0,#7
  ands r1,r0
  bne 7f
  ldr r2,[sp]
  cmp r2,#0
  beq 7f
  subs r2,#1
  str r2,[sp]
  movs r1,#1
7: str r1,[sp,#12]
  ldrh r0,[r7,#0x1a]
  cmp r0,#0
  bne 1f
  ldr r0,[sp]
1: adds r0,r0,r1
  adds r0,#7
  lsrs r6,r0,#3
  lsls r1,r6,#6
  movs r0,#1
  bl alloc
  str r0,[r7,#0x20]
  str r0,[sp,#16]
  adds r4,r0,#0
  lsls r1,r6,#3
  movs r0,#1
  bl alloc
  str r0,[r7,#0x24]
  ldrb r0,[r7,#8]
  bl nib8
  lsls r2,r6,#4
  beq 3f
2: stm r4!,{r0}
  subs r2,#1
  bne 2b
3: ldrb r0,[r7,#7]
  bl nib8
  mov r11,r0
  ldrh r0,[r7,#0x1c]
  ldr r1,[sp,#12]
  adds r0,r0,r1
  mov r10,r0
  movs r1,#0
  ldrb r0,[r7,#0x19]
  lsls r0,r0,#29
  beq 4f
  movs r1,#4
4: str r1,[sp,#20]
  ldr r0,[r7]
  mov r9,r0
5: mov r2,r9
  ldrb r0,[r2]
  cmp r0,#0
  beq 8f
  bl nextch
  mov r9,r2
  mov r4,r10
  adds r1,r1,r4
  mov r10,r1
  cmp r0,#0xff
  bls 6f
  bl sjisidx
  movs r1,#26
  muls r0,r1
  ldr r1,=0x0202BEE0
  ldr r1,[r1,#16]
  adds r5,r0,r1
  adds r5,#2
  b 7f
6: movs r1,#24
  muls r0,r1
  ldr r1,=GLYPH
  adds r5,r0,r1
7: ldr r7,[sp,#20]
  adds r0,r7,#0
  adds r0,#12
  str r0,[sp,#24]
71: lsrs r1,r7,#3
  muls r1,r6
  lsls r1,r1,#5
  movs r0,#7
  ands r0,r7
  lsls r0,r0,#2
  adds r0,r0,r1
  ldr r1,[sp,#16]
  adds r0,r0,r1
  ldrb r2,[r5]
  cmp r2,#0
  beq 72f
  push {r0}
  adds r1,r4,#0
  bl putbyte
  pop {r0}
72: ldrb r2,[r5,#1]
  cmp r2,#0
  beq 73f
  adds r1,r4,#0
  adds r1,#8
  bl putbyte
73: adds r5,#2
  adds r7,#1
  ldr r0,[sp,#24]
  cmp r7,r0
  blo 71b
  b 5b
8: mov r7,r8
  ldr r2,[r7,#0x24]
  ldrb r0,[r7,#6]
  lsls r0,r0,#12
  ldr r1,[r7,#0x0c]
  adds r0,r0,r1
  lsls r3,r6,#1
  beq 82f
81: strh r0,[r2]
  adds r2,#2
  adds r0,#1
  subs r3,#1
  bne 81b
82: lsls r0,r6,#1
  strh r0,[r7,#0x2a]
  movs r0,#2
  strh r0,[r7,#0x2c]
  lsls r0,r6,#6
  strh r0,[r7,#0x28]
  movs r3,#0
  adds r1,r7,#0
  adds r1,#0x30
  movs r2,#30
83: stm r1!,{r3}
  subs r2,#1
  bne 83b
  ldr r0,[sp,#16]
  str r0,[r7,#0x30]
  adds r1,r7,#0
  adds r1,#0x90
  str r0,[r1]
  ldr r0,[r7,#0x10]
  str r0,[r7,#0x48]
  adds r1,r7,#0
  adds r1,#0x60
  ldrh r0,[r7,#0x28]
  strh r0,[r1]
  movs r0,#1
  strh r0,[r1,#12]
  add sp,#28
  pop {r4,r5,r6,r7}
  mov r8,r4
  mov r9,r5
  mov r10,r6
  mov r11,r7
  pop {r4,r5,r6,r7}
  pop {r0}
  bx r0
'''),('nib8','''
  lsls r1,r0,#4
  orrs r0,r1
  lsls r1,r0,#8
  orrs r0,r1
  lsls r1,r0,#16
  orrs r0,r1
  bx lr
'''),('hook_copy','''
  ldr r0,[sp,#0x28]
  push {lr}
  bl resolve
  adds r2,r0,#0
  movs r1,#0
  pop {r0}
  bx r0
'''),('hook_fmt','''
  push {lr}
  adds r0,r1,#0
  bl resolve
  adds r4,r0,#0
  movs r6,#0
  pop {r0}
  bx r0
'''),('addchar','''
  push {r4,r5,lr}
  adds r4,r0,#0
  adds r0,#0xd0
  ldr r2,[r0]
  movs r3,#48
  muls r2,r3
  adds r2,r2,r4
  adds r2,#0xd4
  ldr r3,[r4,#0x28]
  cmp r3,#46
  bge 9f
  adds r2,r2,r3
  cmp r1,#0xff
  bls 1f
  lsrs r5,r1,#8
  strb r5,[r2]
  adds r2,#1
  adds r3,#1
1: strb r1,[r2]
  movs r5,#0
  strb r5,[r2,#1]
  adds r3,#1
  str r3,[r4,#0x28]
9: pop {r4,r5}
  pop {r0}
  bx r0
'''),('drawline','''
  push {r4,lr}
  sub sp,#16
  adds r4,r0,#0
  ldr r0,[r4,#0x34]
  bl set_pal
  ldr r0,[r4,#0x38]
  bl set_fg
  ldr r0,[r4,#0x3c]
  bl set_bg
  ldr r3,[r4,#0x30]
  lsrs r0,r3,#5
  str r0,[sp]
  movs r0,#31
  ands r3,r0
  adds r0,r4,#0
  adds r0,#0xd0
  ldr r0,[r0]
  movs r1,#48
  muls r0,r1
  adds r0,r0,r4
  adds r0,#0xd4
  str r0,[sp,#12]
  movs r0,#0xc0
  str r0,[sp,#4]
  movs r0,#0
  str r0,[sp,#8]
  ldr r1,[r4,#0x14]
  ldr r2,[r4,#0x20]
  movs r0,#0
  bl fixedobj
  add sp,#16
  pop {r4}
  pop {r0}
  bx r0
'''),# A message is typed again in the dim colour (9) when the next speaker starts. Only its last page is wanted then:
# an earlier page would stop at its button wait and leave the box half drawn.
('typechar','''
  push {r4,r5,r6,lr}
  adds r4,r0,#0
  ldr r2,[r4,#4]
  ldrb r0,[r2]
  cmp r0,#8
  bne 1f
  adds r0,r2,#0
  bl resolve
  ldr r1,[r4,#0x38]
  cmp r1,#9
  bne 5f
  adds r1,r0,#0
4: ldrb r2,[r1]
  cmp r2,#1
  bls 5f
  adds r1,#1
  cmp r2,#4
  bne 4b
  adds r0,r1,#0
  b 4b
5: str r0,[r4,#4]
  movs r0,#0
  b 9f
1: bl nextch
  str r2,[r4,#4]
  adds r5,r0,#0
  adds r6,r2,#0
  adds r1,r0,#0
  adds r0,r4,#0
  bl addchar
  movs r0,#0
  ldr r1,[r4,#0x0c]
  cmp r1,#0
  beq 9f
  cmp r5,#0xff
  bhi 2f
  ldrb r1,[r6]
  cmp r1,#0x20
  blo 2f
  ldr r1,[r4,#0x28]
  lsls r1,r1,#31
  bne 9f
2: adds r0,r4,#0
  bl drawline
  movs r0,#6
  str r0,[r4]
  ldr r0,[r4,#0x0c]
  str r0,[r4,#0x10]
  movs r0,#1
9: pop {r4,r5,r6}
  pop {r1}
  bx r1
''')]
EXT=dict(set_pal=0x8014940,set_fg=0x801494c,set_bg=0x8014958,textobj=0x80147e8,fixedobj=0x8014ad4)
def asm_func(src,addr,sym):
    """Assemble one function: resolves literals, local numeric labels and bl targets."""
    lits=[]
    def lit(m):
        v=m.group(1); v=sym[v] if v in sym else int(v,0)
        if v not in lits:lits.append(v)
        return '@L%d'%lits.index(v)
    lines=[]
    for l in src.strip().split('\n'):
        l=l.strip(); m=re.match(r'(\d+):\s*(.*)',l)
        if m: lines.append(('label',m.group(1))); l=m.group(2)
        if l: lines.append(('i',re.sub(r'=(\w+)',lit,l)))
    # sizes: bl = 4, everything else 2
    pos=[];p=addr;labels=[]
    for k,t in lines:
        pos.append(p)
        if k=='label':labels.append((t,p,len(pos)-1))
        else:p+=4 if t.startswith('bl ') else 2
    litbase=(p+3)&~3
    out=b''
    for n,(k,t) in enumerate(lines):
        if k=='label':continue
        a=pos[n]
        m=re.match(r'(b\w*)\s+(\d+)([bf])$',t)
        if m:
            c=[(q,i) for (l,q,i) in labels if l==m.group(2) and (i>n if m.group(3)=='f' else i<n)]
            tgt=(min(c,key=lambda x:x[1]) if m.group(3)=='f' else max(c,key=lambda x:x[1]))[0]
            t='%s.n #%#x'%(m.group(1),tgt)
            # keystone: encode by hand
            off=tgt-(a+4)
            if m.group(1)=='b': h=0xe000|((off>>1)&0x7ff); assert -2048<=off<2048
            else:
                cc=dict(beq=0,bne=1,bhs=2,blo=3,bmi=4,bpl=5,bhi=8,bls=9,bge=10,blt=11,bgt=12,ble=13)[m.group(1)]
                assert -256<=off<256,(t,off); h=0xd000|cc<<8|((off>>1)&0xff)
            out+=struct.pack('<H',h);continue
        m=re.match(r'bl (\w+)$',t)
        if m: out+=bl(a,sym[m.group(1)]);continue
        m=re.match(r'ldr (r\d),@L(\d+)$',t)
        if m:
            la=litbase+4*int(m.group(2)); off=la-((a+4)&~3); assert 0<=off<1024
            out+=struct.pack('<H',0x4800|int(m.group(1)[1:])<<8|off>>2);continue
        e,_=ks.asm(t); e=bytes(e); assert len(e)==2,(t,e.hex()); out+=e
    if lits:
        while len(out)%4 or (addr+len(out))&3: out+=b'\0\0'
        assert addr+len(out)==litbase
        for v in lits: out+=struct.pack('<I',v)
    return out
def bl(a,t):
    o=t-(a+4); assert -0x400000<=o<0x400000
    return struct.pack('<HH',0xf000|(o>>12)&0x7ff,0xf800|(o>>1)&0x7ff)
LABEL_X={**{a:0x2b for a in (0x804d4a6,0x804d4ce,0x804d570,0x804d588)},**{a:0xb3 for a in (0x804ce16,0x804ce3c,0x804ce62,0x81957ac,0x81957b4)}}
def patch(rom):
    """apply the engine to a bytearray; returns symbol table"""
    sym=dict(SYM);sym.update(EXT)
    for n,_ in FUNCS: sym[n]=CODE
    for _ in range(2):           # second pass has final addresses
        a=CODE;blob=b''
        for n,s in FUNCS:
            sym[n]=a; c=asm_func(s,a,sym); c+=b'\0'*(-len(c)%4); blob+=c; a+=len(c)
    assert a<=CODE_END,hex(a)
    def put(ad,b): rom[ad-0x8000000:ad-0x8000000+len(b)]=b
    put(CODE,blob.ljust(CODE_END-CODE,b'\0'))
    def tail(ad,name):            # whole-function redirect: push {lr}; bl f; pop {r1}; bx r1
        put(ad,b'\x00\xb5'+bl(ad+2,sym[name])+b'\x02\xbc'+b'\x08\x47')
    tail(0x80052a0,'measure'); tail(0x8015004,'strw'); tail(0x801503c,'strtiles')
    for c in (0x80149D6,0x8049A6A,0x8049C30,0x8049CE2): put(c,bl(c,sym['draw']))
    put(0x80147fc,bl(0x80147fc,sym['hook_copy']))
    put(0x8014e2a,bl(0x8014e2a,sym['hook_fmt']))
    # typewriter default handler: r5 = slot
    put(0x8015734,b'\x28\x1c'+bl(0x8015736,sym['typechar'])+b'\x81\x46'+b'\x11\xe0')   # b 0x8015762
    put(0x8014bd2,b'\xc0\x46\xc0\x46')   # fixed-width object: no separate clear, the copy covers the line
    # number formatter 0x8014CE0: write one-byte digits in the new font. The original stores two-byte
    # digits with STRH, which lands on the wrong address when the text before the number has an odd length.
    dig=asm_at('adds r0,#0x30\nstrb r0,[r6]\nadds r6,#1\nnop\nnop')
    for a in (0x8014d6c,0x8014dca,0x8014dfc): put(a,dig)
    put(0x8014d36,asm_at('movs r0,#0x2d\nnop\nstrb r0,[r6]\nadds r6,#1'))
    put(0x8014da4,asm_at('movs r4,#0xaa')); put(0x8014da8,asm_at('strb r3,[r6]\nadds r6,#1'))
    put(0x8014e0e,asm_at('adds r0,r7,#0'))
    put(0x8030062,asm_at('adds r0,#0x0d'))   # map command menu: text 3 px further left so 'Attack'/'Status' stay inside the box
    put(0x803011c,asm_at('adds r0,#0x0d'))   # same menu, redraw when the cursor moves
    for a,x in ((0x81cab84,0x84),(0x81cab8c,0x8c),(0x81cab94,0x8c),(0x81cab9c,0x8c)):   # opening credits, Visual Art: 12 px left so the longest name fits
        assert rom[a-0x8000000]==x+12; put(a,bytes([x]))
    assert rom[0x47c34:0x47c36]==b'\x60\x35'; put(0x8047c34,b'\x70\x35')   # opening credits: clear 112 px instead of 96 (longest line: Tsuburaya Productions)
    for a,x in LABEL_X.items():   # database values and status labels a few px further right, so they clear 'Weight' and the number box
        assert rom[a-0x8000000]==x-3; put(a,bytes([x]))
    for a in (0x8036e5e,0x8036e64,0x8036e6a,0x8036e70):   # battle buttons: no icon tiles, the words need the room
        assert rom[a-0x8000000+1]&0xf8==0x80; put(a,asm_at('nop'))
    put(GLYPH,font.GL);put(WIDTH,font.WD);put(EXPAND,font.expand())
    return sym
if __name__=='__main__':
    from emu import SRC
    r=bytearray(open(SRC[0],'rb').read()); s=patch(r)
    for k,v in sorted(s.items(),key=lambda x:x[1]): print('%08X %s'%(v,k))
