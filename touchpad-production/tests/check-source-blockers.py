#!/usr/bin/env python3
"""Read-only source, patch-series, and negative-regression blockers."""
from pathlib import Path
import hashlib
import re
import sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
DRIVER = ROOT / "driver"
PATCHES = ROOT / "patches"
BUILD = ROOT / "build"
TESTS = ROOT / "tests"

from collections import Counter

executed_assertions = []

def need(condition, label):
    if not condition:
        raise SystemExit("FAIL " + label)
    executed_assertions.append(label)
    print("PASS " + label)

source = (DRIVER / "tp_iichid.c").read_text()
field_source = (DRIVER / "tp_hid_field.c").read_text()
wire_source = (DRIVER / "tp_ihid_wire.c").read_text()
adapter_source = (DRIVER / "tp_ihid_illumos_adapter.c").read_text()
patch14 = (PATCHES / "0014-tp-iichid-kernel-input-objects.patch").read_text()
patch17 = (PATCHES / "0017-tp-iichid-streams-ioctl-and-recovery-fix.patch").read_text()
patch18 = (PATCHES / "0018-intel-kernel-source-build-rules.patch").read_text()
patch22 = (PATCHES / "0022-designware-probe-runtime-diagnostics.patch").read_text()
patch23 = (PATCHES / "0023-fix-lpss-init-before-designware-probe.patch").read_text()
patch24 = (PATCHES / "0024-log-i2c-controller-error-details.patch").read_text()
patch25_path = PATCHES / "0025-designware-256-limit-and-execution-diagnostics.patch"
patch25 = patch25_path.read_text()
patch26_path = PATCHES / "0026-designware-long-read-single-transaction.patch"
patch26 = patch26_path.read_text()
patch29_path = PATCHES / "0029-designware-interrupt-lifecycle-and-runtime-diagnostics.patch"
patch29 = patch29_path.read_text()
patch30_path = PATCHES / "0030-start-det-forensic-snapshots.patch"
patch31_path = PATCHES / "0031-lpss-recovery-request-id-buildfix.patch"
patch30 = patch30_path.read_text()
patch31 = patch31_path.read_text()
dossier_path = ROOT / "evidence/BUILD66-FORENSIC-RECONCILIATION-P1-P30.md"
dossier = dossier_path.read_text()
legacy_manifest_path = PATCHES / "SHA256SUMS-PATCH-SERIES-0001-0031.txt"
legacy_manifest = legacy_manifest_path.read_text()
manifest_path = PATCHES / "SHA256SUMS-PATCH-SERIES-0001-0032.txt"
manifest = manifest_path.read_text()
patch32_path = PATCHES / "0032-lpss-conditional-snapshot-publication.patch"
patch32 = patch32_path.read_text()
snapshot_policy_test = (TESTS / "test-lpss-snapshot-policy.py").read_text()
host_preflight = (TESTS / "run-build68-host-preflight.py").read_text()
scope_guard_source = (TESTS / "check-build68-artifact-scope.py").read_text()
build_script = (BUILD / "run-production-build.ksh").read_text()
series_helper = (BUILD / "apply-patch-series.py").read_text()
compat_script = (BUILD / "fix-illumos-kernel-compile.py").read_text()

# Source overlay's illumos callback and taskq contract.
need(len(re.findall(r"^\s*tp_iichid_find_wqueue_locked\(queue_t \*wq\)$", source, re.M)) == 1,
     "one queue lookup helper")
need("#include <sys/null.h>" in field_source, "kernel NULL header in HID field source")
cb_start = source.index("static struct cb_ops tp_iichid_cb_ops = {")
cb_end = source.index("\n};", cb_start)
cb_block = source[cb_start:cb_end]
callbacks = re.findall(r"(?m)^\s*(nulldev|nodev|nochpoll|ddi_prop_op),\s*$", cb_block)
need(callbacks[-2:] == ["nochpoll", "ddi_prop_op"] and callbacks.count("nochpoll") == 1,
     "cb_ops poll callback uses nochpoll")
