/* Compile and link only. No entry point, device or display access. */
#include <GL/gl.h>
#include <GL/glx.h>
#include <EGL/egl.h>
#include <gbm.h>
#include <xf86drm.h>
#include <xf86drmMode.h>

/* Retain native prototypes and relocations without calling the functions. */
#define BIND(symbol) __typeof__(&symbol) const oi_ref_ ## symbol = &symbol
BIND(glGetString);
BIND(glXQueryVersion);
BIND(eglQueryString);
BIND(eglGetDisplay);
BIND(gbm_create_device);
BIND(gbm_bo_get_width);
BIND(drmModeGetResources);
