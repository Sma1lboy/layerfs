import json,sys,collections,statistics as s
R=collections.defaultdict(list);C=[];O=[]
for l in open(sys.argv[1]):
    x=json.loads(l)
    if 'error' in x: print('ERR',x); continue
    k=(x['op']+(f" x{x['threads']}" if x['op']=='create' else ''),x['cache']);v=x.get('MiBps') or x['ms']*1000/x['n']
    R[k,x['target']].append(v)
    if k not in O:O.append(k)
    if x['target'] not in C:C.append(x['target'])
print('us per file (seq: MiB/s); median [min-max]');print(f"{'':18}"+''.join(f'{c:>20}' for c in C))
for k in O:
    print(f"{k[0]+' '+k[1]:18}"+''.join(f"{(f'{s.median(v):.0f} [{min(v):.0f}-{max(v):.0f}]' if (v:=R.get((k,c))) else '-'):>20}" for c in C))
