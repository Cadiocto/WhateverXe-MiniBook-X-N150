/* SPDX-License-Identifier: MIT
 * Additional cases for tl11/kernel/halt.c. Keep the same device, IRQ,
 * register and PM stubs while changing exactly one observation. */
static unsigned point, change, hits;
static struct guc_ct_buffer_desc replacement;
static void late(unsigned at)
{
	struct intel_guc_ct *ct = &gt.uc.guc.ct;
	struct intel_guc_ct_buffer *tx = &ct->ctbs.send;
	struct intel_guc_ct_buffer *rx = &ct->ctbs.recv;

	if (point != at)
		return;
	assert(!hits++ && !lock_depth);
	switch (change) {
	case 0: ct->rpm_epoch += 2; break; /* a different closed channel */
	case 1: replacement = tx_desc; tx->desc = &replacement; break;
	case 2: replacement = rx_desc; rx->desc = &replacement; break;
	case 3: ++tx->tail; ++tx_desc.head; ++tx_desc.tail; break;
	case 4: ++rx->head; ++rx_desc.head; ++rx_desc.tail; break;
	case 5: tx->size += 4; break;
	case 6: ++rx->size; ++rx->space; break;
	case 7: ++rx->resv_space; --rx->space; break;
	case 8: gt.uc.active = false; break;
	case 9: gt.uc.huc = true; break;
	case 10: gt.uc.submission = true; break;
	case 11: gt.uc.rc = true; break;
	case 12: ++rx_desc.tail; break;
	case 13: ++tx_desc.head; break;
	case 14: ct->enabled = true; break;
	case 15: gt.uc.guc.interrupts.enabled = true; break;
	case 16: gt.uc.guc.fw.running = true; break;
	case 17: rx->broken = true; break;
	case 18: tx->broken = true; break;
	case 19: ++rx_desc.status; break;
	case 20: ++tx_desc.status; break;
	case 21: --rx->space; break;
	case 22: ++ct->rpm_epoch; break;
	default: assert(0);
	}
}
int main(void)
{
	const unsigned counts[] = {0, 23, 12, 9, 8};
	unsigned total = 0;

	for (point = 1; point < 5; ++point) {
		for (change = 0; change < counts[point]; ++change) {
			setup(51);
			hits = 0;
			if (point == 3) {
				assert(!check3_halt(&trial) && writes == 3 && trial.halted);
				late(3);
			}
			int err = check3_halt(&trial);
			assert(hits == 1 && !rpm && !forced && !lock_depth);
			assert(commits == 1 && resets <= 1 && writes <= 3);
#ifdef BEFORE
			assert(!err && !fault && trial.halted && writes == 3);
#else
			assert(err == -EIO && fault);
			/* A failed retry cannot repeat a STOP or replace its baseline. */
			assert(trial.halted == (point == 3));
			if (point == 4)
				assert(!resets && !writes);
			else
				assert(resets == 1 && writes == 3);
#endif
			++total;
		}
	}
	point = 0;
	setup(51);
	gt.uc.guc.ct.rpm_epoch = 0xfffffffcU;
	assert(!check3_halt(&trial) && !fault && trial.halted);
	assert(!check3_halt(&trial) && !fault && trial.halted);
	assert(writes == 3 && resets == 1 && gt.uc.guc.ct.rpm_epoch == 0xfffffffdU);
	setup(51);
	gt.uc.guc.ct.rpm_epoch = 0xfffffffeU;
	assert(check3_halt(&trial) == -EIO && fault && !writes && !resets);
	setup(20);
	assert(check3_halt(&trial) == -ETIMEDOUT && fault && writes == 2);
	assert(check3_halt(&trial) == -EIO && fault && writes == 2 && !trial.halted);
	assert(!rpm && !forced && !lock_depth);
#ifdef BEFORE
	printf("%u stale GuC states accepted by local halt. ", total);
#else
	printf("%u stale GuC states rejected by local halt. ", total);
#endif
	puts("PM 23, restore 12, retry 9, CT close 8. Epoch boundaries and STOP timeout retry checked. CPU only.");
	return 0;
}
