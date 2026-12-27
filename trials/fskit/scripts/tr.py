import sys,collections
P="NULL GETATTR SETATTR LOOKUP ACCESS READLINK READ WRITE CREATE MKDIR SYMLINK MKNOD REMOVE RMDIR RENAME LINK READDIR READDIRPLUS FSSTAT FSINFO PATHCONF COMMIT".split()
R=[]
for l in open('/tmp/fskit-trial/out/trace.txt'):
    a=l.rstrip('\n').split(' ',8)
    if a[4]=='100003':R.append([int(x) for x in a[:8]]+[a[8]])
n=int(sys.argv[1]);R.sort()
if len(sys.argv)>2:
    k=len(R)//2
    while not(R[k][5]==3 and not R[k][8].startswith('._') and R[k][6]==2):k+=1
    z=R[k][0]
    for r in R[k:k+int(sys.argv[2])]:print(f"{(r[0]-z)/1e3:8.1f}us {P[r[5]]:9} {r[8]:14} st={r[6]:<3} serve={(r[1]-r[0])/1e3:6.1f} send={(r[2]-r[1])/1e3:5.1f} after={(r[3]-r[2])/1e3:6.1f}")
c=collections.defaultdict(lambda:[0,0,0,0])
for r in R:
    k=P[r[5]]+(' ._' if r[8].startswith('._') else '');e=c[k];e[0]+=1;e[1]+=r[1]-r[0];e[2]+=r[2]-r[1];e[3]+=r[3]-r[2]
tot=[0]*4
print(f"{'call':16}{'n/file':>7}{'serve us':>9}{'send':>6}{'after':>7}{'per file us':>12}")
for k,e in sorted(c.items(),key=lambda x:-sum(x[1][1:])):
    if e[0]<n/20:continue
    s=sum(e[1:])/1e3/n;print(f"{k:16}{e[0]/n:7.2f}{e[1]/e[0]/1e3:9.1f}{e[2]/e[0]/1e3:6.1f}{e[3]/e[0]/1e3:7.1f}{s:12.1f}")
    for i in range(4):tot[i]+=e[i]
busy=sum(tot[1:])/1e3/n
print('calls/file %.2f; server serve %.1f send %.1f after %.1f = %.1f us/file; span %.1f us/file'%(tot[0]/n,tot[1]/1e3/n,tot[2]/1e3/n,tot[3]/1e3/n,busy,(R[-1][3]-R[0][0])/1e3/n))
