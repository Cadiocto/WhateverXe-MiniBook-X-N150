"""Host checks for patch 0001.

The identity/accounting model is deliberately separate from production Rust.
It checks the intended ownership invariant; it is not a substitute for the
upstream drm-core Rust unit test or a target kernel build.
"""
from __future__ import annotations

import re
import unittest
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "patches" / "0001-gem-reservation-owner-guard.patch"
README = ROOT / "patches" / "README.md"

UPSTREAM_COMMIT = "f65a9df3079f57a8479cd1d966bcd400e5def710"
UPSTREAM_TREE = "5b76c9ffaa7515e765dc6e778c56b5c35d144f21"
GEM_BLOB = "a9900014008b043fa19cebfb3797577cc1e796a9"
FFI_GEM_BLOB = "6c576847c782628b03a7696a16d4c4d5ee304aaa"
LIB_BLOB = "f4812065fdcd0046759786ee8988d3d3c21b2c8a"
GEM_PATH = "usr/src/uts/common/io/drm/drm-core/src/gem.rs"
FFI_PATH = "usr/src/uts/common/io/drm/drm_core/src/ffi/gem.rs"
LIB_PATH = "usr/src/uts/common/io/drm/drm-core/src/lib.rs"
HELPER_PATH = "usr/src/uts/common/io/drm/drm-core/src/gem_reservation_owner.rs"


def section_after(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    finish = text.index(end, begin)
    return text[begin:finish]


@dataclass
class Reservation:
    owner: "Core"
    bytes: int
    live: bool = True

    def release(self) -> None:
        if self.live:
            self.owner.memory -= self.bytes
            self.live = False


@dataclass
class Core:
    limit: int
    memory: int = 0
    segments: int = 0

    def reserve(self, size: int) -> Reservation:
        if size <= 0 or self.memory + size > self.limit:
            raise MemoryError("GEM budget exceeded")
        self.memory += size
        return Reservation(self, size)

    def create_reserved(self, reservation: Reservation, object_bytes: int) -> None:
        if reservation.owner is not self:
            reservation.release()
            raise ValueError("EINVAL")
        if object_bytes != reservation.bytes or object_bytes <= 0 or object_bytes % 4096:
            reservation.release()
            raise ValueError("EINVAL")
        # Ownership of the charge moves to the new GEM object.
        reservation.live = False

    def charge_reserved(self, reservation: Reservation, segments: int) -> None:
        if reservation.owner is not self:
            reservation.release()
            raise ValueError("EINVAL")
        reservation.live = False
        self.segments += segments


class PatchContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")
        cls.readme = README.read_text(encoding="utf-8")

    def test_patch_is_bound_to_exact_pinned_source(self) -> None:
        self.assertIn(UPSTREAM_COMMIT, self.readme)
        self.assertIn(UPSTREAM_TREE, self.readme)
        for blob in (GEM_BLOB, FFI_GEM_BLOB, LIB_BLOB):
            self.assertIn(blob, self.readme)
        paths = re.findall(r"^diff --git a/(.+?) b/", self.patch, re.MULTILINE)
        self.assertEqual(paths, [HELPER_PATH, LIB_PATH, GEM_PATH, FFI_PATH])
        self.assertIn("pub(crate) mod gem_reservation_owner;", self.patch)
        self.assertIn("pub(crate) fn matches<T: ?Sized>", self.patch)

    def test_create_reserved_rejects_foreign_core_before_adopting_charge(self) -> None:
        begin = self.patch.index(" pub fn create_reserved(")
        marker = "         this.housekeeping(ctx);"
        finish = self.patch.index(marker, begin) + len(marker)
        body = self.patch[begin:finish]
        self.assertIn("reservation_owner_matches(reservation.core, &**this)", body)
        self.assertIn("return Err(Errno::EINVAL);", body)
        self.assertLess(body.index("reservation_owner_matches"), body.index("this.housekeeping"))
        self.assertIn("core::mem::forget(reservation)", self.patch)

    def test_charge_reserved_rejects_foreign_core_before_forget(self) -> None:
        body = section_after(
            self.patch,
            " pub fn charge_reserved(",
            "         core::mem::forget(reservation);",
        )
        self.assertIn("reservation_owner_matches(reservation.core, self)", body)
        self.assertIn("return Err(Errno::EINVAL);", body)

    def test_ffi_propagates_reservation_owner_error(self) -> None:
        self.assertIn("gem.charge_reserved(res, segs).map_err(|e| (e, ()))?;", self.patch)

    def test_upstream_rust_unit_regression_is_included(self) -> None:
        self.assertIn("mod tests", self.patch)
        self.assertIn("fn only_the_originating_core_matches()", self.patch)
        self.assertIn("core::ptr::eq(owner, target)", self.patch)
        self.assertIn("gem_reservation_owner::tests", self.readme)


class ReservationAccountingModelTests(unittest.TestCase):
    def test_cross_device_create_rejects_and_refunds_original_budget(self) -> None:
        first = Core(limit=8192)
        second = Core(limit=8192)
        reservation = first.reserve(4096)
        with self.assertRaisesRegex(ValueError, "EINVAL"):
            second.create_reserved(reservation, 4096)
        self.assertEqual(first.memory, 0)
        self.assertEqual(second.memory, 0)
        self.assertTrue(not reservation.live)

    def test_cross_device_backing_charge_rejects_and_refunds(self) -> None:
        first = Core(limit=8192)
        second = Core(limit=8192)
        reservation = first.reserve(4096)
        with self.assertRaisesRegex(ValueError, "EINVAL"):
            second.charge_reserved(reservation, 3)
        self.assertEqual((first.memory, second.memory), (0, 0))
        self.assertEqual(second.segments, 0)

    def test_same_device_create_transfers_exactly_one_charge(self) -> None:
        core = Core(limit=8192)
        reservation = core.reserve(4096)
        core.create_reserved(reservation, 4096)
        self.assertEqual(core.memory, 4096)
        self.assertFalse(reservation.live)
        reservation.release()
        self.assertEqual(core.memory, 4096)

    def test_same_device_backing_charge_transfers_charge_and_segments(self) -> None:
        core = Core(limit=8192)
        reservation = core.reserve(4096)
        core.charge_reserved(reservation, 2)
        self.assertEqual((core.memory, core.segments), (4096, 2))
        self.assertFalse(reservation.live)
        reservation.release()
        self.assertEqual(core.memory, 4096)


if __name__ == "__main__":
    unittest.main(verbosity=2)
