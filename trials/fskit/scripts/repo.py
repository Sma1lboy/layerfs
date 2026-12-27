import sys; sys.path.insert(0,'/tmp/fskit-trial/scripts')
import bench,json,os,shutil,subprocess,time
T=bench.T; rounds,out,ts=int(sys.argv[1]),sys.argv[2],sys.argv[3:]; f=open(out,'a')
env={**os.environ,'BUN_INSTALL_CACHE_DIR':T+'/buncache'}
def go(op,cmd,cwd=None,**k):
    bench.wait(); a=time.time(); r=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=900); s=time.time()-a
    x=dict(op=op,s=round(s,2),load=round(os.getloadavg()[0],1),**k)
    if r.returncode: x['error']=(r.stderr or r.stdout)[-300:]
    f.write(json.dumps(x)+'\n'); f.flush(); print(json.dumps(x),flush=True); return r
for r in range(rounds):
    for t in ts[r%len(ts):]+ts[:r%len(ts)]:
        k=dict(target=t,round=r)
        if t!='apfs': subprocess.run([T+'/scripts/lfs.sh','down',t]); subprocess.run([T+'/scripts/lfs.sh','up',t],check=True)
        bench.need(t); d=f'{T}/mnt/{t}/repo'
        if t=='apfs': shutil.rmtree(d,ignore_errors=True)
        go('git clone (10k files)',['git','clone','-q','file://'+T+'/src',d],**k)
        go('git status 1st',['git','status','--short'],d,**k); go('git status hot',['git','status','--short'],d,**k)
        go('bun install (104k)',['bun','install','--frozen-lockfile','--ignore-scripts'],d,**k)
        go('git status after',['git','status','--short'],d,**k)
        if t=='apfs': shutil.rmtree(d)
        else: subprocess.run([T+'/scripts/lfs.sh','down',t]); subprocess.run([T+'/scripts/lfs.sh','up',t],check=True)
