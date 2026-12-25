#!/usr/bin/env python3
"""Host fault-injection tests which compile the real LinuxKPI Bus Master functions.

This is a non-native test: production state-machine functions are extracted
unchanged from an applied pinned source tree, then linked with deterministic
PCI/FMA/module-hold stubs. It does not claim DDI runtime or hardware PASS.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

FUNCTIONS = (
    "lkpi_pci_master_quarantine_locked",
    "lkpi_pci_master_hold_locked",
    "lkpi_cfg_write",
    "lkpi_pci_busmaster_claim",
    "lkpi_pci_busmaster_release",
    "lkpi_pci_command_update",
    "lkpi_pci_busmaster_owned",
    "lkpi_pci_busmaster_quarantined",
    "lkpi_pci_busmaster_quarantine_if_active",
)

HARNESS_PREFIX = r"""
#define _GNU_SOURCE
#include <errno.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef pthread_mutex_t kmutex_t;

#define PCI_COMMAND 0x04
#define PCI_COMMAND_IO 0x0001
#define PCI_COMMAND_MASTER 0x0004

enum lkpi_master_state {
    LKPI_MASTER_UNCLAIMED,
    LKPI_MASTER_CLAIM_IN_PROGRESS,
    LKPI_MASTER_CLAIMED,
    LKPI_MASTER_RELEASE_PENDING,
    LKPI_MASTER_QUARANTINED
};

struct dev_ops { int unused; };
struct device { void *lkpi_dip; };
struct lkpi_pdev;
struct pci_dev {
    struct device dev;
    bool lkpi_foreign;
    struct lkpi_pdev *private_state;
};
struct lkpi_pdev {
    struct pci_dev lp_pdev;
    kmutex_t lp_cmd_lock;
    enum lkpi_master_state lp_master_state;
    bool lp_master_preexisting;
    bool lp_driver_held;
    uint32_t lp_cfg_fault;
    u16 hw_command;
};

static struct lkpi_pdev fixture;
static struct dev_ops fake_ops;
static int fixture_ready;
static int hold_fail;
static int hold_refs;
static int release_refs;
static int read_fail_at;
static int read_mismatch_at;
static u16 read_mismatch_mask;
static int write_fail;
static int write_fail_after_mutation;
static int raw_write_count;
static int config_read_count;
static int checks;
static int failures;

#define dev_err(dev, ...) ((void)0)
#define dev_warn(dev, ...) ((void)0)

static inline void mutex_enter(kmutex_t *m) { (void)pthread_mutex_lock(m); }
static inline void mutex_exit(kmutex_t *m) { (void)pthread_mutex_unlock(m); }

static struct lkpi_pdev *
lkpi_pdev(const struct pci_dev *dev)
{
    return (dev->private_state);
}

static struct dev_ops *
mod_hold_dev_by_devi(void *dip)
{
    (void)dip;
    if (hold_fail)
        return NULL;
    hold_refs++;
    return (&fake_ops);
}

static void
mod_rele_dev_by_devi(void *dip)
{
    (void)dip;
    release_refs++;
    if (hold_refs > 0)
        hold_refs--;
}

static int
lkpi_cfg_write_raw(const struct pci_dev *dev, int where, int size, u32 val)
{
    struct lkpi_pdev *lp = lkpi_pdev(dev);
    (void)where;
    (void)size;
    raw_write_count++;
    if (write_fail) {
        if (write_fail_after_mutation)
            lp->hw_command = (u16)val;
        __atomic_store_n(&lp->lp_cfg_fault, 1, __ATOMIC_SEQ_CST);
        return (-EIO);
    }
    lp->hw_command = (u16)val;
    return (0);
}

static int
pci_read_config_word(const struct pci_dev *dev, int where, u16 *val)
{
    struct lkpi_pdev *lp = lkpi_pdev(dev);
    (void)where;
    config_read_count++;
    if (read_fail_at != 0 && config_read_count == read_fail_at) {
        __atomic_store_n(&lp->lp_cfg_fault, 1, __ATOMIC_SEQ_CST);
        return (-EIO);
    }
    *val = lp->hw_command;
    if (read_mismatch_at != 0 && config_read_count == read_mismatch_at)
        *val ^= read_mismatch_mask;
    return (0);
}

