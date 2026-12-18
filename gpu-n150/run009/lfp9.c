/*
 * Compare two panel descriptions in memory. All offsets are integers until
 * bounded. No packed casts, allocations, register access or mode programming.
 */
#include "lfp9.h"

static unsigned
word(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static unsigned
pair12(const uint8_t *p, unsigned which)
{
    unsigned shift = which == 0 ? 4U : 0U;
    return (unsigned)p[which] | (((unsigned)p[2] >> shift) & 15U) << 8;
}

enum lfp9_status
oi_lfp9(const uint8_t *ptr, size_t np, const uint8_t *data, size_t nd,
    size_t offset, const uint8_t *gd, size_t ng, unsigned slot)
{
    const uint8_t *fp, *dt, *pnp, *g;
    unsigned len, stride, i, start, span, count, hs, vs, mode[10];

    if (!ptr || !data || !gd || slot >= 6U || offset < 25U || offset > 65535U)
        return LFP_ARGUMENT;
    if (np != 148U || ptr[0] != 3U || nd > 65535U - offset ||
        ng < 30U || ng > 674U || word(gd) != 28U || (ng - 2U) % 28U ||
        slot >= (ng - 2U) / 28U)
        return LFP_EXTENT;

    len = ptr[3];
    /* Six historical bytes can be outside the declared FP length.
     * Infer their presence solely from the measured, uniform row spacing. */
    if (len < 32U || word(ptr + 1) != offset || word(ptr + 10) < offset)
        return LFP_POINTER;
    stride = word(ptr + 10) - word(ptr + 1);
    if ((stride != len + 28U && stride != len + 34U) || 16U * stride > nd)
        return LFP_EXTENT;
    span = stride - 28U;
    for (i = 0; i < 16U; i++) {
        const uint8_t *q = ptr + 1U + 9U * i;
        size_t base = offset + stride * i;
        if (word(q) != base || q[2] != len ||
            word(q + 3) != base + span || q[5] != 18U ||
            word(q + 6) != base + span + 18U || q[8] != 10U)
            return LFP_POINTER;
        if (word(data + stride * i + span - 2U) != 65535U)
            return LFP_TERMINATOR;
    }
    start = word(ptr + 145);
    count = ptr[147];
    if (count == 0U ? start != 0U :
        (count != 13U || start < offset + 16U * stride ||
         start + count * 16U > offset + nd))
        return LFP_NAME;

    fp = data + stride * slot;
    dt = fp + span;
    pnp = dt + 18;
    g = gd + 2U + slot * 28U;
    if (word(pnp) == 0U || word(pnp) == 65535U ||
        word(pnp + 2) == 0U || word(pnp + 2) == 65535U)
        return LFP_ID;
    /* Deliberately admit only progressive digital separate sync, zero
     * borders and an exact kHz match. Even equal refresh rates can conceal
     * different porches. Serial and product name never leave the buffer. */
    if ((dt[17] & 0x9fU) != 0x98U || dt[15] || dt[16] ||
        g[24] != ((dt[17] & 0x60U) << 1) || g[25] || g[26] || g[27])
        return LFP_FLAGS;
    if (!word(dt) || word(dt) * 10U != word(g) + (word(g + 2) << 16))
        return LFP_TIMING;
    hs = dt[11] >> 4;
    vs = dt[11] & 15U;
    mode[0] = pair12(dt + 2, 0);
    mode[1] = pair12(dt + 2, 1);
    mode[2] = dt[8] | ((hs >> 2) << 8);
    mode[3] = dt[9] | ((hs & 3U) << 8);
    mode[4] = pair12(dt + 5, 0);
    mode[5] = pair12(dt + 5, 1);
    mode[6] = ((unsigned)dt[10] >> 4) | ((vs >> 2) << 4);
    mode[7] = (dt[10] & 15U) | ((vs & 3U) << 4);
    mode[8] = pair12(dt + 12, 0);
    mode[9] = pair12(dt + 12, 1);
    for (i = 0; i < 10U; ++i)
        if (word(g + 4U + 2U * i) != mode[i])
            return LFP_TIMING;
    if (word(fp) != mode[0] || word(fp + 2) != mode[4] ||
        !mode[0] || !mode[4] || !mode[3] || !mode[7] ||
        mode[2] + mode[3] >= mode[1] || mode[6] + mode[7] >= mode[5])
        return LFP_TIMING;
    return LFP_MATCH;
}
