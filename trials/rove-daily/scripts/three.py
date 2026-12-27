import json,os,subprocess as sp,sys,time
from concurrent.futures import ThreadPoolExecutor as P
T='/private/tmp/lfs-trial/'; f=open(T+'out/three.jsonl','a')
def rec(**k): print(json.dumps(k),flush=True); f.write(json.dumps(k)+'\n'); f.flush()
def rv(*a): r=sp.run([T+'scripts/rv','api',*a],capture_output=True,text=True); return json.loads(r.stdout.strip().splitlines()[-1])
def wait(m):
    while os.getloadavg()[0]>m: time.sleep(5)
def heavy(d,log,*c):
    wait(20); l=os.getloadavg()[0]; o=open(T+'out/'+log,'w'); t=time.time(); r=sp.run(['/tmp/heavy.sh',T+'scripts/clean.sh',*c],cwd=d,stdout=o,stderr=o,env={**os.environ,'HEAVY_STAGGER':'0'})
    return dict(s=round(time.time()-t,1),rc=r.returncode,load=round(l,1))
for kind in sys.argv[1:]:
    wait(8); t0=time.time(); ids=[]; dirs=[]
    for i in range(3):
        a=['add','--repo',T+'rove','--title',f'three {kind} {i}','--branch',f'trial/three-{kind}-{i}-{int(t0)}','--start','--command','bash --norc --noprofile -i','--no-parent']+(['--workspace','layerfs'] if kind=='layerfs' else [])
        ids.append(rv(*a)['taskId']); dirs.append(rv('get-task','--task-id',ids[-1])['task']['worktreePath'])
    rec(kind=kind,step='open x3',total=round(time.time()-t0,1))
    rec(kind=kind,step='setup, one after another',each=[heavy(d,f'three-{kind}-setup{i}.log','bun','run','setup') for i,d in enumerate(dirs)])
    wait(8); t1=time.time()
    with P(3) as p:
        u=p.submit(heavy,dirs[0],f'three-{kind}-unit.log','bun','run','--cwd','packages/rove','test:fast'); time.sleep(5)
        c=[p.submit(heavy,d,f'three-{kind}-tc{i}.log','bun','run','typecheck') for i,d in enumerate(dirs[1:])]
        rec(kind=kind,step='1 unit + 2 typecheck',typecheck=[x.result() for x in c],unit=u.result(),total=round(time.time()-t1),load_end=round(os.getloadavg()[0],1))
    t2=time.time(); r=[rv('delete','--task-id',i,'--wait','--force').get('status') for i in ids]
    rec(kind=kind,step='close x3',status=r,total=round(time.time()-t2,1))
