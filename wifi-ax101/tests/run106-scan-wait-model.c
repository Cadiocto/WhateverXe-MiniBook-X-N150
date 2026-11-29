#include <stdio.h>
#include "iwx_scan_wait.h"

#define CHECK(expr, name) do { \
    if (!(expr)) { \
        fprintf(stderr, "FAIL: %s\n", name); \
        return 1; \
    } \
    printf("PASS: %s\n", name); \
} while (0)

int
main(void)
{
    CHECK(iwx_scan_wait_classify(7, 7, 1, 0, 1, 1) ==
        IWX_SCAN_WAIT_PENDING, "ACK-only/pending state is not completion");
    CHECK(iwx_scan_wait_classify(7, 8, 1, 0, 1, 1) ==
        IWX_SCAN_WAIT_COMPLETED, "empty all-band scan completes on counter advance");
    CHECK(iwx_scan_wait_classify(255, 0, 1, 0, 1, 1) ==
        IWX_SCAN_WAIT_COMPLETED, "scan counter wrap is completion");
    CHECK(iwx_scan_wait_classify(7, 7, 1, 0, 1, 1) ==
        IWX_SCAN_WAIT_PENDING, "unchanged count in SCAN remains pending");
    CHECK(iwx_scan_wait_classify(7, 7, 3, 0, 1, 1) ==
        IWX_SCAN_WAIT_STATE_ADVANCED, "AUTH/ASSOC/RUN transition completes selection");
    CHECK(iwx_scan_wait_classify(7, 7, 1, 0, 1, 0) ==
        IWX_SCAN_WAIT_ABORTED, "interface stop aborts scan");
    CHECK(iwx_scan_wait_classify(7, 7, 0, 0, 1, 1) ==
        IWX_SCAN_WAIT_ABORTED, "INIT transition aborts scan");
    CHECK(iwx_scan_wait_classify(7, 8, 0, 0, 1, 0) ==
        IWX_SCAN_WAIT_COMPLETED, "already completed scan survives later stop observation");
    puts("RUN106_SCAN_WAIT_MODEL=PASS 8/8");
    return 0;
}
