#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Rebuild the Mesa CPU shim. No actual DRM device, client or submission.
set -euo pipefail
ulimit -c 0
[[ ! -e /dev/dri && ! -L /dev/dri ]] || exit 77
here=$(dirname "$(realpath "$0")")
src="$here/../../tl11/first/noop"
tree=$(realpath -e "${1:?Mesa output directory containing build/ and mesa/}")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$src"/{build.py,wait.c,snapshot.c} "$tmp"/
python3 -IB "$tmp/build.py" "$tree"
gcc -x c -std=gnu11 -Wall -Wextra -Werror -O2 -o "$tmp/open" - -ldl <<'C'
#define _GNU_SOURCE
#include <assert.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/resource.h>
#include <unistd.h>

int main(int argc, char **argv)
{
   assert(argc == 2);
   const char *mode = argv[1];
   const char *node = "/dev/dri/renderD128";
   int (*same)(int,int) = dlsym(RTLD_DEFAULT,"n150_shim_same_open");
   int (*finish)(void) = dlsym(RTLD_DEFAULT,"n150_shim_open_finish");
   int prior = !strcmp(mode,"prior");
   assert(same && (prior ? !finish : !!finish));
   int a = open(node,O_RDWR), b = open(node,O_RDWR);
   int begin = fcntl(a,F_DUPFD_CLOEXEC,3);
   assert(a >= 0 && b >= 0 && begin >= 0 && !same(a,0));
   int slot = dup(a);
   assert(slot >= 0 && !close(slot));
   if (!strcmp(mode,"no-dup")) {
      struct rlimit saved;
      assert(!getrlimit(RLIMIT_NOFILE,&saved));
      struct rlimit low = {0, saved.rlim_max};
      assert(!setrlimit(RLIMIT_NOFILE,&low));
      assert(!same(begin,1));
      assert(!setrlimit(RLIMIT_NOFILE,&saved));
      assert(!finish());
   } else {
      assert(same(begin,1) && !same(begin,1) && same(a,0) && !same(b,0));
      if (!prior)
         assert(fcntl(slot,F_GETFD) == FD_CLOEXEC);
      if (prior || !strcmp(mode,"reopen")) {
         assert(!close(begin) && !same(a,0));
         assert(open(node,O_RDWR) == begin);
         assert(!same(a,0) && same(begin,0) == prior);
      } else if (!strcmp(mode,"replace")) {
         /* The shim does not interpose dup2. Its descriptor map is stale. */
         assert(dup2(b,begin) == begin && !same(begin,0) && !same(a,0));
      } else {
         assert(!strcmp(mode,"end") && same(begin,0));
      }
      if (!prior)
         assert(finish() && !finish());
   }
   if (!prior)
      assert(!same(a,0) && !same(begin,1));
   assert(dup(a) == slot && !close(slot));
   assert(!close(a) && !close(begin) && !close(b));
   printf("CPU shim %s: %s\n",mode,prior ? "same-number reopen incorrectly accepted" :
          "checked identity, one attempt and released witness");
   return 0;
}
C
run() {
    timeout 15s env INTEL_STUB_GPU_DEVICE_ID=46d4 LD_PRELOAD="$1" "$tmp/open" "$2"
}
if [[ $# == 2 ]]; then
    run "$(realpath -e "$2")" prior
fi
for mode in end reopen replace no-dup; do
    run "$tmp/libn150_noop.so" "$mode"
done
