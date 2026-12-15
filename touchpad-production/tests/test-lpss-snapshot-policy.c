#include <stdio.h>
#include <string.h>
#include "dw_i2c_snapshot_policy.h"

static unsigned int passed;
#define CHECK(label, expr) do { \
    if (!(expr)) { (void)fprintf(stderr, "FAIL %s\n", label); return (1); } \
    (void)printf("PASS %s\n", label); passed++; \
} while (0)

static dw_i2c_exec_snapshot_t exec_normal(void)
{
    dw_i2c_exec_snapshot_t s;
    (void)memset(&s, 0, sizeof (s));
    s.raw_intr_valid = s.intr_stat_valid = s.intr_mask_valid = true;
    s.enable_valid = s.status_valid = s.txflr_valid = true;
    s.rxflr_valid = s.tx_abort_source_valid = true;
    s.raw_intr_stat = 0x510; s.intr_mask = 0; s.intr_stat = 0;
    s.enable = 1; s.status = 0x6; s.txflr = 0; s.rxflr = 0;
    s.tx_abort_source = 0;
    return (s);
}

static dw_i2c_retarget_diag_t retarget_normal(void)
{
    dw_i2c_retarget_diag_t d;
    (void)memset(&d, 0, sizeof (d));
    d.s2_sampled = true;
    d.s2_raw_intr_valid = d.s2_intr_stat_valid = true;
    d.s2_intr_mask_valid = d.s2_enable_valid = true;
    d.s2_status_valid = d.s2_txflr_valid = true;
    d.s2_rxflr_valid = d.s2_tx_abort_source_valid = true;
    d.s2_raw_intr_stat = 0x710; d.s2_intr_mask = 0; d.s2_intr_stat = 0;
    d.s2_enable = 1; d.s2_status = 0x6; d.s2_txflr = 0;
    d.s2_rxflr = 0; d.s2_tx_abort_source = 0;
    return (d);
}

