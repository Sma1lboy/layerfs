"""bench.py ROUNDS OUT TARGET... ; TARGET is a folder name below mnt/. Interleaved, fresh folder per run, waits for load < 11."""
import json,os,shutil,subprocess,sys,time,uuid
T='/tmp/fskit-trial'; N=10000
def need(t):
    assert t=="apfs" or os.path.ismount(f"{T}/mnt/{t}"), t+" is not mounted"
def wait():
    n=0
    while os.getloadavg()[0]>=11: time.sleep(5); n+=1
    return n
def fsb(*a):
    r=subprocess.run([T+'/fsb',*map(str,a)],capture_output=True,text=True,timeout=600)
    if r.returncode: return {'op':a[0],'error':r.stderr.strip()[-200:]}
    return json.loads(r.stdout)
def remount(t):
    if t in('nfs','trace','unix','noad'):
        v='pkg' if t=='nfs' else t
        subprocess.run([T+'/scripts/remount.sh',t],check=True,timeout=300,stdout=subprocess.DEVNULL)
    else: subprocess.run([T+'/scripts/remount.sh',t],check=True,timeout=120,stdout=subprocess.DEVNULL)
if __name__=='__main__':
    rounds,out,targets=int(sys.argv[1]),sys.argv[2],sys.argv[3:]
    f=open(out,'a')
    for r in range(rounds):
        order=targets[r%len(targets):]+targets[:r%len(targets)]
        for t in order:
            n=N if t not in('msdos','exfat') else 2000
            d=f'{T}/mnt/{t}/b{uuid.uuid4().hex[:6]}'; os.mkdir(d); e=f'{T}/mnt/{t}/c{uuid.uuid4().hex[:6]}'; os.mkdir(e)
            def rec(x,cache): 
                x.update(target=t,round=r,n=n,cache=cache,load=round(os.getloadavg()[0],1)); f.write(json.dumps(x)+'\n'); f.flush(); print(json.dumps(x),flush=True)
            wait(); rec(fsb('create',d,n,1),'-')
            wait(); rec(fsb('create',e,n,8),'-')
            for op in('stat','read'): rec(fsb(op,d,n,1),'hot')
            wait(); rec(fsb('seqwrite',d,1024,1),'-'); rec(fsb('seqread',d,1024,1),'hot')
            if os.path.exists(T+'/scripts/remount.sh') and t!='apfs':
                remount(t); wait()
                rec(fsb('stat',d,n,1),'cold'); remount(t); wait(); rec(fsb('read',d,n,1),'cold'); rec(fsb('seqread',d,1024,1),'cold')
            rec(fsb('unlink',d,n,1),'-')
            shutil.rmtree(d); shutil.rmtree(e)
