"""replay.py RUN PREFIX START OUT1 OUT2 ... : repeat logged playtest routes on the newest build, one after another.
START is a state of the run (or boot); every OUTn is a route name in RUN/route.log (its last logged keys are used). The new states
and frames are called PREFIX+OUTn, and each step starts from the one before, so the whole chain runs on one build. Begin with a
route that contains 'reset' or with boot to make it a cold boot. NAME=line picks a certain line of the log. PT_LOG=RUN2 reads the routes from another run."""
import sys,re,subprocess,os
sys.path.insert(0,__file__.replace('\\','/').rsplit('/',1)[0])
from emu import ROOT
run,pre,st=sys.argv[1:4]; log={}
L=open(ROOT+'/work/playtests/%s/route.log'%(os.environ.get('PT_LOG') or run),encoding='utf8').read().split('\n')
for i,l in enumerate(L,1):
    m=re.match(r'\S+ (\S+) -> (\S+) : (.*)',l)
    if m: log[m[2]]=m[3]; log['%s=%d'%(m[2],i)]=m[3]
for o in sys.argv[4:]:
    n=pre+o.split('=')[0]; keys=re.sub(r'\+\S+','',log[o])
    r=subprocess.run([sys.executable,ROOT+'/tools/session.py',run,st,n,keys],capture_output=True,text=True,encoding='utf8',cwd=ROOT)
    print((r.stdout.strip().split('\n')[-1] or r.stderr)[:400],flush=True); st=n
    if r.returncode: print(r.stderr[-600:]); break