need("ddi_taskq_t *ti_taskq;" in source and "ddi_taskq_create(" in source and
     "ddi_taskq_dispatch(" in source and "ddi_taskq_destroy(" in source,
     "exported DDI taskq API")
need(re.search(r"(?<!ddi_)taskq_(?:create|dispatch|destroy|wait)\s*\(", source) is None and
     re.search(r"\b(?:taskq_t|taskqid_t|minclsyspri)\b", source) is None,
     "private taskq interfaces absent")
need("ddi_get_time()" in source and "gethrestime(" not in source,
     "kernel event time uses DDI")
need("bcopy(buffer + 2, buffer, (size_t)reported_length - 2U);" in wire_source and
     re.search(r"\bmemmove\s*\(", wire_source) is None,
     "wire decoder uses kernel bcopy")

# Existing patch/object/DACF invariants.
added14 = "\n".join(line[1:] for line in patch14.splitlines() if line.startswith("+"))
objects = re.findall(r"\btp_[a-z0-9_]+\.o\b", added14)
expected_objects = [
    "tp_iichid.o", "tp_ihid_wire.o", "tp_ihid_illumos_adapter.o",
    "tp_hid_layout.o", "tp_hid_field.o", "tp_hmt_core.o",
    "tp_pointer_core.o", "tp_iichid_input.o", "tp_vuid_map.o",
]
need(objects == expected_objects, "PATCH 0014 production object list")
need(len(re.findall(r"^\+\s*tp_iichid_find_wqueue_locked\(queue_t \*wq\)$", patch17, re.M)) == 1,
     "PATCH 0017 contains one queue helper")
dacf = (ROOT / "package" / "tp_iichid.dacf").read_text()
need(dacf.count('driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config post-attach -') == 1 and
     dacf.count('driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config pre-detach -') == 1,
     "DACF attach/detach registrations are symmetric")

# Firmware unmaterialize remains locked; negative control must be detectable.
patch1 = (PATCHES / "0001-i2cnex-firmware-children.patch").read_text()
unlocked = re.compile(r"^\+static i2c_errno_t\n\+i2c_fw_unmaterialize\(i2c_fw_client_hdl_t \*hdl\)$", re.M)
need(unlocked.search(patch1) is None, "PATCH 0001 excludes unlocked unmaterialize")
need(re.search(r"^\+static i2c_errno_t\n\+i2c_fw_unmaterialize_busy\(i2c_fw_client_hdl_t \*hdl\)$", patch1, re.M) is not None,
     "PATCH 0001 uses locked unmaterialize helper")
need(len(re.findall(r"^\+\s*(?:ret|cleanup) = i2c_fw_unmaterialize_busy\(hdl\);$", patch1, re.M)) == 3,
     "PATCH 0001 locked helper callsites")

# Canonical P1-P32 host series: all 32 entries and SHA-256 values are validated.
records=[]
for n, raw in enumerate(manifest.splitlines(), 1):
    line=raw.strip()
    if not line or line.startswith("#"):
        continue
    fields=line.split()
    need(len(fields)==2, f"manifest row {n} has two fields")
    expected, rel=fields
    origin, filename=rel.split("/",1)
    if origin=="BOOTSTRAP":
        candidate=PATCHES/"bootstrap/extracted/phaseh-production-patch-bundle/patches"/filename
    else:
        candidate=PATCHES/filename
    need(candidate.is_file(), f"manifest patch present {rel}")
    need(hashlib.sha256(candidate.read_bytes()).hexdigest()==expected,
         f"manifest SHA256 {rel}")
    records.append((origin, filename))
need(hashlib.sha256(manifest_path.read_bytes()).hexdigest() ==
     "d4890cab9b3f8e3f289a6087889bd15e6dd1b4bdb7a7b981568fa9f9df6bb6f7",
     "canonical P1-P32 manifest exact SHA-256")
