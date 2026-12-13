#!/bin/sh
set -eu
[ "$#" -eq 1 ] || { echo "usage: rollback.sh backup-directory" >&2; exit 2; }
BACKUP=$1
[ -d "$BACKUP" ] || { echo "backup directory not found: $BACKUP" >&2; exit 1; }
if [ -f "$BACKUP/added-tp_iichid" ]; then
    /usr/sbin/rem_drv -n tp_iichid
fi
if [ -f "$BACKUP/added-intel_lpss_i2c" ]; then
    /usr/sbin/rem_drv -n intel_lpss_i2c
fi
for rel in \
    kernel/drv/amd64/tp_iichid \
    kernel/drv/amd64/intel_lpss_i2c \
    kernel/drv/amd64/i2cnex \
    kernel/drv/intel_lpss_i2c.conf \
    etc/dacf.conf
do
    if [ -f "$BACKUP/$rel.present" ]; then
        mkdir -p "/$(dirname "$rel")"
        cp -p "$BACKUP/$rel" "/$rel"
    elif [ -f "$BACKUP/$rel.absent" ]; then
        rm -f "/$rel"
    else
        echo "rollback state missing for /$rel" >&2
        exit 1
    fi
done
echo "Files and package-added aliases restored from $BACKUP."
