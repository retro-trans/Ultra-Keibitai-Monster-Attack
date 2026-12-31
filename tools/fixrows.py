"""fixrows.py < edits : each line 'N|new text' (script), 'qN|text' (quotes) or 'ADDR|text' (strings). Prints before/after; logs to work/review_log.txt"""
import sys,re,glob
stage=sys.argv[1] if len(sys.argv)>1 else 'review'
files={}
for f in glob.glob('work/translation/en/*.txt'): files[f]=open(f,encoding='utf8').read().split('\n')
log=open('work/review_log.txt','a',encoding='utf8')
for l in sys.stdin.read().split('\n'):
    if '|' not in l: continue
    k,t=l.split('|',1); q=k[0]=='q'; key=k[1:] if q else k; n=0
    for f,L in files.items():
        b=f.replace('\\','/').split('/')[-1]
        if (q and b!='quotes.txt') or (not q and (b=='quotes.txt' or (len(key)==6)!=(b=='strings.txt'))): continue
        for i,x in enumerate(L):
            if x.split('|',1)[0]==key and '|' in x:
                n+=1
                if x!=key+'|'+t: log.write('%s\t%s\t%s\t%s\n'%(stage,k,x.split('|',1)[1],t)); L[i]=key+'|'+t
                else: print('same',k)
    if n!=1: print('!!',k,n)
for f,L in files.items(): open(f,'w',encoding='utf8',newline='\n').write('\n'.join(L))
