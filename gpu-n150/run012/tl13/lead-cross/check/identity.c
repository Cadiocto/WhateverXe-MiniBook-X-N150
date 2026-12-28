/* SPDX-License-Identifier: MIT
 * Standalone Linux CPU fixture for the CHECK-3 client's identity predicate.
 * Build exclusively from identity.py. No driver, no EGL, no actual file.
 */
#include <assert.h>
#include <stdbool.h>
#include <string.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/stat.h>
static int display, device;
static const char *path, *driver;
static unsigned rdev, mode, calls;
typedef void (*extension)(void);
static const char *name(void *d) { assert(d==&display); return driver; }
static unsigned dev(void *d,int attr,intptr_t *v) {
    assert(d==&display && attr==0x322c); *v=(intptr_t)&device; return 1;
}
static const char *node(void *d,int attr) {
    assert(d==&device && attr==0x3377); return path;
}
static extension eglGetProcAddress(const char *n) {
    if (!strcmp(n,"eglGetDisplayDriverName")) return (extension)name;
    if (!strcmp(n,"eglQueryDisplayAttribEXT")) return (extension)dev;
    if (!strcmp(n,"eglQueryDeviceStringEXT")) return (extension)node;
    return NULL;
}
static int fake_stat(const char *p, struct stat *s) {
    assert(p==path); ++calls; s->st_mode=mode; s->st_rdev=rdev; return 0;
}
#define stat(p,s) fake_stat(p,s)
#include "real.inc"
#undef stat
int main(void) {
    driver="iris"; rdev=43; mode=S_IFCHR;
    path=NULL;
    assert(!iris_node(&display,43) && calls==0);
    path="relative";
    assert(!iris_node(&display,43) && calls==0);
    path="/fixture-only";
    assert(iris_node(&display,43) && calls==1);
    assert(!iris_node(&display,42) && calls==2);
    mode=S_IFREG;
    assert(!iris_node(&display,43) && calls==3);
    driver="llvmpipe"; mode=S_IFCHR;
    assert(!iris_node(&display,43) && calls==3);
    puts("Client iris_node RAM fixture: no path=refused, relative=refused, matching chr=accepted, wrong dev=refused, regular=refused, software=refused.");
}
