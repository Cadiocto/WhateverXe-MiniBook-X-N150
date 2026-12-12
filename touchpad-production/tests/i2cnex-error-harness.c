#include <stdio.h>
#include <stdlib.h>
#include <limits.h>
#include "i2cnex_error.h"

#define CORE_OK 0
#define CTRL_OK 0
#define CORE_FAIL 1
#define CTRL_FAIL 2
#define CORE_SENTINEL INT_MAX
#define CTRL_SENTINEL INT_MAX
#define CORE_FALLBACK 10
#define CTRL_FALLBACK 20

#define CHECK(cond, label) do { \
	if (!(cond)) { \
		(void)fprintf(stderr, "FAIL %s at %s:%d\n", label, __FILE__, __LINE__); \
		return (1); \
	} \
	(void)printf("PASS %s\n", label); \
} while (0)

static int
complete(int core, int ctrl, int *out_core, int *out_ctrl)
{
	*out_core = i2cnex_error_complete_field(core, CORE_SENTINEL,
	    CORE_FALLBACK);
	*out_ctrl = i2cnex_error_complete_field(ctrl, CTRL_SENTINEL,
	    CTRL_FALLBACK);
	return (i2cnex_error_is_success(*out_core, *out_ctrl, CORE_OK, CTRL_OK));
}

int
main(void)
{
	int core, ctrl, ok;
	int original_core, original_ctrl;
	int recovery_core, recovery_ctrl;

	ok = complete(CORE_OK, CTRL_OK, &core, &ctrl);
	CHECK(ok && core == CORE_OK && ctrl == CTRL_OK, "core-ok-controller-ok");

	ok = complete(CORE_FAIL, CTRL_OK, &core, &ctrl);
	CHECK(!ok && core == CORE_FAIL && ctrl == CTRL_OK, "core-fail-controller-ok");

	ok = complete(CORE_OK, CTRL_FAIL, &core, &ctrl);
	CHECK(!ok && core == CORE_OK && ctrl == CTRL_FAIL, "core-ok-controller-fail");

	ok = complete(CORE_FAIL, CTRL_FAIL, &core, &ctrl);
	CHECK(!ok && core == CORE_FAIL && ctrl == CTRL_FAIL, "both-channels-fail");

	ok = complete(CORE_SENTINEL, CTRL_FAIL, &core, &ctrl);
	CHECK(!ok && core == CORE_FALLBACK && ctrl == CTRL_FAIL,
	    "partial-structure-preserves-concrete-controller-error");

	ok = complete(CORE_SENTINEL, CTRL_SENTINEL, &core, &ctrl);
	CHECK(!ok && core == CORE_FALLBACK && ctrl == CTRL_FALLBACK,
	    "empty-structure-gets-fallback-in-both-domains");

	ok = complete(CORE_SENTINEL, CTRL_SENTINEL, &core, &ctrl);
	CHECK(!ok && core == CORE_FALLBACK && ctrl == CTRL_FALLBACK,
	    "provider-failure-without-error-result-is-not-success");

	ok = complete(CORE_OK, CTRL_SENTINEL, &core, &ctrl);
	CHECK(!ok && core == CORE_OK && ctrl == CTRL_FALLBACK,
	    "sentinel-does-not-overwrite-primary-core-state");

	original_core = CORE_FAIL;
	original_ctrl = CTRL_FAIL;
	recovery_core = CORE_SENTINEL;
	recovery_ctrl = CTRL_SENTINEL;
	(void)complete(recovery_core, recovery_ctrl, &core, &ctrl);
	CHECK(original_core == CORE_FAIL && original_ctrl == CTRL_FAIL,
	    "recovery-result-kept-separate-from-original-transfer-error");

	return (0);
}
