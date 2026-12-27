"""open.py N: open N working folders each way, alternating, all kept open."""
import json,os,subprocess as sp,sys,time,threading
T='/tmp/fskit-trial';SRC=T+'/src';L=T+'/lfs/pkg/bin/layerfs';N=int(sys.argv[1])
env={**os.environ,'LAYERFS_ROOT':T+'/lfs/root','LAYERFS_CALLER':'trial'}
DIRS=[d.strip().rstrip('/') for d in open(T+'/out/dirs')]
CLONE='my $r = syscall(462, -2, $ARGV[0], -2, $ARGV[1], 0); if ($r != 0) { print STDERR "clonefileat: $!\\n"; exit 1 }'
out=open(T+'/out/open.jsonl','a')
def run(*a,cwd=None):
    r=sp.run(a,cwd=cwd,env=env,capture_output=True,text=True)
    if r.returncode: raise SystemExit(f'{a}: {r.stderr[-400:]}')
    return r.stdout
def free():
    sp.run(['sync']);time.sleep(2);s=os.statvfs(T);return s.f_bavail*s.f_frsize/1e6
def du(p): return int(sp.run(['du','-sk',p],capture_output=True,text=True).stdout.split()[0])/1024
class C:
    def __init__(s): s.t=time.time(); s.m={}
    def lap(s,k): n=time.time(); s.m[k]=round(n-s.t,2); s.t=n
def wait():
    while os.getloadavg()[0]>=11: time.sleep(5)
def rec(**k): print(json.dumps(k),flush=True); out.write(json.dumps(k)+'\n'); out.flush()
head=run('git','rev-parse','HEAD',cwd=SRC).strip()
def use(d,c):
    run('git','status','--short',cwd=d); c.lap('first git status')
    run('bun','-e','await import("react");await import("typescript")',cwd=d+'/packages/rove'); c.lap('bun loads 2 deps')
def wt(i):
    d=f'{T}/bench/wt{i}'; f=free(); c=C()
    run('git','worktree','add','-q','-b',f'w{i}',d,'HEAD',cwd=SRC); c.lap('worktree add')
    names=[x for x in DIRS if os.path.isdir(os.path.dirname(f'{d}/{x}')) and not os.path.lexists(f'{d}/{x}')]
    ps=[sp.Popen(['/usr/bin/perl','-e',CLONE,f'{SRC}/{x}',f'{d}/{x}']) for x in names]
    if any([p.wait() for p in ps]): raise SystemExit('clone failed')
    c.lap('clone deps'); tot=sum(c.m.values()); use(d,c)
    rec(side='worktree',i=i,ready=round(tot,2),**c.m,disk_mb=round(f-free()),load=round(os.getloadavg()[0],1))
def lf(i):
    d=f'{T}/bench/lf{i}'; os.mkdir(d); f=free(); u=du(T+'/lfs/root'); c=C()
    run(L,'branch','fork','t/rove',f'b{i}'); c.lap('fork'); run(L,'workspace','mount','t/rove',f'b{i}','--host','--path',d,'--name',f'b{i}'); c.lap('mount')
    run('git','-C',d,'fetch','-q',SRC,head); c.lap('git fetch'); run('git','-C',d,'checkout','-q','-b',f'w{i}',head); c.lap('git checkout')
    run(L,'workspace','commit',f'host:b{i}','-m','start'); c.lap('commit'); tot=sum(c.m.values()); assert os.path.ismount(d); use(d,c)
    rec(side='layerfs',i=i,ready=round(tot,2),**c.m,disk_mb=round(f-free()),root_mb=round(du(T+'/lfs/root')-u),load=round(os.getloadavg()[0],1))
if not os.path.exists(T+'/lfs/root'):
    os.mkdir(T+'/lfs/root'); run(L,'home','init'); run(L,'store','create','t'); f=free(); c=C()
    run(L,'project','init','t/rove',SRC); c.lap('import'); rec(side='layerfs-import',**c.m,disk_mb=round(f-free()),root_mb=round(du(T+'/lfs/root')))
for i in range(1,N+1):
    for s in ((wt,lf) if i%2 else (lf,wt)): wait(); s(i)
