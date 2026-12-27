"""feat.py DIR : what works on this file system"""
import os,sys,socket,sqlite3,mmap,fcntl,subprocess,unicodedata,shutil,stat
D=os.path.join(sys.argv[1],'feat'); shutil.rmtree(D,ignore_errors=True); os.mkdir(D); os.chdir(D)
def t(name,f):
    try: r=f(); print(f'  {name:26} {"ok" if r in(None,True) else r}')
    except Exception as e: print(f'  {name:26} FAIL {type(e).__name__}: {e}')
def sock():
    s=socket.socket(socket.AF_UNIX); s.bind('s'); s.listen(1); c=socket.socket(socket.AF_UNIX); c.connect('s'); a,_=s.accept(); c.send(b'x'); assert a.recv(1)==b'x'
def fifo(): os.mkfifo('p'); assert stat.S_ISFIFO(os.stat('p').st_mode)
def wal():
    c=sqlite3.connect('w.db'); m=c.execute('pragma journal_mode=wal').fetchone()[0]
    c.execute('create table t(a)'); c.execute('insert into t values(1)'); c.commit()
    n=sqlite3.connect('w.db').execute('select count(*) from t').fetchone()[0]; assert n==1
    return True if m=='wal' else f'falls back to {m}'
def mm():
    with open('m','wb') as f: f.write(b'a'*65536)
    with open('m','r+b') as f:
        m=mmap.mmap(f.fileno(),0); m[100:103]=b'xyz'; m.flush(); m.close()
    assert open('m','rb').read()[100:103]==b'xyz'
def names():
    bad=[]
    for form in('NFC','NFD'):
        for w in('中文文件.txt','ガギグ.txt','한국어.txt','café.txt'):
            d='n'+form; os.makedirs(d,exist_ok=True); p=os.path.join(d,unicodedata.normalize(form,w))
            open(p,'w').write(w); 
            if open(p).read()!=w or not os.path.exists(p): bad.append(form+w)
            l=os.listdir(d)
            if unicodedata.normalize(form,w) not in l: bad.append(f'{form} {w} listed in another form')
    return True if not bad else '; '.join(bad)
def lock():
    a=open('l','w'); fcntl.flock(a,fcntl.LOCK_EX); r=subprocess.run([sys.executable,'-I','-c','import fcntl,sys\ntry: fcntl.flock(open("l"),fcntl.LOCK_EX|fcntl.LOCK_NB); print("got")\nexcept BlockingIOError: print("held")'],capture_output=True,text=True).stdout.strip(); assert r=='held',r
def link(): open('h','w').write('1'); os.link('h','h2'); assert os.stat('h').st_nlink==2
def sym(): os.symlink('h','sy'); assert os.readlink('sy')=='h'
def xa(): open('x','w').close(); subprocess.run(['/usr/bin/xattr','-w','user.a','b','x'],check=True,capture_output=True); assert subprocess.run(['/usr/bin/xattr','-p','user.a','x'],capture_output=True,text=True).stdout.strip()=='b'
def ou():
    f=open('ou','w+'); f.write('abc'); f.flush(); os.unlink('ou'); f.seek(0); assert f.read()=='abc'
def mode(): open('e','w').close(); os.chmod('e',0o755); assert os.stat('e').st_mode&0o777==0o755
def excl(): open('Case','w').close(); return 'case-insensitive' if os.path.exists('case') else True
for n,f in dict(unix_socket=sock,named_pipe=fifo,sqlite_WAL=wal,mmap_write=mm,names_CJK_accents=names,flock=lock,hard_link=link,symlink=sym,xattr=xa,open_unlinked=ou,chmod_exec=mode,case_sensitive=excl).items(): t(n,f)
os.chdir('/'); shutil.rmtree(D,ignore_errors=True)
