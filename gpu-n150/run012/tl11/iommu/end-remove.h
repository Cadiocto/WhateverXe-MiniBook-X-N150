// SPDX-License-Identifier: MIT
enum { END_REMOVE = 81, END_STALE, END_GT_TIMEOUT, END_TLB_LOST, END_CASES };
struct drm_device;
struct pci_dev;
extern int joined_gt_timeout(void);
extern void start_end_case(struct drm_device *, struct pci_dev *, uint64_t, int);
extern int end_before_remove(struct drm_device *, uint64_t);
extern int retry_end_in_remove(struct drm_device *, struct pci_dev *, uint64_t);
extern void receive_after_remove(void *, const void *, int);
