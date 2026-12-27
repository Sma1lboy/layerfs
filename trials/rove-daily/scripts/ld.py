"""ld.py LABEL OUT cmd... : run cmd as a launchd job of this user, wait up to 25 s"""
import plistlib,subprocess as s,sys,os,time
l,o,*c=sys.argv[1:]; p=f'/private/tmp/lfs-trial/out/{l}.plist'; u=f'gui/{os.getuid()}'
plistlib.dump(dict(Label=l,RunAtLoad=True,ProgramArguments=c,StandardOutPath=o,StandardErrorPath=o,EnvironmentVariables={'HOME':os.environ['HOME'],'PATH':os.environ['HOME']+'/.bun/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'}),open(p,'wb'))
open(o,'w').close(); t=time.time(); s.run(['launchctl','bootstrap',u,p])
while time.time()-t<20 and 'END' not in open(o).read(): time.sleep(.2)
time.sleep(.3); print(l,f'{time.time()-t:.1f}s',open(o).read().strip()[-220:]); s.run(['launchctl','bootout',f'{u}/{l}'],capture_output=True)
