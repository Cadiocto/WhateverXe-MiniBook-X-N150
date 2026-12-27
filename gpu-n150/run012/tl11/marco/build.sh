#!/bin/bash
# Compile the actual Marco XRender TU with and without Present. No installation.
set -euo pipefail
v=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
out=$(realpath -m "$2")
pin=59275bd6d149c0c186346fea7ef83d6de61281c4
mkdir "$out"
git -C "$src" archive "$pin" | tar -xf - -C "$out"
cd "$out"
git init -q
git add -f src/compositor/compositor-xrender.c
git apply --index --check --whitespace=error-all "$v/idle.diff"
git apply --index --whitespace=error-all "$v/idle.diff"
git apply --index -R --check "$v/idle.diff"
test "$(git diff --name-only)" = ""
grep -Fq '#include "n150-present.h"' src/compositor/compositor-xrender.c
grep -Fq 'XPresentFreeInput (' src/compositor/compositor-xrender.c
cp "$v/n150-present.h" src/compositor/
cat > config.h <<'EOF'
#define HAVE_COMPOSITE_EXTENSIONS 1
#define HAVE_SHAPE 1
#define HAVE_XSYNC 1
#define GETTEXT_PACKAGE "marco"
#define PACKAGE "marco"
#define VERSION "1.28.1"
EOF
deps=$(pkg-config --cflags gtk+-3.0 cairo-xlib xpresent xdamage xfixes xcomposite xrender)
read -r -a flags <<< "$deps"
for kind in HAVE_PRESENT WITHOUT_PRESENT; do
    gcc -O2 -std=gnu11 -Werror=implicit-function-declaration -Werror=incompatible-pointer-types \
        -D"$kind" -I. -Isrc/include -Isrc/core -Isrc/ui -Isrc "${flags[@]}" \
        -c src/compositor/compositor-xrender.c -o "$kind.o"
    nm -u "$kind.o" > "$kind.imports"
    sha256sum "$kind.o"
done
for name in XPresentPixmap XPresentSelectInput XPresentFreeInput; do
    grep " U $name$" HAVE_PRESENT.imports
    if grep " U $name$" WITHOUT_PRESENT.imports; then exit 1; fi
done
