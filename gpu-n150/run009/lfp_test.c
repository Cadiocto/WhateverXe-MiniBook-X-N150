/* Exercise the parser with exact-size allocations, independent of ctypes. */
#include "lfp9.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int
probe(unsigned char *bytes[], const size_t n[], unsigned pos)
{
    size_t i, cut[3] = { n[0], n[1], n[2] };
    unsigned char *p[3] = { bytes[0], bytes[1], bytes[2] };
    for (i = 0; i < n[pos]; ++i) {
        cut[pos] = i;
        p[pos] = malloc(i ? i : 1U);
        if (!p[pos])
            return 1;
        memcpy(p[pos], bytes[pos], i);
        int rc = oi_lfp9(p[0], cut[0], p[1], cut[1], 500, p[2], cut[2], 5);
        free(p[pos]);
        if (rc == LFP_MATCH)
            return 1;
    }
    return 0;
}

int
main(void)
{
    unsigned char a[148], b[1264], g[170];
    unsigned char *p[] = { a, b, g };
    const size_t n[] = { sizeof a, sizeof b, sizeof g };
    unsigned i, mask, cuts = 0, flips = 0, rejects = 0;
    for (i = 0; i < 3; ++i)
        if (fread(p[i], 1, n[i], stdin) != n[i])
            return 1;
    if (getchar() != EOF || oi_lfp9(a, sizeof a, b, sizeof b, 500, g, sizeof g, 5))
        return 2;
    for (i = 0; i < 3; ++i) {
        if (probe(p, n, i))
            return 3;
        cuts += (unsigned)n[i];
        for (size_t j = 0; j < n[i]; ++j) {
            for (mask = 1; mask < 256; mask *= 2) {
                unsigned char v = p[i][j];
                p[i][j] = (unsigned char)(v ^ mask);
                int rc = oi_lfp9(a, sizeof a, b, sizeof b, 500, g, sizeof g, 5);
                p[i][j] = v;
                if (rc < 0 || rc > LFP_ID || (i == 0 && rc == LFP_MATCH))
                    return 4;
                ++flips;
                if (rc)
                    ++rejects;
            }
        }
    }
    printf("bounded C parser, truncations rejected %u, individual bit flips %u, refusals %u\n",
        cuts, flips, rejects);
    return 0;
}
