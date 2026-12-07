# Exact-target patch application order

Immutable target:
- Repository: `illumos/illumos-gate`
- Commit: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`
- Tree: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`
- Kernel identity: `illumos-c893fd03ad`

Apply the following effective 17-patch series in this exact order:

1. `0001-i2cnex-firmware-children.patch` (exact-target override)
2. `0002-intel-lpss-i2c-driver-build.patch` (bootstrap)
3. `0003-intel-lpss-i2c-pci-alias.patch` (bootstrap)
4. `0004-intel-lpss-i2c-source.patch` (bootstrap)
5. `0005-phase-e-provider-safety-and-timing.patch` (exact-target override)
6. `0006-phase-e-i2cnex-fw-port-detach-accounting.patch` (bootstrap)
7. `0007-phase-e-firmware-locking-and-identity.patch` (bootstrap)
8. `0008-phase-f-acpica-boundary-and-contract-fixes.patch` (exact-target override)
9. `0009-i2c-client-v1-raw-transfer.patch` (exact-target override)
10. `0010-intel-lpss-i2c-v1-raw-provider.patch` (bootstrap)
11. `0011-allow-gpio-less-acpi-i2c-hid-polling.patch` (bootstrap)
12. `0012-runtime-hid-config-register-acpi-dsm.patch` (bootstrap)
13. `0013-tp-iichid-native-client-attach.patch` (bootstrap)
14. `0014-tp-iichid-kernel-input-objects.patch`
15. `0015-tp-iichid-kernel-input-dispatch-and-vuid.patch` (authoritative full original)
16. `0016-tp-iichid-consms-dacf-link.patch`
17. `0017-tp-iichid-streams-ioctl-and-recovery-fix.patch` (exact-target override)

The original 13-patch bootstrap archive remains immutable and is verified by
`build/prepare-patches.py`. The six exact-target overrides (0001, 0005, 0008,
0009, 0015, 0017) are committed as direct text files under `patches/`.
`SHA256SUMS-PRODUCTION-OVERRIDES.txt` verifies those six files and
`SHA256SUMS-PATCH-SERIES-0001-0017.txt` verifies the effective complete series.

Authoritative patch 0015:
- Bytes: 101,689
- SHA-256: `55d3eab7ce7f66deb57fd1fc93f0a5cad240f8097a5ce4d58dba4015fea0be09`

The 8 December exact-target replay record states that all 17 patches passed
`git apply --check`, `git apply`, and `git diff --check` sequentially from a
clean checkout. Integrated tree SHA:
`df400afd5b2eaf208c3a6bfb6eb9020113c0d438`.
Kernel overlay comparison: 18/18 exact. `TP_IICHID_OBJS`: 9/9. DACF
post-attach and pre-detach entries: one each.

This is source integration evidence only. Production module compilation,
ELF/CTF/dependency verification, package creation and physical hardware
testing remain separate acceptance gates.