static void
reset_fixture(u16 command)
{
    if (fixture_ready)
        (void)pthread_mutex_destroy(&fixture.lp_cmd_lock);
    memset(&fixture, 0, sizeof (fixture));
    (void)pthread_mutex_init(&fixture.lp_cmd_lock, NULL);
    fixture.lp_pdev.private_state = &fixture;
    fixture.lp_pdev.dev.lkpi_dip = &fixture;
    fixture.hw_command = command;
    hold_fail = 0;
    hold_refs = 0;
    release_refs = 0;
    read_fail_at = 0;
    read_mismatch_at = 0;
    read_mismatch_mask = 0;
    write_fail = 0;
    write_fail_after_mutation = 0;
    raw_write_count = 0;
    config_read_count = 0;
    fixture_ready = 1;
}

#define CHECK(c) do { \
    checks++; \
    if (!(c)) { \
        failures++; \
        fprintf(stderr, "CHECK failed at %s:%d: %s\n", __FILE__, __LINE__, #c); \
    } \
} while (0)

#define TEST(name) static void name(void)

"""

HARNESS_TESTS = r"""
TEST(test_claim_success_preserves_unrelated_bits)
{
    const u16 base = 0x0143;
    reset_fixture(base);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == 0);
    CHECK(fixture.lp_master_state == LKPI_MASTER_CLAIMED);
    CHECK((fixture.hw_command & PCI_COMMAND_MASTER) != 0);
    CHECK((fixture.hw_command & ~PCI_COMMAND_MASTER) == base);
    CHECK(hold_refs == 1 && fixture.lp_driver_held);
    CHECK(raw_write_count == 1);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == -EALREADY);
    CHECK(raw_write_count == 1);
}

TEST(test_claim_refuses_foreign_wrapper)
{
    reset_fixture(0);
    fixture.lp_pdev.lkpi_foreign = true;
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == -EPERM);
    CHECK(raw_write_count == 0 && config_read_count == 0 && hold_refs == 0);
}

TEST(test_claim_refuses_module_hold_failure_without_touching_config)
{
    reset_fixture(0);
    hold_fail = 1;
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == -ENODEV);
    CHECK(fixture.lp_master_state == LKPI_MASTER_UNCLAIMED);
    CHECK(config_read_count == 0 && raw_write_count == 0);
}

TEST(test_preexisting_master_is_quarantined_not_adopted)
{
    reset_fixture(PCI_COMMAND_MASTER | 0x0100);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == -EBUSY);
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK(fixture.lp_master_preexisting);
    CHECK((fixture.hw_command & PCI_COMMAND_MASTER) != 0);
    CHECK(raw_write_count == 0 && hold_refs == 1);
}

TEST(test_fma_read_failure_during_claim_is_sticky_and_quarantined)
{
    reset_fixture(0x0140);
    read_fail_at = 1;
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == -EIO);
    CHECK(fixture.lp_cfg_fault == 1);
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK(lkpi_pci_busmaster_quarantined(&fixture.lp_pdev));
    CHECK(hold_refs == 1 && raw_write_count == 0);
}

TEST(test_fma_write_failure_during_claim_is_quarantined)
{
    reset_fixture(0x0140);
    write_fail = 1;
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == -EIO);
    CHECK(fixture.lp_cfg_fault == 1);
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK(hold_refs == 1 && raw_write_count == 1);
}

TEST(test_claim_readback_mismatch_is_quarantined)
{
    reset_fixture(0x0140);
    read_mismatch_at = 2;
    read_mismatch_mask = PCI_COMMAND_MASTER;
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == -EIO);
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK(hold_refs == 1);
}

TEST(test_release_requires_explicit_quiesce)
{
    reset_fixture(0x0101);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == 0);
    CHECK(lkpi_pci_busmaster_release(&fixture.lp_pdev, false) == -EPERM);
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK((fixture.hw_command & PCI_COMMAND_MASTER) != 0);
    CHECK(hold_refs == 1);
}