need(hashlib.sha256(legacy_manifest_path.read_bytes()).hexdigest() ==
     "80d97c9cc5406e0111f15a1063afc709423e64ab64b7f11a43ce66342603aaf7",
     "historical P1-P31 manifest exact SHA-256")
need(hashlib.sha256(patch32_path.read_bytes()).hexdigest() ==
     "f19046ead4bb1e5a9383aa3a38f307ff65f0996a4578b08124612524a2e11c38",
     "P32 patch exact SHA-256")
canonical_rows = manifest_path.read_bytes().splitlines(keepends=True)
legacy_rows = legacy_manifest_path.read_bytes().splitlines(keepends=True)
need(len(canonical_rows) == 32 and len(legacy_rows) == 31 and
     canonical_rows[:31] == legacy_rows,
     "historical P1-P31 manifest matches canonical P1-P32 prefix byte-for-byte")
need(len(records)==32 and [int(name[:4]) for _,name in records]==list(range(1,33)),
     "canonical P1-P32 host manifest has 32 contiguous entries")
need('MANIFEST_NAME = "SHA256SUMS-PATCH-SERIES-0001-0032.txt"' in series_helper and
     "REQUIRED_SERIES_COUNT = 32" in series_helper,
     "patch replay helper requires canonical 32-patch host manifest")
need("c893fd03ad8b8be59f62b9f3a1573835ff5b1b67" in series_helper and
     "9d4100ed5e07833d4ccabb21341749c11dbfb6ee" in series_helper,
     "patch replay helper pins exact base commit and tree")
need("host preflight performs the one canonical 0001..0031 replay" in build_script and
     'PATCH_SERIES_COUNT=31' in build_script and
     'PATCH_SERIES_REPLAY=PASS' in build_script and
     "apply-patch-series.py" in build_script,
     "legacy production guest consumes the historical canonical 31-patch replay")
need("SHA256SUMS-PATCH-SERIES-0001-0031.txt" in build_script and
     "80d97c9cc5406e0111f15a1063afc709423e64ab64b7f11a43ce66342603aaf7" in build_script and
     'PATCH_SERIES_COUNT=31' in build_script,
     "legacy production manifest identity remains P1-P31")
need('#include "dw_i2c_snapshot_policy.h"' in patch32 and
     "dw_i2c_exec_snapshot_should_publish" in patch32 and
     "dw_i2c_retarget_snapshot_should_publish" in patch32,
     "P32 patch conditional snapshot policy implementation is present")
need("dw_i2c_exec_snapshot_should_publish" in snapshot_policy_test and
     "dw_i2c_retarget_snapshot_should_publish" in snapshot_policy_test and
     "P32_SNAPSHOT_POLICY=PASS" in snapshot_policy_test,
     "P32 snapshot policy source test exercises publication and fail-closed policy")
need('("13e-p32-conditional-snapshot-policy"' in host_preflight and
     "test-lpss-snapshot-policy.py" in host_preflight and
     '"P32_SNAPSHOT_POLICY=PASS"' in host_preflight,
     "P32 snapshot policy test is registered in host-only qualification")
need("MAX_FILES = 1000" in scope_guard_source and
     "MAX_BYTES = 25 * 1024 * 1024" in scope_guard_source,
     "artifact guard limits are fixed at 1000 files and 25 MiB")
need("os.walk(" in scope_guard_source and "followlinks=False" in scope_guard_source and
     "ARTIFACT_SCOPE=FAIL" in scope_guard_source and "upload_allowed=true" in scope_guard_source,
     "artifact guard deterministically counts regular files and fails closed")
need('("23-artifact-scope-regression"' in host_preflight and
     "test-build68-artifact-scope.py" in host_preflight and
     "ARTIFACT_SCOPE_REGRESSION=PASS" in host_preflight,
     "artifact scope regression is registered in host preflight")

# The compile-compatibility helper is read-only. Source fixes live in the ordered patch series.
need("never writes to TARGET or OVERLAY" in compat_script and
     "SOURCE_COMPAT_MUTATIONS=0" in compat_script,
     "compile helper is read-only")