int main(void)
{
    dw_i2c_exec_snapshot_t s;
    dw_i2c_retarget_diag_t d;
    bool *v[8], *sv[8];
    size_t i;
    s = exec_normal();
    CHECK("success RAW 0x510 MASK 0 is quiet",
        !dw_i2c_exec_snapshot_should_publish(&s, true, false));
    s.raw_intr_stat = 0x710;
    CHECK("success RAW 0x710 MASK 0 is quiet",
        !dw_i2c_exec_snapshot_should_publish(&s, true, false));
    s = exec_normal(); s.raw_intr_stat = 0x10;
    s.intr_mask = 0x10;
    CHECK("active masked RAW interrupt publishes",
        dw_i2c_exec_snapshot_should_publish(&s, true, false));
    s = exec_normal(); s.intr_stat = 1;
    CHECK("nonzero INTR_STAT publishes",
        dw_i2c_exec_snapshot_should_publish(&s, true, false));
    s = exec_normal(); s.enable = 0;
    CHECK("unexpected IC_ENABLE publishes",
        dw_i2c_exec_snapshot_should_publish(&s, true, false));
    s = exec_normal(); s.status = 0x7;
    CHECK("unexpected IC_STATUS publishes",
        dw_i2c_exec_snapshot_should_publish(&s, true, false));
    s = exec_normal(); s.txflr = 1;
    CHECK("nonzero TXFLR publishes",
        dw_i2c_exec_snapshot_should_publish(&s, true, false));
    s = exec_normal(); s.rxflr = 1;
    CHECK("nonzero RXFLR publishes",
        dw_i2c_exec_snapshot_should_publish(&s, true, false));
    s = exec_normal(); s.tx_abort_source = 1;
    CHECK("nonzero TX_ABRT_SOURCE publishes",
        dw_i2c_exec_snapshot_should_publish(&s, true, false));
    s = exec_normal();
    v[0]=&s.raw_intr_valid; v[1]=&s.intr_stat_valid;
    v[2]=&s.intr_mask_valid; v[3]=&s.enable_valid;
    v[4]=&s.status_valid; v[5]=&s.txflr_valid;
    v[6]=&s.rxflr_valid; v[7]=&s.tx_abort_source_valid;
    for (i=0;i<8;i++) {
        *v[i]=false;
        CHECK("invalid S0 register sample publishes",
            dw_i2c_exec_snapshot_should_publish(&s, true, false));
        s=exec_normal();
        v[0]=&s.raw_intr_valid; v[1]=&s.intr_stat_valid;
        v[2]=&s.intr_mask_valid; v[3]=&s.enable_valid;
        v[4]=&s.status_valid; v[5]=&s.txflr_valid;
        v[6]=&s.rxflr_valid; v[7]=&s.tx_abort_source_valid;
    }
    s=exec_normal();
    CHECK("failed request forces normal S0 publication",
        dw_i2c_exec_snapshot_should_publish(&s, true, true));
    CHECK("unsampled S0 is not fabricated",
        !dw_i2c_exec_snapshot_should_publish(&s, false, true));

    d=retarget_normal();
    CHECK("S2 RAW 0x710 MASK 0 is quiet",
        !dw_i2c_retarget_snapshot_should_publish(&d, false));
    d.s2_raw_intr_stat=0x510;
    CHECK("S2 RAW 0x510 MASK 0 is quiet",
        !dw_i2c_retarget_snapshot_should_publish(&d, false));
    d=retarget_normal(); d.s2_raw_intr_stat=0x10; d.s2_intr_mask=0x10;
    CHECK("S2 masked RAW interrupt publishes",
        dw_i2c_retarget_snapshot_should_publish(&d, false));
    d=retarget_normal(); d.s2_intr_stat=1;
    CHECK("S2 nonzero INTR_STAT publishes",
        dw_i2c_retarget_snapshot_should_publish(&d, false));
    d=retarget_normal(); d.s2_enable=0;
    CHECK("S2 unexpected IC_ENABLE publishes",
        dw_i2c_retarget_snapshot_should_publish(&d, false));
    d=retarget_normal(); d.s2_status=0x7;
    CHECK("S2 unexpected IC_STATUS publishes",
        dw_i2c_retarget_snapshot_should_publish(&d, false));
    d=retarget_normal(); d.s2_txflr=1;
    CHECK("S2 nonzero TXFLR publishes",
        dw_i2c_retarget_snapshot_should_publish(&d, false));
    d=retarget_normal(); d.s2_rxflr=1;
    CHECK("S2 nonzero RXFLR publishes",
        dw_i2c_retarget_snapshot_should_publish(&d, false));
    d=retarget_normal(); d.s2_tx_abort_source=1;
    CHECK("S2 nonzero TX_ABRT_SOURCE publishes",
        dw_i2c_retarget_snapshot_should_publish(&d, false));
    d=retarget_normal();
    sv[0]=&d.s2_raw_intr_valid; sv[1]=&d.s2_intr_stat_valid;
    sv[2]=&d.s2_intr_mask_valid; sv[3]=&d.s2_enable_valid;
    sv[4]=&d.s2_status_valid; sv[5]=&d.s2_txflr_valid;
    sv[6]=&d.s2_rxflr_valid; sv[7]=&d.s2_tx_abort_source_valid;
    for (i=0;i<8;i++) {
        *sv[i]=false;
        CHECK("invalid S2 register sample publishes",
            dw_i2c_retarget_snapshot_should_publish(&d, false));
        d=retarget_normal();
        sv[0]=&d.s2_raw_intr_valid; sv[1]=&d.s2_intr_stat_valid;
        sv[2]=&d.s2_intr_mask_valid; sv[3]=&d.s2_enable_valid;
        sv[4]=&d.s2_status_valid; sv[5]=&d.s2_txflr_valid;
        sv[6]=&d.s2_rxflr_valid; sv[7]=&d.s2_tx_abort_source_valid;
    }
    d=retarget_normal();
    CHECK("failed retarget forces normal S2 publication",
        dw_i2c_retarget_snapshot_should_publish(&d, true));
    d.s2_sampled=false;
    CHECK("unsampled S2 is not fabricated",
        !dw_i2c_retarget_snapshot_should_publish(&d, true));
    (void)printf("P32_C_TESTS=%u\n", passed);
    return (0);
}
