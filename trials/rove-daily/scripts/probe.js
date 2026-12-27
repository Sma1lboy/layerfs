const {execFile}=require('child_process'); const f=process.argv[2]
const run=(n,c,a)=>new Promise(r=>{const t=Date.now();execFile(c,a,{timeout:3000,killSignal:'SIGKILL'},(e,o)=>{console.log(n,Date.now()-t+'ms',e?(e.killed?'TIMEOUT, killed':'exit '+e.code+' '+(e.stderr||e.message).trim().split('\n').pop().slice(0,60)):'ok');r()})})
;(async()=>{await run('ls dir','/bin/ls',[f]);await run('cat file','/bin/cat',[f+'/README.md']);await run('git status','/usr/bin/git',['-C',f,'status','--short']);console.log('END')})()
