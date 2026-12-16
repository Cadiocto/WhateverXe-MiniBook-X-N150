#!/bin/sh
set -eu
PATH=/usr/bin:/usr/sbin
export PATH
cd "$(dirname "$0")"
exec /usr/bin/python3 -I -B transaction.py uninstall "$@"
