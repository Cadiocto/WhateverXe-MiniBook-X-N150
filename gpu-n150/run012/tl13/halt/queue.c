/* SPDX-License-Identifier: MIT
 * Supplement halt.c. Mutate only in-memory observations after PM put. */
static int injection, replacement;
static void change_queue(int n)
{
	switch (n) {
	case 0: break;
	case 1: ++pending; break;
	case 2: rings[2].sched_engine = NULL; break;
	case 3: rings[1].sched_engine = &replacement; break;
	case 4: gpu.irqs_enabled = true; break;
	case 5: ++gpu.i915n.requests[0][3]; break;
	case 6: ++rings[1].retire; break;
	default: assert(0);
	}
}
static void after_pm(void)
{
	assert(!rpm && !forced && !lock_depth);
	change_queue(injection);
}
int main(void)
{
	for (int n = 0; n <= 6; n++) {
		injection = n;
		setup(51);
		int rc = check3_halt(&trial);
		assert(!rpm && !forced && !lock_depth && writes == 3 && resets == 1);
#ifdef QUEUE_BEFORE
		assert(!rc && trial.halted && !fault);
#else
		assert(n ? rc == -EIO && !trial.halted && fault :
		    !rc && trial.halted && !fault);
		injection = 0;
		setup(51);
		assert(!check3_halt(&trial));
		change_queue(n);
		assert(check3_quiet(&trial) == !n);
		assert(!rpm && !forced && !lock_depth && writes == 3 && resets == 1);
#endif
	}
#ifdef QUEUE_BEFORE
	puts("CPU prior: accepted 6/6 changes after PM put");
#else
	puts("CPU fixed: rejected 6/6 changes after PM put and 6/6 at receipt, clean control passed");
#endif
	return 0;
}
