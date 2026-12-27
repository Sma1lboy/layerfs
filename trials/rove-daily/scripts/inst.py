import json,os,re,shutil,subprocess as sp,time
T='/private/tmp/lfs-trial/'; D={k:open(T+'out/dir-'+k).read().strip() for k in('wt','lfs')}; f=open(T+'out/inst2.jsonl','a')
def go(k,op,r):
    while os.getloadavg()[0]>=11: time.sleep(3)
    t=time.time(); x=sp.run([T+'scripts/clean.sh','bun','install','--frozen-lockfile'],cwd=D[k],capture_output=True,text=True); s=time.time()-t
    j=dict(target=k,op=op,round=r,s=round(s,2),rc=x.returncode,load=round(os.getloadavg()[0],1),said=(x.stdout+x.stderr).strip().splitlines()[-1][:90]); f.write(json.dumps(j)+'\n'); f.flush(); print(j)
def put(k,v):
    for n in('package.json','bun.lock'): shutil.copyfile(f'{T}out/lk/{v}/{n}',f'{D[k]}/{n}')
for r in range(3):
    for k in(('lfs','wt') if r%2==0 else ('wt','lfs')):
        put(k,'old'); go(k,'unchanged',r); put(k,str(r)); go(k,'few packages',r)
for k in D: put(k,'old'); go(k,'restore',9)
