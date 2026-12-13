#!/bin/sh
set -eu
PKGDIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
EXPECTED_VERSION="illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
BACKUP_BASE="/var/backups/chuwi-touchpad"
STAMP=$(date -u '+%Y%m%dT%H%M%SZ')
BACKUP="$BACKUP_BASE/$STAMP"
fail() { echo "CHUWI touchpad install: $*" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || fail "must be run as root"
RUNNING_VERSION=$(uname -v)
case "$RUNNING_VERSION" in
    "$EXPECTED_VERSION"|illumos-c893fd03ad) ;;
    *) fail "requires target kernel $EXPECTED_VERSION (found $RUNNING_VERSION)" ;;
esac
[ "$(isainfo -k)" = amd64 ] || fail "requires amd64 kernel"
[ -s "$PKGDIR/BUILD-IDENTITY.txt" ] || fail "missing BUILD-IDENTITY.txt"
grep -Fqx "KERNEL_UNAME_VERSION=$EXPECTED_VERSION" "$PKGDIR/BUILD-IDENTITY.txt" || fail "package identity guard mismatch"
[ -s "$PKGDIR/PACKAGE.SHA256" ] || fail "missing PACKAGE.SHA256"
"$PKGDIR/verify-package.sh" || fail "package verification failed"
mkdir -p "$BACKUP_BASE"
mkdir "$BACKUP" || fail "backup directory already exists: $BACKUP"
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
    status=$?
    trap - 0 HUP INT TERM
    if [ "$status" -ne 0 ]; then
        echo "Installation failed (status $status); restoring files from $BACKUP" >&2
        if "$PKGDIR/rollback.sh" "$BACKUP"; then
            echo "INSTALL_ROLLBACK=PASS" >&2
        else
            rollback_status=$?
            echo "INSTALL_ROLLBACK=FAIL exit=$rollback_status backup=$BACKUP" >&2
        fi
    fi
    exit "$status"
}
trap rollback_on_error 0
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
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
# Register aliases without loading the modules or issuing any I2C operation.
if ! /usr/bin/grep -Eq '^[[:space:]]*intel_lpss_i2c[[:space:]]' /etc/name_to_major; then
    /usr/sbin/add_drv -n -i '"pci8086,54eb"' intel_lpss_i2c
    : > "$BACKUP/added-intel_lpss_i2c"
fi
if ! /usr/bin/grep -Eq '^[[:space:]]*tp_iichid[[:space:]]' /etc/name_to_major; then
    /usr/sbin/add_drv -n -i '"XXXX0000" "PNP0C50"' tp_iichid
    : > "$BACKUP/added-tp_iichid"
fi
trap - 0 HUP INT TERM
printf '%s\n' "$BACKUP" > "$BACKUP_BASE/LAST-INSTALL-BACKUP"
echo "Installed driver files/configuration for $EXPECTED_VERSION."
echo "No modules were loaded; no I2C/MMIO/GPIO hardware operation was issued."
echo "Rollback data: $BACKUP"
