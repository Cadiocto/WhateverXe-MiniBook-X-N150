#!/usr/bin/env python3
"""Exercise the actual LPSS logging blocks on a P31 or P32 replay."""
from pathlib import Path
import os
import shlex
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve() / 'usr/src/uts/intel/intel_lpss_i2c'
src = (root / 'intel_lpss_i2c.c').read_text()


def section(start, end):
    i = src.index(start)
    return src[i:src.index(end, i)]


# Use real DW types and logger bodies. Inject only the outcomes of retarget,
# executor and handle check. Stop before the recovery block.
helpers = ''
if '\nlpss_snapshot_idle(' in src:
    helpers = section('static boolean_t\nlpss_snapshot_idle(', 'static int\nlpss_prepare_target(')
s2 = section('        if (diag.s2_sampled', '\n}\n')
loggers = section('static void\nlpss_log_stop_snapshot(', 'static void\nlpss_i2c_transfer(')
transfer = section('            &sc->sc_exec_state, &msg, &result);',
                   '                /* Pure software validation').split('\n', 1)[1]
code = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include "dw_i2c_exec.h"
#include "dw_i2c_probe.h"
#include "dw_i2c_retarget.h"
typedef unsigned int uint_t, i2c_req_flags_t;
typedef unsigned long long u_longlong_t;
typedef int boolean_t;
typedef struct { uint_t ia_addr; } i2c_addr_t;
typedef struct {
    uint64_t sc_active_request_id, sc_bar_phys;
    int sc_instance, sc_reg_handle;
    uint_t sc_enable_command_valid, sc_enable_command, sc_enable_status_valid;
    uint_t sc_enable_status_last, sc_regs_size, sc_ready, sc_suspended;
    dw_i2c_probe_info_t sc_probe;
    dw_i2c_exec_config_t sc_exec_cfg;
} lpss_i2c_t;
#define LPSS_I2C_CONTROLLER_NAME "test"
#define B_TRUE 1
#define B_FALSE 0
#define CE_NOTE 1
#define CE_WARN 2
#define DDI_SUCCESS 0
#define ddi_check_acc_handle(h) (h)
#define dw_i2c_retarget_status_name(x) "retarget"
#define dw_i2c_exec_stage_name(x) ((x)==DW_I2C_STAGE_MMIO_CHECK?"MMIO":"exec")
#define dw_i2c_exec_error_name(x) "error"
#define dw_i2c_plan_error_name(x) "plan"
static char logs[12][1024];
static int count, failures;
static void cmn_err(int level, const char *fmt, ...) {
    va_list ap;
    (void)level;
    if (count >= 12) exit(2);
    va_start(ap,fmt);
    vsnprintf(logs[count],sizeof logs[0],fmt,ap);
    va_end(ap);
    if (!strstr(logs[count],"req=4294967299 ")) exit(3);
    count++;
}
''' + helpers + loggers + r'''
static int prepare(lpss_i2c_t *sc, dw_i2c_retarget_diag_t diag,
                   dw_i2c_retarget_status_t status) {
    uint16_t address=44;
''' + s2 + r'''
}
static void finish(lpss_i2c_t *sc, dw_i2c_exec_result_t result,
                   dw_i2c_exec_error_t error) {
    uint64_t reqid=sc->sc_active_request_id;
    const char *api="raw-v2";
    i2c_addr_t *addr=NULL;
    uint_t flags=0,wlen=0,rlen=32;
''' + transfer + r'''
    }
}
static void check(const char *name, dw_i2c_exec_snapshot_t s, int sampled,
                  int emit, int fail, int late, int retfail, int s2emit) {
    dw_i2c_exec_result_t r={0};
    dw_i2c_retarget_diag_t d={0};
    lpss_i2c_t sc={0};
    int bad, i;
    sc.sc_active_request_id=4294967299ULL;
    sc.sc_reg_handle=late;
    r.s0=r.s1=s;
    r.s0_sampled=sampled & 1;
    r.s1_sampled=sampled & 2;
    d.s2_sampled=sampled != 0;
'''
for field in ('raw_intr_stat', 'intr_stat', 'intr_mask', 'enable', 'status',
              'txflr', 'rxflr', 'tx_abort_source'):
    valid = 'raw_intr_valid' if field == 'raw_intr_stat' else field + '_valid'
    for key in (field, valid):
        code += f'    d.s2_{key}=s.{key};\n'
code += r'''
    count=0;
    bad=prepare(&sc,d,retfail?DW_I2C_RETARGET_ACCESS_FAILED:DW_I2C_RETARGET_OK)!=-retfail;
    bad |= count != 2*(s2emit+retfail);
    if (s2emit) bad |= !strstr(logs[0],"S2 req") || !strstr(logs[1],"S2_FIFO");
    if (retfail) bad |= !strstr(logs[2*s2emit],"TARGET_PREPARE_FAIL");
    printf("%s S2=%d ",name,count);
    count=0;
    finish(&sc,r,fail?DW_I2C_EXEC_ECONTROLLER:DW_I2C_EXEC_OK);
    i=0;
    if (emit & 1) {
        bad |= !strstr(logs[i++],"S0 req");
        bad |= !strstr(logs[i++],"S0_FIFO");
    }
    if (emit & 2) {
        bad |= !strstr(logs[i++],"S1 req");
        bad |= !strstr(logs[i++],"S1_FIFO");
    }
    if (fail || late) {
        bad |= !strstr(logs[i],"EXEC_FAIL");
        if (late) bad |= !strstr(logs[i],"stage=MMIO");
        i+=5;
    }
    bad |= count!=i || sc.sc_active_request_id!=0;
    printf("STOP+error=%d %s\n",count,bad?"FAIL":"PASS");
    failures+=!!bad;
}
int main(void) {
    dw_i2c_exec_snapshot_t idle={0x510,0,0,1,6,0,0,0,1,1,1,1,1,1,1,1};
    dw_i2c_exec_snapshot_t s=idle;
    check("idle510",s,3,0,0,0,0,0);
    s.raw_intr_stat=0x710; check("idle710",s,3,0,0,0,0,0);
    s.raw_intr_stat=0x400; s.intr_mask=1; check("masked",s,3,0,0,0,0,0);
    check("executor",idle,3,3,1,0,0,0);
    check("late-handle",idle,3,3,0,1,0,0);
    check("retarget",idle,3,0,0,0,1,1);
    check("no-capture",idle,0,0,1,0,1,0);
    check("clear-failure",idle,1,1,1,0,0,0);
#define CASE(f,v) s=idle; s.f=v; check(#f "=" #v,s,3,3,0,0,0,1)
    CASE(raw_intr_valid,0); CASE(intr_stat_valid,0); CASE(intr_mask_valid,0);
    CASE(enable_valid,0); CASE(status_valid,0); CASE(txflr_valid,0);
    CASE(rxflr_valid,0); CASE(tx_abort_source_valid,0);
    CASE(intr_stat,1); CASE(intr_mask,0x400); CASE(enable,2);
    CASE(status,7); CASE(status,0x26); CASE(status,2);
    CASE(txflr,1); CASE(rxflr,1); CASE(tx_abort_source,1);
    return failures!=0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    c = Path(tmp) / 'logging.c'
    exe = c.with_suffix('')
    c.write_text(code)
    cmd = [*shlex.split(os.environ.get('CC', 'cc')), '-std=c99', '-Wall',
           '-Wextra', '-Werror', '-pedantic', '-I', str(root), str(c), '-o', str(exe)]
    for args in (cmd, [str(exe)]):
        print(shlex.join(args), flush=True)
        rc = subprocess.run(args).returncode
        print('EXIT', rc)
        if rc:
            sys.exit(rc)
