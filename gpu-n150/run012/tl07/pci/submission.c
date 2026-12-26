/* Host-only fixture. Keep actual driver checks and the port's struct layout. */
#include "i915_driver.c"
static struct drm_i915_private mock;
bool check_submission(struct pci_dev *dev)
{
	mock.drm.dev = &dev->dev;
	if (!i915n_submission_enter(&mock))
		return false;
	i915n_submission_exit(&mock);
	return true;
}