TEST(test_release_fma_read_failure_retains_master_and_resources)
{
    reset_fixture(0x0101);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == 0);
    config_read_count = 0;
    read_fail_at = 1;
    CHECK(lkpi_pci_busmaster_release(&fixture.lp_pdev, true) == -EIO);
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK((fixture.hw_command & PCI_COMMAND_MASTER) != 0);
    CHECK(hold_refs == 1);
}

TEST(test_release_fma_write_failure_quarantines)
{
    reset_fixture(0x0101);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == 0);
    write_fail = 1;
    CHECK(lkpi_pci_busmaster_release(&fixture.lp_pdev, true) == -EIO);
    CHECK(fixture.lp_cfg_fault == 1);
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK((fixture.hw_command & PCI_COMMAND_MASTER) != 0);
    CHECK(hold_refs == 1);
}

TEST(test_release_readback_fma_failure_after_clear_quarantines)
{
    reset_fixture(0x0101);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == 0);
    config_read_count = 0;
    read_fail_at = 2;
    CHECK(lkpi_pci_busmaster_release(&fixture.lp_pdev, true) == -EIO);
    CHECK((fixture.hw_command & PCI_COMMAND_MASTER) == 0);
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK(hold_refs == 1);
}

TEST(test_release_readback_mismatch_after_clear_quarantines)
{
    reset_fixture(0x0101);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == 0);
    config_read_count = 0;
    read_mismatch_at = 2;
    read_mismatch_mask = PCI_COMMAND_MASTER;
    CHECK(lkpi_pci_busmaster_release(&fixture.lp_pdev, true) == -EIO);
    CHECK((fixture.hw_command & PCI_COMMAND_MASTER) == 0);
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK(hold_refs == 1);
}

TEST(test_release_success_preserves_unrelated_command_bits)
{
    const u16 base = 0x0141;
    reset_fixture(base);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == 0);
    CHECK(lkpi_pci_busmaster_release(&fixture.lp_pdev, true) == 0);
    CHECK(fixture.lp_master_state == LKPI_MASTER_UNCLAIMED);
    CHECK(fixture.hw_command == base);
    CHECK(hold_refs == 1 && release_refs == 0);
}

TEST(test_vga_command_update_changes_only_io_decode)
{
    const u16 base = 0x0140;
    u16 old_command = 0;
    reset_fixture(base);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == 0);
    CHECK(lkpi_pci_command_update(&fixture.lp_pdev, PCI_COMMAND_IO,
        PCI_COMMAND_IO, &old_command) == 0);
    CHECK(old_command == (u16)(base | PCI_COMMAND_MASTER));
    CHECK(fixture.hw_command == (u16)(base | PCI_COMMAND_MASTER | PCI_COMMAND_IO));
    CHECK(fixture.lp_master_state == LKPI_MASTER_CLAIMED);
    CHECK(hold_refs == 1 && release_refs == 0);
}

TEST(test_vga_command_update_rejects_non_io_bits)
{
    u16 old_command = 0;
    reset_fixture(0x0100);
    CHECK(lkpi_pci_command_update(&fixture.lp_pdev, PCI_COMMAND_MASTER,
        PCI_COMMAND_MASTER, &old_command) == -EPERM);
    CHECK(raw_write_count == 0 && config_read_count == 0);
}

TEST(test_vga_temporary_hold_is_released_only_after_verified_update)
{
    u16 old_command = 0;
    reset_fixture(0x0100);
    CHECK(lkpi_pci_command_update(&fixture.lp_pdev, PCI_COMMAND_IO,
        PCI_COMMAND_IO, &old_command) == 0);
    CHECK((fixture.hw_command & PCI_COMMAND_IO) != 0);
    CHECK(hold_refs == 0 && release_refs == 1);
    CHECK(fixture.lp_master_state == LKPI_MASTER_UNCLAIMED);
}

TEST(test_quarantine_gate_retains_active_busmaster)
{
    reset_fixture(0x0100);
    CHECK(lkpi_pci_busmaster_claim(&fixture.lp_pdev) == 0);
    CHECK(lkpi_pci_busmaster_quarantine_if_active(&fixture.lp_pdev));
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK((fixture.hw_command & PCI_COMMAND_MASTER) != 0);
    CHECK(hold_refs == 1);
}

