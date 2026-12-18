/* Compile and link only. Keep the private OpenIndiana libdrm types separate
 * from the older xf86drm.h embedded in Intel's i915 implementation. */
#if !defined(__sun) || defined(__linux__)
#error OpenIndiana ABI required
#endif
#include <stddef.h>
#include <xf86drm.h>

int oi_media_pci_bdf(int fd, unsigned int out[3])
{
    drmDevicePtr device = NULL;
    int result = -1;
    if (fd < 0 || !out)
        return -1;
    if (drmGetDevice2(fd, 0, &device) != 0 || !device)
        return -1;
    if (device->bustype == DRM_BUS_PCI && device->businfo.pci) {
        const drmPciBusInfo *pci = device->businfo.pci;
        if (!pci->domain && pci->dev < 32 && pci->func < 8) {
            out[0] = pci->bus;
            out[1] = pci->dev;
            out[2] = pci->func;
            result = 0;
        }
    }
    drmFreeDevice(&device);
    return result;
}
