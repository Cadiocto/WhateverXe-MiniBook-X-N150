#!/bin/sh
set -eu
PKGDIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
EXPECTED_VERSION="illumos-c893fd03ad"
BACKUP_BASE="/var/backups/chuwi-touchpad"
STAMP=$(date -u '+%Y%m%dT%H%M%SZ')
BACKUP="$BACKUP_BASE/$STAMP"
MANIFEST="$PKGDIR/PACKAGE.SHA256"
fail() { echo "CHUWI touchpad install: $*" >&2; exit 1; }
[ "$(uname -v)" = "$EXPECTED_VERSION" ] || fail "requires kernel $EXPECTED_VERSION (found $(uname -v))"
[ "$(isainfo -k)" = "amd64" ] || fail "requires amd64 kernel"
[ -s "$MANIFEST" ] || fail "missing PACKAGE.SHA256"
while read -r expected relpath; do
    [ -n "$expected" ] || continue
    actual=$(/usr/bin/digest -a sha256 "$PKGDIR/$relpath") || fail "cannot hash $relpath"
    [ "$actual" = "$expected" ] || fail "checksum mismatch: $relpath"
done < "$MANIFEST"
mkdir -p "$BACKUP"
copy_or_mark_absent() {
    rel="$1"
    if [ -e "/$rel" ]; then
        mkdir -p "$BACKUP/$(dirname "$rel")"
        cp -p "/$rel" "$BACKUP/$rel"
        : > "$BACKUP/$rel.present"
    else
        mkdir -p "$BACKUP/$(dirname "$rel")"
        : > "$BACKUP/$rel.absent"
    fi
}
install_one() {
    rel="$1"
    copy_or_mark_absent "$rel"
    mkdir -p "/$(dirname "$rel")"
    cp -p "$PKGDIR/$rel" "/$rel"
}
rollback_on_error() {
    echo "Installation failed; restoring files from $BACKUP" >&2
    "$PKGDIR/rollback.sh" "$BACKUP" || true
    exit 1
}
trap rollback_on_error HUP INT TERM
install_one kernel/drv/amd64/i2cnex
install_one kernel/drv/amd64/intel_lpss_i2c
install_one kernel/drv/amd64/tp_iichid
install_one kernel/drv/intel_lpss_i2c.conf
copy_or_mark_absent etc/dacf.conf
for rule in \
    'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config post-attach -' \
    'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config pre-detach -'
do
    /usr/bin/grep -Fqx "$rule" /etc/dacf.conf || echo "$rule" >> /etc/dacf.conf
done
# Register aliases only when not already present. No module load or bus access.
if ! /usr/bin/grep -Eq '^[[:space:]]*intel_lpss_i2c[[:space:]]' /etc/name_to_major; then
    /usr/sbin/add_drv -n -i '"pci8086,54eb"' intel_lpss_i2c
    : > "$BACKUP/added-intel_lpss_i2c"
fi
if ! /usr/bin/grep -Eq '^[[:space:]]*tp_iichid[[:space:]]' /etc/name_to_major; then
    /usr/sbin/add_drv -n -i '"XXXX0000" "PNP0C50"' tp_iichid
    : > "$BACKUP/added-tp_iichid"
fi
trap - HUP INT TERM
echo "$BACKUP" > "$PKGDIR/INSTALL-BACKUP-PATH"
echo "Installed files for $EXPECTED_VERSION. No modules were loaded; no I2C transaction was issued."
echo "Rollback data: $BACKUP"
