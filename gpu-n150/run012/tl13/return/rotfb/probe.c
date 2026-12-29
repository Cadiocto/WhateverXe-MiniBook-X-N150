#include "xorg-server.h"
#include "xorgVersion.h"
#include "xf86.h"
#include "xf86Module.h"
#include "shadow.h"
#include <stdio.h>
#include <stddef.h>
#include <string.h>
_Static_assert(XORG_VERSION_CURRENT==XORG_VERSION_NUMERIC(1,19,7,0,0), "Xorg 1.19.7 required");
_Static_assert(ABI_VIDEODRV_VERSION==SET_ABI_VERSION(23,0), "Xorg video ABI 23.0 required");
_Static_assert(sizeof(void *)==8, "amd64 pointer required");
_Static_assert(_Generic(&shadowUpdateRotate32_270, shadowUpdateProc:1, default:0), "shadow helper signature");
/* Linux and OI must both confirm the offsets used by the static reader. */
_Static_assert(sizeof(XF86ModuleData)==24 && offsetof(XF86ModuleData, vers)==0 &&
    offsetof(XF86ModuleData, setup)==8 && offsetof(XF86ModuleData, teardown)==16,
    "XF86ModuleData layout");
_Static_assert(sizeof(XF86ModuleVersionInfo)==72, "XF86ModuleVersionInfo size");
#define FIELD(member,off) _Static_assert(offsetof(XF86ModuleVersionInfo,member)==off, #member)
FIELD(modname,0); FIELD(vendor,8); FIELD(_modinfo1_,16); FIELD(_modinfo2_,20);
FIELD(xf86version,24); FIELD(majorversion,28); FIELD(minorversion,29); FIELD(patchlevel,30);
FIELD(abiclass,32); FIELD(abiversion,40); FIELD(moduleclass,48); FIELD(checksum,56);
_Static_assert(MODINFOSTRING1==0xef23fdc5 && MODINFOSTRING2==0x10dc023a, "module markers");
int main(void) {
    printf("Xorg %d.%d.%d, %s ABI %u.%u\n", XORG_VERSION_MAJOR,
        XORG_VERSION_MINOR, XORG_VERSION_PATCH, ABI_CLASS_VIDEODRV,
        (unsigned)GET_ABI_MAJOR(ABI_VIDEODRV_VERSION),
        (unsigned)GET_ABI_MINOR(ABI_VIDEODRV_VERSION));
    printf("[%u,%u,\"%s\"]\n", (unsigned)XORG_VERSION_CURRENT,
        (unsigned)ABI_VIDEODRV_VERSION, ABI_CLASS_VIDEODRV);
    return strcmp(ABI_CLASS_VIDEODRV, "X.Org Video Driver") != 0;
}
