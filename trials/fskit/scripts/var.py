import sys; sys.path.insert(0,'/tmp/fskit-trial/scripts')
import bench,json,os,shutil,uuid
rounds,out,ts=int(sys.argv[1]),sys.argv[2],sys.argv[3:]; f=open(out,'a')
for r in range(rounds):
    for t in ts[r%len(ts):]+ts[:r%len(ts)]:
        bench.need(t); ds=[f'{bench.T}/mnt/{t}/v{uuid.uuid4().hex[:6]}' for _ in range(2)]
        for d,th in zip(ds,(1,8)):
            os.mkdir(d); bench.wait()
            for op in ('create','unlink'):
                x=bench.fsb(op,d,5000,th); x['op']=op if op=='create' else f'unlink x{th}'; x.update(target=t,round=r,n=5000,cache='-'); f.write(json.dumps(x)+'\n'); f.flush()
            shutil.rmtree(d)
