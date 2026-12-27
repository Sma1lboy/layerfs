"""sess.py ROUNDS OUT : open and close a session of each kind, alternating."""
import json,os,subprocess as sp,sys,time
T='/private/tmp/lfs-trial'; RV=T+'/scripts/rv'; REPO=T+'/rove'
def rv(*a,ok=True):
    t=time.time(); r=sp.run([RV,'api',*a],capture_output=True,text=True,timeout=600); s=time.time()-t
    try: j=json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: j={'raw':(r.stdout+r.stderr)[-600:]}
    if ok and (r.returncode or 'raw' in j): raise SystemExit(f'{a}: rc={r.returncode} {r.stdout[-500:]} {r.stderr[-500:]}')
    return s,j
def wait():
    while os.getloadavg()[0]>=11: time.sleep(3)
def free():
    s=os.statvfs(T); return s.f_bavail*s.f_frsize/1e6
def pool_ready():
    d=[os.path.join(p,'.rove-pool') for p,ds,_ in [next(os.walk(x)) for x in roots()] if '.rove-pool' in ds]
    return sum(len(os.listdir(x)) for x in d)
def roots():
    import glob; return glob.glob(T+'/home/.rove/worktrees/rove-*')
if __name__=='__main__':
    f=open(sys.argv[2],'a')
    for r in range(int(sys.argv[1])):
        for kind in (['layerfs','worktree','pool'] if r%2==0 else ['pool','worktree','layerfs']):
            wait()
            a=['add','--repo',REPO,'--title',f'{kind} {r} {int(time.time())}','--start','--command','bash --norc --noprofile -i','--no-parent']
            if kind=='layerfs': a+=['--workspace','layerfs']
            if kind=='worktree': a+=['--base-branch','main~0']
            b=free(); o,j=rv(*a); t=j.get('task',j); tid=t.get('id') or j.get('taskId'); _,g=rv('get-task','--task-id',tid); d=g['task']['worktreePath']
            nm=os.path.isdir(d+'/node_modules'); mnt=os.path.ismount(d); time.sleep(1)
            c,k=rv('delete','--task-id',tid,'--wait','--force',ok=False)
            x=dict(kind=kind,round=r,open=round(o,2),close=round(c,2),node_modules=nm,mount=mnt,gone=not os.path.exists(d),load=round(os.getloadavg()[0],1),reply=json.dumps(k)[:160]); f.write(json.dumps(x)+'\n'); f.flush(); print(json.dumps(x),flush=True)
            time.sleep(4)
