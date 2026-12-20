#!/bin/bash
set -euo pipefail
test "$(id -u)" != 0
bwrap --unshare-user --uid 0 --gid 0 --unshare-pid --die-with-parent \
    --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --ro-bind "$(realpath "$1")" /app --ro-bind "$(realpath "$2")" /lab \
    --tmpfs /tmp --dev /dev --proc /proc --chdir /tmp -- /usr/bin/python3 -IB /lab/lock74.py
