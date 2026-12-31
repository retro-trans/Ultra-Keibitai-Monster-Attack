"""Thumb disassembly helper. usage: disasm.py ADDR [LEN]   (literal pools annotated)"""
import sys,struct,capstone
from emu import SRC
d=open(SRC[0],'rb').read()
cs=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
def dis(a,n,rom=d):
    a&=0x1ffffff; out=[]; i=a
    while i<a+n:
        x=next(cs.disasm(rom[i:i+4],0x8000000+i),None)
        if not x: out.append('%08X .hword %04x'%(0x8000000+i,struct.unpack_from('<H',rom,i)[0])); i+=2; continue
        t='%08X %-6s %s'%(x.address,x.mnemonic,x.op_str)
        if x.mnemonic=='ldr' and '[pc' in x.op_str:
            o=int(x.op_str.split('#')[1].rstrip(']'),0) if '#' in x.op_str else 0
            l=((x.address+4)&~3)+o-0x8000000; t+='   ; =%08X'%struct.unpack_from('<I',rom,l)[0]
        out.append(t); i+=x.size
    return '\n'.join(out)
if __name__=='__main__':
    for a in sys.argv[1:]:
        x=a.split(':'); print(dis(int(x[0],16),int(x[1],16) if len(x)>1 else 0x80)); print()
