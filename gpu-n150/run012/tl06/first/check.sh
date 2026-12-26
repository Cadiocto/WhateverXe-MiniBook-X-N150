#!/bin/bash
set -euo pipefail
out=$(realpath -m "$1")
mkdir -p "$out"
cd "$(dirname "$0")"
base=../display/rotate
{
 cat guarded.c
 sed -n '/extern void \*eglGetPlatformDisplay/,/^enum /{ /^enum /!p; }' "$base/cpu.c"
 echo '#include <assert.h>'
 echo '#include <stdlib.h>'
 sed -n '/^int main(void)/,/printf("CPU-only EGL/p' "$base/cpu.c"
 cat <<'END'
 int rc=guarded_compute();
 if (rc) {fprintf(stderr,"host compute rc=%d\n",rc);return 1;}
 assert(eglMakeCurrent(d,NULL,NULL,NULL));
 assert(eglDestroyContext(d,ctx) && eglTerminate(d));
 return 0;
}
END
} >"$out/host.c"
gcc -DN150_HOST_ADAPTER -std=gnu11 -Wall -Wextra -Werror -O2 -I"$base" "$out/host.c" -l:libEGL.so.1 -l:libGLESv2.so.2 -o "$out/check"
env EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe MESA_SHADER_CACHE_DISABLE=true LP_NUM_THREADS=2 timeout 10s "$out/check"
