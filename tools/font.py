"""Convert Fusion Pixel 10px (SIL OFL) to the game's 12-row glyph format.
Single-byte codes 0x20-0x7E plus the extras below. Each glyph: 12 rows of
big-endian u16, MSB leftmost. Returns (glyphs[256*24], widths[256])."""
from PIL import Image,ImageDraw,ImageFont
from emu import ROOT
F=ImageFont.truetype(ROOT+'/tools/font/fusion10/fusion-pixel-10px-proportional-latin.otf',10)
EXTRA={0xA1:'\u2026',0xA2:'\u201c',0xA3:'\u201d',0xA4:'\u2019',0xA5:'\u2018',0xA6:'\u2014',0xA7:'\u00e9',0xA8:'\u00a5',0xA9:'%',0xAA:' ',0xAB:'\u2192',0xAC:'\u00b1',0xAD:'\u2605',0xAE:'\u266a'}   # 0xAA = blank as wide as a digit, for padded numbers
ENC={v:k for k,v in EXTRA.items() if v not in '% '}; ENC['\uff05']=0xA9   # full-width percent in translations = literal % (ASCII % starts a format code)
TOP=0          # extra rows above the ascender
def render(ch):
    im=Image.new('1',(16,16),0); d=ImageDraw.Draw(im); d.fontmode='1'
    d.text((0,TOP-1),ch,1,font=F); w=int(F.getlength(ch))
    return im,w
def build():
    g=bytearray(256*24); W=bytearray(256)
    for c in list(range(0x20,0x7f))+list(EXTRA):
        ch=EXTRA.get(c,chr(c)); im,w=render(ch)
        if c==0xAA: w=int(F.getlength('0'))
        W[c]=w
        assert w<=16
        for y in range(12):
            r=0
            for x in range(16):
                if im.getpixel((x,y)): r|=0x8000>>x
            g[c*24+y*2]=r>>8; g[c*24+y*2+1]=r&255
        for y in range(12,16):
            assert not any(im.getpixel((x,y)) for x in range(16)),(ch,y)
    return bytes(g),bytes(W)
GL,WD=build()
def expand():
    """byte -> 8 nibbles, MSB = leftmost pixel = low nibble"""
    import struct; o=b''
    for b in range(256):
        v=0
        for i in range(8):
            if b>>(7-i)&1: v|=15<<(i*4)
        o+=struct.pack('<I',v)
    return o
ENC['\xa0']=0x20     # keeps two words on one line
def enc(s):
    """text -> bytes. ASCII and extras are single-byte; anything else cp932."""
    o=bytearray()
    for ch in s:
        if ch=='\n':o.append(5)
        elif ch in ENC:o.append(ENC[ch])
        elif 0x20<=ord(ch)<0x7f:o.append(ord(ch))
        else:o+=ch.encode('cp932')
    return bytes(o)
def width(s):
    w=0
    for ch in s:
        if ch in ENC:w+=WD[ENC[ch]]
        elif 0x20<=ord(ch)<0x7f:w+=WD[ord(ch)]
        else:
            c=int.from_bytes(ch.encode('cp932'),'big'); w+=8 if c<=0x853f else 12
    return w
