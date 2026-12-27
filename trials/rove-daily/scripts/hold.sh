#!/bin/bash
# started by launchd: one read of the mount per program, logs when each returns
f=$(cat /private/tmp/lfs-trial/out/dir-lfs)/README.md; o=/private/tmp/lfs-trial/out/hold.log; N=/Users/jacksonc/.nvm/versions/node/v22.23.2/bin/node
echo "$(date +%T) start" >> $o
( s=$SECONDS; $N -e "try{console.log('read',require('fs').readFileSync('$f').length)}catch(e){console.log(e.code)}" >> $o 2>&1; echo "$(date +%T) node returned after $((SECONDS-s))s rc=$?" >> $o ) &
( s=$SECONDS; $N -e "try{require('fs').readFileSync('$f')}catch(e){}" & p=$!; sleep 5; a=$(ps -o state= -p $p); kill -9 $p; sleep 1; ps -p $p >/dev/null && r=still-there || r=gone; echo "$(date +%T) node 2: state=$a after 5s; after kill -9: $r" >> $o ) &
wait; echo "$(date +%T) END" >> $o
