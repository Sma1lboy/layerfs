#!/bin/bash
# cargo.sh TARGET REPO : parallel cargo build, sources and target in a new folder on that mount
. /tmp/fskit-trial/scripts/env.sh; d=$(mktemp -d $T/mnt/$1/cg.XXXXXX); git -C $2 archive HEAD | tar x -C $d; cd $d
s=$(date +%s); CARGO_TARGET_DIR=$d/target cargo build --offline --locked -p layerfs-daemon > $T/out/cargo-$1.log 2>&1; rc=$?; e=$(date +%s)
echo "$1 rc=$rc $((e-s))s $(grep -E '^error' $T/out/cargo-$1.log | head -2)"
