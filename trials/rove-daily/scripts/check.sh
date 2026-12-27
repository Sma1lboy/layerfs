#!/bin/bash
# check.sh KIND ROUND STEP... : run steps inside that session's folder through heavy.sh, record seconds
T=/private/tmp/lfs-trial; k=$1; r=$2; shift 2; d=$(cat $T/out/dir-$k); cd $d
for s in "$@"; do
 while [ $(sysctl -n vm.loadavg | awk '{print ($2>=11)}') = 1 ]; do sleep 3; done
 case $s in
 typecheck) c="bun run typecheck";; prepr) c="bun run pre-pr -- --no-fetch --no-cache --jobs 4 --body-file $T/bodies/pr.md";;
 unit) c="bun run --cwd packages/rove test:fast";; socket) c="bun run --cwd packages/rove test:socket";; web) c="bun run --filter rove-web build";; webtest) c="bun run --filter rove-web test";; esac
 l=$T/out/$k-$r-$s.log
 HEAVY_STAGGER=0 /tmp/heavy.sh /bin/bash -c "a=\$(perl -MTime::HiRes=time -e 'print time'); $T/scripts/clean.sh $c > $l 2>&1; rc=\$?; b=\$(perl -MTime::HiRes=time -e 'print time'); echo \"$k $r $s rc=\$rc \$(echo \"\$b-\$a\" | bc)s load=\$(sysctl -n vm.loadavg | awk '{print \$2}')\" | tee -a $T/out/checks.txt"
done
