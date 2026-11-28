#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
"$ROOT/preflight.sh"

[ "$(id -u)" -eq 0 ] || {
    echo "ERROR: run as root"
    exit 1
}
[ -s /kernel/drv/amd64/iwx ] || {
    echo "ERROR: module is not installed; run install-manual.sh first"
    exit 1
}
[ -s /kernel/firmware/iwx/iwx-so-a0-hr-b0-77 ] || {
    echo "ERROR: API-77 firmware is not installed"
    exit 1
}
if grep -Eq '^iwx[[:space:]]' /etc/name_to_major 2>/dev/null; then
    echo "ERROR: iwx is already registered; refusing to replace existing registration"
    exit 1
fi
if ! prtconf -pv 2>/dev/null | grep -qi 'pci8086,54f0'; then
    echo "ERROR: AX101 PCI compatible string pci8086,54f0 not found; registration refused"
    exit 1
fi

STATE="/var/adm/ax101-run128.state"
[ -f "$STATE" ] || {
    echo "ERROR: RUN128 install state is missing; run install-manual.sh first"
    exit 1
}
grep -q '^REGISTERED=NO$' "$STATE" || {
    echo "ERROR: RUN128 state is not in the expected pre-registration state"
    exit 1
}

# Prepare the state transition before touching the system registration.
sed 's/^REGISTERED=NO$/REGISTERED=YES/' "$STATE" > "$STATE.new"
grep -q '^REGISTERED=YES$' "$STATE.new"

if ! add_drv -v -i '"pci8086,54f0"' iwx; then
    if grep -Eq '^iwx[[:space:]]+[0-9]+' /etc/name_to_major; then
        rem_drv iwx || echo "ERROR: partial add_drv rollback failed; inspect /etc/name_to_major"
    fi
    rm -f "$STATE.new"
    exit 1
fi

if ! grep -Eq '^iwx[[:space:]]+[0-9]+' /etc/name_to_major; then
    rem_drv iwx || echo "ERROR: registration rollback failed; inspect /etc/name_to_major"
    rm -f "$STATE.new"
    exit 1
fi

if ! mv -f "$STATE.new" "$STATE"; then
    rem_drv iwx || echo "ERROR: registration rollback failed; inspect /etc/name_to_major"
    rm -f "$STATE.new"
    exit 1
fi

echo "DRIVER_REGISTRATION=PASS"
echo "MODULE_LOAD=NOT_PERFORMED"
echo "Next controlled step after reviewing dmesg: modload /kernel/drv/amd64/iwx"
