#!/bin/bash
export LAYERFS_TRIAL_UNIX=1 LAYERFS_TRIAL_FRESH=1
export LAYERFS_NFS_MOUNT="/sbin/mount_nfs -o vers=3,proto=ticotsord,port=/tmp/fskit-trial/out/s{port},mountport=/tmp/fskit-trial/out/s{port},locallocks,nfc,noatime,actimeo=60,rsize=262144,wsize=262144,soft,intr,dumbtimer,timeo=300,retrans=6,mutejukebox,nobrowse </tmp/fskit-trial/out/s{port}>:{export} {dir}"
exec /tmp/fskit-trial/lfs/fresh/bin/real-daemon "$@"
