#ifndef OI_N150_LFP9_H
#define OI_N150_LFP9_H
#include <stddef.h>
#include <stdint.h>

/* Parse-only. Callers must supply one already bounded BDB, one panel index
 * and the BDB-relative payload offset of section 42 (after the TLV header). */
enum lfp9_status {
    LFP_MATCH, LFP_ARGUMENT, LFP_EXTENT, LFP_POINTER, LFP_TERMINATOR,
    LFP_NAME, LFP_TIMING, LFP_FLAGS, LFP_ID
};

enum lfp9_status oi_lfp9(const uint8_t *, size_t, const uint8_t *, size_t,
    size_t, const uint8_t *, size_t, unsigned);
#endif
