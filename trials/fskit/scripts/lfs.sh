#!/bin/bash
# lfs.sh up|down VARIANT : each variant has its own root, daemon and mount point mnt/VARIANT
. /tmp/fskit-trial/scripts/env.sh
v=$2; [ $v = pkg ] && b=$T/lfs/pkg/bin || b=$T/lfs/$v/bin
export LAYERFS_ROOT=$T/lfs/root-$v; L=$b/layerfs
case $1 in
up) if [ ! -d $LAYERFS_ROOT ]; then mkdir -p $LAYERFS_ROOT; timeout 60 $L home init >/dev/null; timeout 60 $L store create t >/dev/null; timeout 60 $L project init t/empty $T/lfs/empty >/dev/null; fi
 n=w$RANDOM$RANDOM; mkdir -p $T/mnt/$v; timeout 60 $L branch fork t/empty $n >/dev/null; timeout 60 $L workspace mount t/empty $n --host --path $T/mnt/$v --name $n >/dev/null && echo $n > $T/lfs/$v.ws;;
down) timeout 120 $L workspace unmount host:$(cat $T/lfs/$v.ws) --discard >/dev/null || echo "FORCE: umount -f $T/mnt/$v";;
*) shift 2; exec timeout 300 $L "$@";;
esac
