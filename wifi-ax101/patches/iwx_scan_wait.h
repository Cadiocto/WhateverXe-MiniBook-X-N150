/*
 * Scan wait state classification shared by the driver glue and host tests.
 * Firmware command ACK is not part of this state: only net80211 completion
 * or a successful transition beyond SCAN can complete the user scan.
 */
#ifndef _IWX_SCAN_WAIT_H
#define _IWX_SCAN_WAIT_H

enum iwx_scan_wait_decision {
	IWX_SCAN_WAIT_PENDING = 0,
	IWX_SCAN_WAIT_COMPLETED,
	IWX_SCAN_WAIT_STATE_ADVANCED,
	IWX_SCAN_WAIT_ABORTED
};

static inline enum iwx_scan_wait_decision
iwx_scan_wait_classify(unsigned char start_count,
    unsigned char current_count, int state, int init_state, int scan_state,
    int running)
{
	/* An empty all-band scan is still complete when its count advances. */
	if (current_count != start_count)
		return (IWX_SCAN_WAIT_COMPLETED);

	/* Stop/recovery or an explicit return to INIT interrupted the scan. */
	if (!running || state == init_state)
		return (IWX_SCAN_WAIT_ABORTED);

	/* AUTH/ASSOC/RUN means net80211 selected a candidate from this scan. */
	if (state > scan_state)
		return (IWX_SCAN_WAIT_STATE_ADVANCED);

	return (IWX_SCAN_WAIT_PENDING);
}

#endif /* _IWX_SCAN_WAIT_H */