TEST(test_quarantine_gate_catches_sticky_fma_fault_without_claim)
{
    reset_fixture(0x0100);
    fixture.lp_cfg_fault = 1;
    CHECK(lkpi_pci_busmaster_quarantine_if_active(&fixture.lp_pdev));
    CHECK(fixture.lp_master_state == LKPI_MASTER_QUARANTINED);
    CHECK(hold_refs == 1);
}

TEST(test_clean_unclaimed_device_does_not_enter_quarantine)
{
    reset_fixture(0x0141);
    CHECK(!lkpi_pci_busmaster_quarantine_if_active(&fixture.lp_pdev));
    CHECK(fixture.lp_master_state == LKPI_MASTER_UNCLAIMED);
    CHECK(hold_refs == 0);
}

TEST(test_public_command_register_write_is_blocked)
{
    reset_fixture(0x0100);
    CHECK(lkpi_cfg_write(&fixture.lp_pdev, PCI_COMMAND, sizeof(u16),
        PCI_COMMAND_MASTER) == -EPERM);
    CHECK(raw_write_count == 0);
    CHECK(lkpi_cfg_write(&fixture.lp_pdev, 0x40, 4, 0x12345678) == 0);
    CHECK(raw_write_count == 1);
}

static pthread_barrier_t claim_barrier;
static int concurrent_results[2];

static void *
concurrent_claim(void *arg)
{
    int slot = (int)(intptr_t)arg;
    (void)pthread_barrier_wait(&claim_barrier);
    concurrent_results[slot] = lkpi_pci_busmaster_claim(&fixture.lp_pdev);
    return NULL;
}

TEST(test_claim_is_serialized_between_concurrent_callers)
{
    pthread_t a, b;
    reset_fixture(0x0100);
    concurrent_results[0] = 12345;
    concurrent_results[1] = 12345;
    CHECK(pthread_barrier_init(&claim_barrier, NULL, 2) == 0);
    CHECK(pthread_create(&a, NULL, concurrent_claim, (void *)(intptr_t)0) == 0);
    CHECK(pthread_create(&b, NULL, concurrent_claim, (void *)(intptr_t)1) == 0);
    CHECK(pthread_join(a, NULL) == 0);
    CHECK(pthread_join(b, NULL) == 0);
    (void)pthread_barrier_destroy(&claim_barrier);
    CHECK((concurrent_results[0] == 0 && concurrent_results[1] == -EALREADY) ||
          (concurrent_results[1] == 0 && concurrent_results[0] == -EALREADY));
    CHECK(raw_write_count == 1);
    CHECK(fixture.lp_master_state == LKPI_MASTER_CLAIMED);
    CHECK(hold_refs == 1);
}

struct test_case { const char *name; void (*fn)(void); };
static const struct test_case test_cases[] = {
    {"claim_success", test_claim_success_preserves_unrelated_bits},
    {"foreign", test_claim_refuses_foreign_wrapper},
    {"hold_failure", test_claim_refuses_module_hold_failure_without_touching_config},
    {"preexisting_master", test_preexisting_master_is_quarantined_not_adopted},
    {"claim_fma_read", test_fma_read_failure_during_claim_is_sticky_and_quarantined},
    {"claim_fma_write", test_fma_write_failure_during_claim_is_quarantined},
    {"claim_readback", test_claim_readback_mismatch_is_quarantined},
    {"release_quiesce", test_release_requires_explicit_quiesce},
    {"release_fma_read", test_release_fma_read_failure_retains_master_and_resources},
    {"release_fma_write", test_release_fma_write_failure_quarantines},
    {"release_fma_readback", test_release_readback_fma_failure_after_clear_quarantines},
    {"release_readback_mismatch", test_release_readback_mismatch_after_clear_quarantines},
    {"release_success", test_release_success_preserves_unrelated_command_bits},
    {"vga_io", test_vga_command_update_changes_only_io_decode},
    {"vga_invalid_mask", test_vga_command_update_rejects_non_io_bits},
    {"vga_temporary_hold", test_vga_temporary_hold_is_released_only_after_verified_update},
    {"quarantine_active", test_quarantine_gate_retains_active_busmaster},
    {"quarantine_sticky_fma", test_quarantine_gate_catches_sticky_fma_fault_without_claim},
    {"quarantine_clean", test_clean_unclaimed_device_does_not_enter_quarantine},
    {"public_command_write", test_public_command_register_write_is_blocked},
    {"concurrent_claim", test_claim_is_serialized_between_concurrent_callers},
};

