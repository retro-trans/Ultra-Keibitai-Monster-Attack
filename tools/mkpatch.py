"""mkpatch.py make SRC DST PATCH.bps | apply SRC PATCH.bps OUT : BPS patch maker and applier (byuu's BPS1 format)"""
import sys,zlib,struct,hashlib
def num(n):
    o=bytearray()
    while True:
        x=n&127; n>>=7
        if n==0: o.append(x|128); return bytes(o)
        o.append(x); n-=1
def make(s,t):
    o=bytearray(b'BPS1')+num(len(s))+num(len(t))+num(0); i=0; n=len(t); K=16; idx={}
    # tokens: SourceRead for equal runs, TargetRead for the rest, TargetCopy for long single-byte runs
    def lit(a,b):
        if b>a: o.extend(num((b-a-1)<<2|1)+t[a:b])
    st=0; rel=0
    while i<n:
        if i<len(s) and s[i]==t[i]:
            j=i
            step=4096
            while j+step<=min(n,len(s)) and s[j:j+step]==t[j:j+step]: j+=step
            while j<n and j<len(s) and s[j]==t[j]: j+=1
            if j-i>=6 or j==n: lit(st,i); o.extend(num((j-i-1)<<2)); st=i=j; continue
            i=j; continue
        c=t[i]; j=i
        while j<n and t[j]==c: j+=1
        if j-i>=16:
            lit(st,i+1); f=i; d=f-rel; o.extend(num((j-i-2)<<2|3)+num(abs(d)<<1|(d<0))); rel=f+(j-i-1); st=i=j; continue
        i=j if j>i else i+1
    lit(st,n)
    o+=struct.pack('<II',zlib.crc32(s),zlib.crc32(t)); return bytes(o)+struct.pack('<I',zlib.crc32(o))
def apply(s,p):
    assert p[:4]==b'BPS1' and zlib.crc32(p[:-4])==struct.unpack('<I',p[-4:])[0],'patch damaged'
    sc,tc=struct.unpack('<II',p[-12:-4]); assert zlib.crc32(s)==sc,'this patch is for a different ROM'
    k=4
    def rd():
        nonlocal k
        d=0;sh=1
        while True:
            x=p[k];k+=1; d+=(x&127)*sh
            if x&128: return d
            sh<<=7; d+=sh
    rd();n=rd();m=rd();k+=m; o=bytearray(); sr=tr=0
    while k<len(p)-12:
        v=rd();l=(v>>2)+1;c=v&3
        if c==0:o+=s[len(o):len(o)+l]
        elif c==1:o+=p[k:k+l];k+=l
        else:
            q=rd(); q=-(q>>1) if q&1 else q>>1
            if c==2: sr+=q;o+=s[sr:sr+l];sr+=l
            else:
                tr+=q
                for _ in range(l):o.append(o[tr]);tr+=1
    assert len(o)==n and zlib.crc32(o)==tc,'result does not match'; return bytes(o)
if __name__=='__main__':
    R=lambda f:open(f,'rb').read(); a=sys.argv
    if a[1]=='make':
        s,t=R(a[2]),R(a[3]); p=make(s,t); assert apply(s,p)==t; open(a[4],'wb').write(p); print(len(p),'bytes; applied to a clean copy: identical')
    else: t=apply(R(a[2]),R(a[3])); open(a[4],'wb').write(t); print('sha1',hashlib.sha1(t).hexdigest())