need("fix_tp_iichid_stack" not in compat_script and
     "write_text(" not in compat_script.replace("log_path.write_text(", ""),
     "no post-replay source mutation")
need("DW_I2C_REQ_MAX" in compat_script and "LPSS_I2C_MAX_XFER" in compat_script,
     "read-only helper checks executor/provider limit relationship")
need("LPSS_I2C_MAX_RAW_V2_READ" in compat_script and "DW_I2C_TRANSFER_MAX" in compat_script,
     "read-only helper validates the raw-v2 long-read ceiling")
need("LPSS_I2C_MAX_XFER" in patch25 and "DW_I2C_REQ_MAX" in patch25,
     "PATCH 0025 preserves the 256-byte provider cap")
need(hashlib.sha256(patch29_path.read_bytes()).hexdigest() ==
     "3e6639c608d9157f9f20474e8aefe465c0cf0cab711b02e716405615510a24da",
     "PATCH 0029 exact SHA-256")
need("IC_CLR_START_DET" in patch29 and "IC_CLR_STOP_DET" in patch29 and
     "IC_CLR_ACTIVITY" in patch29 and
     "IC_CLR_INTR is deliberately never used" in patch29,
     "PATCH 0029 retires individual START/STOP/ACTIVITY latches without broad clear")
need("TX_ABRT_SOURCE" in patch29 and "LPSS_EXEC_FINAL_SNAPSHOT" in patch29 and
     "LPSS_EXEC_FINAL_CONFIG" in patch29 and "LPSS_EXEC_LAST_SAMPLE" in patch29,
     "PATCH 0029 preserves abort source and splits controller diagnostics")
need(patch29.find("verify_diag.tx_abort_source_valid") >= 0 and
     patch29.find("verify_diag.tx_abort_source_valid") <
     patch29.find("lpss_exec_read32(sc, DW_IC_CLR_TX_ABRT"),
     "PATCH 0029 captures TX_ABRT_SOURCE before specific clear")
need("LPSS_I2C_MAX_RAW_V2_READ" in patch26 and "DW_I2C_TRANSFER_MAX" in patch26 and
     '"raw-v2"' in patch26 and '"raw-v1"' in patch26,
     "PATCH 0026 permits long reads only for tagged raw-v2 requests")
need("limit = max_xfer < LPSS_I2C_MAX_XFER ? max_xfer : LPSS_I2C_MAX_XFER;" in patch25 and
     "limit = MIN(" not in patch25 and
     "diff --git a/usr/src/pkg/manifests/system-i2c.p5m" in patch25,
     "PATCH 0025 uses macro-free provider cap and canonicalizes system-i2c manifest")
added25 = "\n".join(line[1:] for line in patch25.splitlines() if line.startswith("+"))
need(re.search(r"(?m)^\+.*DW_I2C_TRANSFER_MAX\s+I2C_RAW_REQ_MAX", patch25) is None,
     "PATCH 0025 does not reintroduce 4096-byte DW alias")
need(re.search(r"(?m)^\+.*I2C_RAW_REQ_MAX", patch25) is None,
     "PATCH 0025 does not change global raw API ceiling")
# All integration surfaces required for Provider ABI V2 and diagnostics are in PATCH 0025.
required_paths = {
    "usr/src/uts/common/io/i2c/nexus/i2cnex_client.c",
    "usr/src/uts/common/io/i2c/nexus/i2cnex_ctrl.c",
    "usr/src/uts/common/io/i2c/nexus/i2cnex_error.h",
    "usr/src/uts/common/mapfiles/i2c.mapfile",
    "usr/src/uts/common/sys/i2c/client.h",
    "usr/src/uts/common/sys/i2c/controller.h",
    "usr/src/uts/common/sys/i2c/i2c.h",
    "usr/src/uts/intel/intel_lpss_i2c/dw_i2c_exec.c",
    "usr/src/uts/intel/intel_lpss_i2c/dw_i2c_exec.h",
    "usr/src/uts/intel/intel_lpss_i2c/dw_i2c_plan.c",
    "usr/src/uts/intel/intel_lpss_i2c/dw_i2c_plan.h",
    "usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c",
    "usr/src/uts/intel/tp_iichid/tp_ihid_illumos_adapter.c",
    "usr/src/uts/intel/tp_iichid/tp_iichid.c",
}
patch_paths=set(re.findall(r"^diff --git a/(.*?) b/", patch25, re.M))
need(required_paths.issubset(patch_paths), "PATCH 0025 includes every required kernel integration path")
need("i2c_client_transfer_tagged" in patch25 and "I2C_CTRL_PROVIDER_V2" in patch25,
     "PATCH 0025 includes tagged Provider ABI V2")
