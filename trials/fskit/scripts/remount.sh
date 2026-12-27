#!/bin/bash
# remount.sh TARGET : drop client (and server) caches by a real unmount and mount
. /tmp/fskit-trial/scripts/env.sh; t=$1
case $t in
msdos|exfat|hfsram|apfsimg) dev=$(mount | awk -v m="/private$T/mnt/$t" '$3==m{print $1}'); diskutil unmount $dev && diskutil mount -mountPoint $T/mnt/$t $dev;;
*) export LAYERFS_ROOT=$T/lfs/root-$t; L=$T/lfs/$t/bin/layerfs; n=$(cat $T/lfs/$t.ws)
 $L workspace commit host:$n -m x && $L workspace unmount host:$n && $L workspace mount t/empty $n --host --path $T/mnt/$t --name $n;;
esac
