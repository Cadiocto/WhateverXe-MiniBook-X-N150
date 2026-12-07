# CHUWI MiniBook X N150 native touchpad driver

Target: OpenIndiana Hipster 2026.10, x86_64.
Immutable illumos target:
- commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`
- tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`
- kernel identity `illumos-c893fd03ad`

## Driver architecture

`Intel LPSS I²C3 -> i2cnex firmware child -> tp_iichid -> HID-over-I²C -> HID report parser -> HMT -> pointer/VUID -> STREAMS Firm_event`.

## Repository layout

- `driver/`: canonical kernel source overlay and Makefile integration reference.
- `patches/`: ordered 0001–0017 patch series, exact-target overrides, and SHA-256 manifests.
- `tests/`: source blocker regression checks.
- `evidence/`: authoritative 0015 verification, exact-target replay log, and target identity records.
- `build/`: patch preparation and production build/module/package verification.
- `package/`: install, verify, uninstall and rollback scripts plus package metadata.

## Exact-target integration — 8 December 2026

The effective patch series is applied in order from a clean checkout of the exact target commit/tree. Every patch passed `git apply --check`, `git apply`, and `git diff --check`. The latest integrated tree SHA is:

`df400afd5b2eaf208c3a6bfb6eb9020113c0d438`

The 18 production kernel overlay files match the integrated target byte-for-byte; the expected `TP_IICHID_OBJS` list contains nine objects; DACF attach/detach entries are unique.

The full authoritative patch 0015 is 101,689 bytes with SHA-256:

`55d3eab7ce7f66deb57fd1fc93f0a5cad240f8097a5ce4d58dba4015fea0be09`

The six exact-target override patches are stored as direct reviewable text files under `patches/` and verified by `SHA256SUMS-PRODUCTION-OVERRIDES.txt`. The complete effective sequence is verified by `SHA256SUMS-PATCH-SERIES-0001-0017.txt`. No nested override ZIP or Base64 transport archive is required by the production workflow.

## Production build and acceptance

A source integration pass is not a built or working driver. Acceptance requires a completed OpenIndiana production workflow that:
1. checks out the exact immutable illumos commit/tree;
2. validates all patch hashes and applies patches 0001–0017 sequentially;
3. verifies the 18-file kernel overlay, object list and DACF integration;
4. runs the native illumos build;
5. obtains `i2cnex`, `intel_lpss_i2c`, and `tp_iichid` kernel modules;
6. verifies ELF64/AMD64/ET_REL/Solaris OSABI, CTF, symbols and dependencies;
7. builds and verifies the installable package and publishes SHA-256 evidence.

The build script records a nonzero full-nightly result separately and still checks whether all three requested modules were produced by completed target build stages. Packaging is allowed only if every required module passes all binary checks. A missing or invalid module fails the workflow and leaves the logs for diagnosis.

Physical laptop installation, module loading, real I²C transactions and hardware acceptance remain **NOT RUN** and require separate owner authorization. A successful CI module build is not proof of physical touchpad operation.