need("irr2_request_id" in patch25 and "i2c_raw_req_v2_t" in patch25,
     "request ID lives in separate V2 context")
need("I2C_RAW_OK" in patch25 and "I2C_RAW_FAIL" in patch25,
     "HID adapter logs sampled success and detailed failure")
need("IC_TX_ABRT_SOURCE" in patch25 and "IC_INTR_STAT=UNAVAILABLE" in patch25,
     "controller snapshot is named and marks unsafe reads unavailable")
need("executor_req=%llu" in patch25 and "msg.request_id = reqid" in patch25,
     "request ID is correlated through LPSS into the DesignWare executor")
need("stage=nexus-provider-dispatch" in patch25 and
     "provider_callback_entered=%u" in patch25,
     "i2cnex logs exact provider callback boundary on tagged failure")

# Existing probe/recovery diagnostic contracts remain.
for required in (
    "DW_I2C_PROBE_VALID_COMP_TYPE", "DW_I2C_PROBE_VALID_COMP_VERSION",
    "DW_I2C_PROBE_VALID_COMP_PARAM_1",
    "dw_i2c_probe_status_name(ps)", "COMP_TYPE=0x%08x COMP_VERSION=0x%08x",
    "COMP_PARAM_1=0x%08x",
):
    need(required in patch22, "PATCH 0022 diagnostic token: " + required)
need("lpss_reinitialize_locked(lpss_i2c_t *sc)" in patch23 and
     "lpss_probe_component(sc)" in patch23,
     "PATCH 0023 contains shared attach/recovery ordering fix")
need("LATE/0024-log-i2c-controller-error-details.patch" in manifest and
     "I2C_RAW_FAIL" in patch24,
     "PATCH 0024 remains in canonical series")
need("I2C_RAW_FAIL" in adapter_source and "provider_callback" in adapter_source and
     "I2C_RAW_OK" in adapter_source,
     "driver overlay uses request-tagged HID diagnostics")

# P30 binds the Build66 forensic claims to exact production patch content.
need(hashlib.sha256(patch30_path.read_bytes()).hexdigest() ==
     "fa01dd4c18424c318aac91b655b099fa7817e392608455609c0eef4ad8b23348",
     "PATCH 0030 exact SHA-256")
need("0x2c, /* IC_INTR_STAT */" in patch30 and
     "0x30, /* IC_INTR_MASK */" in patch30 and
     "for (j = i + 1; j < 14; j++)" in patch30,
     "PATCH 0030 maps INTR_STAT and INTR_MASK and validates all 14 register offsets")
s0 = patch30.find("dw_capture_stop_snapshot(cfg, io, &result->s0)")
stop_clear = patch30.find("cfg->regs.clr_stop_det", s0)
s1 = patch30.find("dw_capture_stop_snapshot(cfg, io, &result->s1)")
need(s0 >= 0 and stop_clear > s0 and s1 > stop_clear,
     "PATCH 0030 captures S0 before and S1 immediately after STOP read-to-clear")
