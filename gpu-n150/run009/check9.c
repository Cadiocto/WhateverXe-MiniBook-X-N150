/* A strict shared link, never called. */
#include <GL/gl.h>
#include <GL/glx.h>
#include <EGL/egl.h>
#include <gbm.h>
#include <xf86drm.h>
#include <va/va.h>
#include <va/va_drm.h>
#include <va/va_x11.h>
#include <va/va_glx.h>
#define REF(n) __typeof__(&n) const oi_ref_ ## n = &n
REF(drmIoctl);
REF(drmGetDevice2);
REF(glGetString);
REF(glXQueryVersion);
REF(eglQueryString);
REF(gbm_create_device);
REF(vaInitialize);
REF(vaGetDisplayDRM);
REF(vaGetDisplay);
REF(vaGetDisplayGLX);
