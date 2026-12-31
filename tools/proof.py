"""proof.py : mechanical proofreading of the English (doubled words, spacing, quotes, brackets, odd words, sentence ends)."""
import re,glob,collections,sys
sys.path.insert(0,'tools'); import review
S,T=review.load(); R=[(str(k),v) for k,v in sorted(T.items())]
for f in('quotes','strings'):
    for l in open('work/translation/en/%s.txt'%f,encoding='utf8'):
        if '|' in l: a,t=l.rstrip('\n').split('|',1); R.append((f[0]+a,t))
bad=[]
for k,t in R:
    for n,p in (('double word',r'\b(\w+) \1\b'),('spacing',r'  |\s[,.!?]|[,;]\w'),('dots',r'\.\.|…\.'),('punct',r'[!?]{3}|,,|\.,'),('jp',r'[\u3040-\u30ff\u4e00-\u9fff]'),('apos',r"[\u2018\u2019\u201c\u201d]")):
        if re.search(p,t): bad.append((n,k,t))
W=collections.Counter(w for k,t in R for w in re.findall(r"[A-Za-z][A-Za-z'-]+",t))
spk=collections.Counter(m[1] for k,t in R if k.isdigit() for m in [re.match(r'([A-Z][A-Za-z. ]{1,18}):',t)] if m)
if __name__=='__main__':
    for b in bad: print(*b)
    print(spk)
    # message level: brackets / quotes balance and final punctuation
    cur='';st=0
    for i,s in enumerate(S):
        t=T[i]
        if re.match(r'[A-Z][A-Za-z. ]{1,18}: ',t): 
            if cur and (cur.count('"')%2 or cur.count('(')!=cur.count(')')): print('unbalanced',st,cur)
            cur=t; st=i
        elif s['op'] in('4D','4E','4F'): cur=''
        else: cur+=' '+t
    if len(sys.argv)>1: print(' '.join(sorted(w for w,c in W.items() if c==1 and w[0].islower())))