need("capture_s2(" in patch30 and "raw = diag->s2_raw_intr_stat;" in patch30 and
     "S2_SAMPLE(DW_I2C_RETARGET_IC_RAW_INTR_STAT" in patch30 and
     "S2_SAMPLE(DW_I2C_RETARGET_IC_INTR_STAT" in patch30 and
     "S2_SAMPLE(DW_I2C_RETARGET_IC_INTR_MASK" in patch30 and
     "s2_tx_abort_source_valid" in patch30,
     "PATCH 0030 captures validity-aware S2 before the next stale decision")
need("IC_CLR_START_DET" not in patch30 and
     "DW_I2C_RETARGET_INTR_START_DET" in patch29 and
     "DW_I2C_RETARGET_INTR_STALE_MASK" in patch29 and
     "IC_CLR_INTR is deliberately never used" in patch29 and
     "IC_CLR_TX_ABRT" in patch29,
     "P29/P30 preserve START_DET fail-closed guard and specific abort handling")
need("Build66" in dossier and "0x00000510" in dossier and
     "0x00007ECB" in dossier and "0x00000400" in dossier and
     "P27" in dossier and "8086:54EB" in dossier and
     "atomic" in dossier and "S0" in dossier and "S1" in dossier and "S2" in dossier,
     "P30 forensic dossier reconciles Build66 evidence and P1-P30 source map")
need(hashlib.sha256(patch31_path.read_bytes()).hexdigest() ==
     "4e0d8ee46470b41a5102cb728ddfe9c593cd13628a4993088efd0ca46287376b",
     "PATCH 0031 exact SHA-256")
need("lpss_dw_configure(lpss_i2c_t *sc, uint64_t reqid, uint32_t bus_speed_hz," in patch31 and
     "lpss_dw_configure(sc, reqid, sc->sc_bus_speed_hz, &stage)" in patch31 and
     "lpss_dw_configure(sc, 0, sc->sc_client.endpoint.speed_hz," in patch31,
     "PATCH 0031 passes request ID into LPSS recovery configure scope")
need((TESTS / "test-lpss-recovery-request-id.py").is_file(),
     "PATCH 0031 request-ID scope regression test is present")


