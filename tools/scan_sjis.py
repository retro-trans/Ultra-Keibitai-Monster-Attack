"""Scan the ROM for Shift-JIS runs. Writes work/source/sjis_scan.txt (local only)."""
import re,sys,glob
d=open(glob.glob('work/source/*.gba')[0],'rb').read()
pat=re.compile(rb'(?:[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\n\r]){3,}')
out=open('work/source/sjis_scan.txt','w',encoding='utf8')
n=0;buck={}
for m in pat.finditer(d,0,0x5ba078):
    s=m.group()
    if len(re.findall(rb'[\x82\x83][\x40-\xf1]',s))<2: continue
    try:t=s.decode('cp932')
    except:continue
    k=sum(1 for c in t if '\u3040'<=c<='\u30ff')
    if k<2: continue
    n+=1;buck[m.start()>>12]=buck.get(m.start()>>12,0)+1
    out.write('%06X %s\n'%(m.start(),t.replace('\n','\\n').replace('\r','\\r')))
print(n)
for k in sorted(buck): print(hex(k<<12),buck[k],end='  ')
