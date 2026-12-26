#!/bin/bash
# Host-only inspection of the pinned TL05 refusal path. No modules are loaded.
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
root=$(realpath "$here/../..")
pair=$(realpath "$1")
headers=$(realpath "$2")
outputs=$(realpath "$3")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for a in A0 A1; do
    (
        set -- "$pair/$a" "$headers" linuxkpi
        source <(sed '/^res=0/,$d' "$headers/../syntax.sh")
        file="$l/src/lkpi_pci.c"
        test "$(sha256sum "$file" | cut -f1 -d' ')" = 5d196d7cfc6c2aa4630ade12db3965e11c2400f2c87b3a360cbf10ab2f449fbc
        for opt in 0 2; do
            dst="$work/$a-$opt.o"
            gcc "${base[@]:1}" -O"$opt" -Wno-format -DKBUILD_MODNAME='"linuxkpi"' -DKBUILD_BASENAME='"lkpi_pci"' \
                -I"$l/src" "${end[@]}" -c "$file" -o "$dst"
            nm -u "$dst" >"$dst.nm"
            grep -q ' U mod_rele_dev_by_devi$' "$dst.nm"
            if grep -q ' U mod_hold_dev_by_devi$' "$dst.nm"; then
                test "$opt" = 0
                echo "$a -O$opt keeps hold and release"
            else
                test "$opt" = 2
                echo "$a -O$opt omits unreachable hold, keeps release"
            fi
        done
    )
    python3 -IB "$root/tests/test_lkpi_busmaster_integration_patch.py" "$pair/$a"
done
python3 -IB - "$root/ci" "$outputs" "$work" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,sys.argv[1])
import tl01_linkage as link
out, tmp = map(Path, sys.argv[2:])
p = out/'A0'
sdk = {name: out/'shared/sdk/providers'/name for name in ('unix','genunix')}
module = p/'modules/linuxkpi'
obj = p/'objects/linuxkpi/obj64/obj/lkpi_pci.o'
for f in [module, obj]:
    try:
        link.check(f, sdk, tmp/'legacy.tsv')
    except ValueError as e:
        if str(e) != 'linuxkpi: missing or non-strong import mod_hold_dev_by_devi':
            raise
        print('RETRY-20 reproduced on', f.name, str(e))
    else:
        raise RuntimeError('unexpected legacy success')
print(link.check_tl05(module, obj, sdk, tmp/'a0.tsv', 'A0', p/'A0.sha256'))
PY