int
main(void)
{
    size_t i;
    for (i = 0; i < sizeof (test_cases) / sizeof (test_cases[0]); i++) {
        int before = failures;
        test_cases[i].fn();
        printf("%s %s\n", failures == before ? "PASS" : "FAIL",
            test_cases[i].name);
    }
    printf("%zu production-function tests, %d checks, %d failures\n",
        sizeof (test_cases) / sizeof (test_cases[0]), checks, failures);
    if (fixture_ready)
        (void)pthread_mutex_destroy(&fixture.lp_cmd_lock);
    return (failures == 0 ? 0 : 1);
}
"""

def extract_function(source: str, name: str) -> str:
    pattern = re.compile(
        r"(?m)^(?:static\s+)?(?:void|int|bool)\s+"
        + re.escape(name)
        + r"\s*\("
    )
    match = pattern.search(source)
    if not match:
        raise AssertionError("production function not found: " + name)
    brace = source.find("{", match.end())
    if brace < 0:
        raise AssertionError("function body missing: " + name)

    depth = 0
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    i = brace
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if line_comment:
            if ch == "\n":
                line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        else:
            if ch == "/" and nxt == "/":
                line_comment = True
                i += 1
            elif ch == "/" and nxt == "*":
                block_comment = True
                i += 1
            elif ch in ('"', "'"):
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return source[match.start():i + 1]
        i += 1
    raise AssertionError("unterminated function body: " + name)


SOURCE_ROOT = None


class BusMasterProductionIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if SOURCE_ROOT is None:
            raise RuntimeError("usage: test_lkpi_busmaster_integration_patch.py <applied-pinned-source-root>")
        cls.source_root = SOURCE_ROOT.resolve()
        cls.lkpi_path = cls.source_root / "usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c"
        cls.pci_header_path = cls.source_root / "usr/src/uts/common/io/linuxkpi/include/linux/pci.h"
        cls.i915_path = cls.source_root / "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c"
        cls.vga_path = cls.source_root / "usr/src/contrib/linux/drivers/gpu/drm/i915/display/intel_vga.c"
        cls.private_path = cls.source_root / "usr/src/uts/common/io/linuxkpi/private.d/pci.txt"
        cls.lkpi = cls.lkpi_path.read_text(encoding="utf-8")
        cls.pci_header = cls.pci_header_path.read_text(encoding="utf-8")
        cls.i915 = cls.i915_path.read_text(encoding="utf-8")
        cls.vga = cls.vga_path.read_text(encoding="utf-8")
        cls.private = cls.private_path.read_text(encoding="utf-8")

        functions = "\n\n".join(extract_function(cls.lkpi, name) for name in FUNCTIONS)
        harness = HARNESS_PREFIX + functions + "\n" + HARNESS_TESTS

        cc = os.environ.get("CC", "cc")
        if shutil.which(cc) is None:
            raise RuntimeError("C compiler not found: " + cc)
        cls.tempdir = tempfile.TemporaryDirectory(prefix="lkpi-busmaster-test-")
        c_path = Path(cls.tempdir.name) / "busmaster-production-functions.c"
        exe_path = Path(cls.tempdir.name) / "busmaster-production-functions"
        c_path.write_text(harness, encoding="utf-8")
        compile_result = subprocess.run(
            [cc, "-std=gnu11", "-O1", "-g", "-pthread", "-Wall",
             "-Werror=implicit-function-declaration", str(c_path), "-o", str(exe_path)],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            timeout=30,
        )
        if compile_result.returncode != 0:
            raise AssertionError(
                "production-function host harness compilation failed\n"
                + compile_result.stdout + compile_result.stderr
            )
        cls.harness_result = subprocess.run(
            [str(exe_path)], text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, check=False, timeout=30,
        )

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "tempdir"):
            cls.tempdir.cleanup()

    def test_production_function_fault_injection_harness(self):
        self.assertEqual(self.harness_result.returncode, 0,
                         self.harness_result.stdout + self.harness_result.stderr)
        self.assertIn("21 production-function tests", self.harness_result.stdout)
        self.assertIn("0 failures", self.harness_result.stdout)
        print(self.harness_result.stdout, end="")

    def test_command_lock_is_initialized_and_destroyed(self):
        self.assertIn("(mutex_init)(&lp->lp_cmd_lock", self.lkpi)
        self.assertIn("mutex_destroy)(&lp->lp_cmd_lock)", self.lkpi)
        self.assertIn("mutex_enter(&lp->lp_cmd_lock)", self.lkpi)

    def test_fma_faults_are_sticky_and_quarantine_precedes_devres_release(self):
        self.assertGreaterEqual(self.lkpi.count("ddi_check_acc_handle(dev->lkpi_cfg)"), 2)
        self.assertIn("__atomic_store_n(&lp->lp_cfg_fault, 1", self.lkpi)
        self.assertIn("lkpi_pci_busmaster_quarantine_if_active(pdev)", self.lkpi)
        attach = extract_function(self.lkpi, "lkpi_pci_attach")
        detach = extract_function(self.lkpi, "lkpi_pci_detach")
        self.assertLess(attach.index("lkpi_pci_busmaster_quarantine_if_active(pdev)"),
                        attach.index("lkpi_devres_release_all(&pdev->dev)"))
        self.assertLess(detach.index("lkpi_pci_busmaster_quarantine_if_active(pdev)"),
                        detach.index("lkpi_devres_release_all(&pdev->dev)"))

    def test_wrapper_release_refuses_quarantine_and_drops_lock_only_on_safe_path(self):
        release = extract_function(self.lkpi, "lkpi_pci_release")
        self.assertLess(release.index("lkpi_pci_busmaster_quarantine_if_active(pdev)"),
                        release.index("pci_free_irq_vectors(pdev)"))
        self.assertLess(release.index("pci_config_teardown"),
                        release.index("mod_rele_dev_by_devi"))
        self.assertIn("LKPI_MASTER_QUARANTINED", release)

    def test_i915_quiesce_and_do_release_gates_are_ordered(self):
        quiesce = extract_function(self.i915, "i915n_quiesce_gt_for_busmaster")
        self.assertLess(quiesce.index("intel_gsc_uc_flush_work"),
                        quiesce.index("intel_gt_set_wedged"))
        self.assertLess(quiesce.index("intel_gt_set_wedged"),
                        quiesce.index("intel_gt_wait_for_idle"))
        remove = extract_function(self.i915, "i915_driver_remove")
        self.assertLess(remove.index("i915n_release_busmaster"),
                        remove.index("i915_gem_driver_remove"))
        self.assertIn("i915->do_release = false;", remove)
        probe = extract_function(self.i915, "i915_driver_probe")
        self.assertIn("i915->do_release = false;", probe)
        release = extract_function(self.i915, "i915_driver_release")
        self.assertLess(release.index("if (!dev_priv->do_release)"),
                        release.index("i915_gem_driver_release"))

    def test_vga_io_decode_is_the_only_checked_command_register_exception(self):
        self.assertIn("lkpi_pci_command_update(pdev, PCI_COMMAND_IO", self.vga)
        self.assertIn("clear != PCI_COMMAND_IO", self.lkpi)
        self.assertIn("lkpi_pci_busmaster_quarantine_if_active", self.pci_header)
        self.assertIn("mod_hold_dev_by_devi", self.private)
        self.assertIn("mod_rele_dev_by_devi", self.private)


if __name__ == "__main__":
    if len(os.sys.argv) < 2:
        raise SystemExit("usage: test_lkpi_busmaster_integration_patch.py <applied-pinned-source-root> [-v]")
    SOURCE_ROOT = Path(os.sys.argv.pop(1)).resolve()
    unittest.main(verbosity=2)