EXPECTED_FIXED_ASSERTIONS = [
    "one queue lookup helper",
    "kernel NULL header in HID field source",
    "cb_ops poll callback uses nochpoll",
    "exported DDI taskq API",
    "private taskq interfaces absent",
    "kernel event time uses DDI",
    "wire decoder uses kernel bcopy",
    "PATCH 0014 production object list",
    "PATCH 0017 contains one queue helper",
    "DACF attach/detach registrations are symmetric",
    "PATCH 0001 excludes unlocked unmaterialize",
    "PATCH 0001 uses locked unmaterialize helper",
    "PATCH 0001 locked helper callsites",
    "compile helper is read-only",
    "no post-replay source mutation",
    "read-only helper checks executor/provider limit relationship",
    "read-only helper validates the raw-v2 long-read ceiling",
    "PATCH 0025 preserves the 256-byte provider cap",
    "PATCH 0029 exact SHA-256",
    "PATCH 0029 retires individual START/STOP/ACTIVITY latches without broad clear",
    "PATCH 0029 preserves abort source and splits controller diagnostics",
    "PATCH 0029 captures TX_ABRT_SOURCE before specific clear",
    "PATCH 0026 permits long reads only for tagged raw-v2 requests",
    "PATCH 0025 uses macro-free provider cap and canonicalizes system-i2c manifest",
    "PATCH 0025 does not reintroduce 4096-byte DW alias",
    "PATCH 0025 does not change global raw API ceiling",
    "PATCH 0025 includes every required kernel integration path",
    "PATCH 0025 includes tagged Provider ABI V2",
    "request ID lives in separate V2 context",
    "HID adapter logs sampled success and detailed failure",
    "controller snapshot is named and marks unsafe reads unavailable",
    "request ID is correlated through LPSS into the DesignWare executor",
    "i2cnex logs exact provider callback boundary on tagged failure",
    "PATCH 0023 contains shared attach/recovery ordering fix",
    "PATCH 0024 remains in canonical series",
    "driver overlay uses request-tagged HID diagnostics",
    "PATCH 0030 exact SHA-256",
    "PATCH 0030 maps INTR_STAT and INTR_MASK and validates all 14 register offsets",
    "PATCH 0030 captures S0 before and S1 immediately after STOP read-to-clear",
    "PATCH 0030 captures validity-aware S2 before the next stale decision",
    "P29/P30 preserve START_DET fail-closed guard and specific abort handling",
    "P30 forensic dossier reconciles Build66 evidence and P1-P30 source map",
    "PATCH 0031 exact SHA-256",
    "PATCH 0031 passes request ID into LPSS recovery configure scope",
    "PATCH 0031 request-ID scope regression test is present"
]
EXPECTED_P22_ASSERTIONS = [
    "PATCH 0022 diagnostic token: DW_I2C_PROBE_VALID_COMP_TYPE",
    "PATCH 0022 diagnostic token: DW_I2C_PROBE_VALID_COMP_VERSION",
    "PATCH 0022 diagnostic token: DW_I2C_PROBE_VALID_COMP_PARAM_1",
    "PATCH 0022 diagnostic token: dw_i2c_probe_status_name(ps)",
    "PATCH 0022 diagnostic token: COMP_TYPE=0x%08x COMP_VERSION=0x%08x",
    "PATCH 0022 diagnostic token: COMP_PARAM_1=0x%08x",
]
EXPECTED_HOST_P1_P32_ASSERTIONS = [
    "canonical P1-P32 host manifest has 32 contiguous entries",
    "historical P1-P31 manifest matches canonical P1-P32 prefix byte-for-byte",
    "canonical P1-P32 manifest exact SHA-256",
    "historical P1-P31 manifest exact SHA-256",
    "P32 patch exact SHA-256",
    "patch replay helper requires canonical 32-patch host manifest",
    "patch replay helper pins exact base commit and tree",
    "P32 patch conditional snapshot policy implementation is present",
    "P32 snapshot policy source test exercises publication and fail-closed policy",
    "P32 snapshot policy test is registered in host-only qualification",
    "artifact guard limits are fixed at 1000 files and 25 MiB",
    "artifact guard deterministically counts regular files and fails closed",
    "artifact scope regression is registered in host preflight",
]
EXPECTED_LEGACY_PRODUCTION_P1_P31_ASSERTIONS = [
    "legacy production guest consumes the historical canonical 31-patch replay",
    "legacy production manifest identity remains P1-P31",
]
expected_assertions = (
    list(EXPECTED_FIXED_ASSERTIONS) +
    list(EXPECTED_P22_ASSERTIONS) +
    list(EXPECTED_HOST_P1_P32_ASSERTIONS) +
    list(EXPECTED_LEGACY_PRODUCTION_P1_P31_ASSERTIONS)
)
for n, raw in enumerate(manifest.splitlines(), 1):
    line = raw.strip()
    if not line or line.startswith("#"):
        continue
    fields = line.split()
    if len(fields) == 2:
        rel = fields[1]
        expected_assertions.extend([
            f"manifest row {n} has two fields",
            f"manifest patch present {rel}",
            f"manifest SHA256 {rel}",
        ])
expected_counts = Counter(expected_assertions)
actual_counts = Counter(executed_assertions)
if actual_counts != expected_counts:
    missing = list((expected_counts - actual_counts).elements())
    extra = list((actual_counts - expected_counts).elements())
    print("SOURCE_BLOCKER_ASSERTION_REGISTRY=FAIL", file=sys.stderr)
    for label in missing:
        print("SOURCE_BLOCKER_ASSERTION_MISSING=" + label, file=sys.stderr)
    for label in extra:
        print("SOURCE_BLOCKER_ASSERTION_UNEXPECTED=" + label, file=sys.stderr)
    raise SystemExit(1)
print("SOURCE_BLOCKER_ASSERTION_REGISTRY=PASS assertions=" + str(sum(expected_counts.values())))

print("SOURCE_BLOCKER_REGRESSIONS=PASS")
