#!/bin/sh
set -eu
PKGDIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
[ "$#" -eq 1 ] || { echo "usage: uninstall.sh backup-directory" >&2; exit 2; }
"$PKGDIR/rollback.sh" "$1"
echo "Uninstall rollback complete. No module unload or hardware operation was attempted."
