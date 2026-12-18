"""Private iHD build only: route both DRM entry paths to one external definition."""
import hashlib
from pathlib import Path
KEY='6ddd3b476fc3220dfb4e5b3fbb495e9991666e6459106da0aae43d6f479b4b07'
REL=Path('media_softlet/linux/common/os/i915/xf86drm.c')


def adapt(source,edit,log):
    p=source/REL
    if hashlib.sha256(p.read_bytes()).hexdigest()!=KEY:
        raise ValueError('i915 ioctl source')
    text=p.read_text()
    start=text.index('drm_export int\nmosdrmIoctl(')
    stop=text.index('#if defined(__cplusplus)',start)
    block=text[start:stop]
    if block.count('drm_export int')!=2 or 'ret = ioctl(fd, request, arg);' not in block:
        raise ValueError('i915 ioctl wrapper')
    edit(p,[(block,'''#if defined(__sun)
drm_export int
mosdrmIoctl(int fd, unsigned long request, void *arg)
{
    return drmIoctl(fd, request, arg);
}
#else
'''+block+'#endif\n')],log)
