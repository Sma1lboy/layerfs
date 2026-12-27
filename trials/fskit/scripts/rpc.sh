#!/bin/bash
# rpc.sh FILES cmd... : client RPC delta per file
n=$1; shift
snap(){ nfsstat -c 2>/dev/null | awk '/^RPC Info/{exit} /[A-Za-z]/{split($0,h);k=NF;next} NF==k{for(i=1;i<=NF;i++)print h[i],$i}'; }
snap >/tmp/fskit-trial/out/a; "$@"; snap >/tmp/fskit-trial/out/b
join <(sort /tmp/fskit-trial/out/a) <(sort /tmp/fskit-trial/out/b) | awk -v n=$n '$3>$2{printf "%s=%.2f ",$1,($3-$2)/n} END{print "(per file)"}'
