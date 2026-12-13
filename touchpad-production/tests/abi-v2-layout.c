#include <stddef.h>
#include <sys/i2c/i2c.h>

#define STATIC_ASSERT(expr, name) typedef char static_assert_##name[(expr) ? 1 : -1]

STATIC_ASSERT(sizeof (i2c_raw_req_t) == 40, raw_req_size_40);
STATIC_ASSERT(__alignof__ (i2c_raw_req_t) == 8, raw_req_align_8);
STATIC_ASSERT(offsetof(i2c_raw_req_t, irr_error) == 0, irr_error_offset_0);
STATIC_ASSERT(offsetof(i2c_raw_req_t, irr_flags) == 8, irr_flags_offset_8);
STATIC_ASSERT(offsetof(i2c_raw_req_t, irr_addr) == 12, irr_addr_offset_12);
STATIC_ASSERT(offsetof(i2c_raw_req_t, irr_wdata) == 16, irr_wdata_offset_16);
STATIC_ASSERT(offsetof(i2c_raw_req_t, irr_rdata) == 24, irr_rdata_offset_24);
STATIC_ASSERT(offsetof(i2c_raw_req_t, irr_wlen) == 32, irr_wlen_offset_32);
STATIC_ASSERT(offsetof(i2c_raw_req_t, irr_rlen) == 36, irr_rlen_offset_36);

int
main(void)
{
	return (0);
}
