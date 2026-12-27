import json,sys,collections,statistics as s
R=collections.defaultdict(list);O=[];C=[]
for l in open(sys.argv[1]):
    x=json.loads(l)
    if 'error' in x: print('ERR',x['op'],x['target'],x['error'][-160:]); continue
    R[x['op'],x['target']].append(x['s']); O+= [x['op']] if x['op'] not in O else []; C+=[x['target']] if x['target'] not in C else []
print(f"{'seconds':22}"+''.join(f'{c:>22}' for c in C))
for o in O: print(f'{o:22}'+''.join(f"{f'{s.median(v):.2f} [{min(v):.2f}-{max(v):.2f}] n{len(v)}':>22}" if (v:=R[o,c]) else f"{'-':>22}" for c in C))
