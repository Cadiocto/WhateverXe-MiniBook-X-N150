# Exact target patch order

Target commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.

1. 0001-i2cnex-firmware-children.patch
2. 0002-intel-lpss-i2c-driver-build.patch
3. 0003-intel-lpss-i2c-pci-alias.patch
4. 0004-intel-lpss-i2c-source.patch
5. 0005-phase-e-provider-safety-and-timing.patch
6. 0006-phase-e-i2cnex-fw-port-detach-accounting.patch
7. 0007-phase-e-firmware-locking-and-identity.patch
8. 0008-phase-f-acpica-boundary-and-contract-fixes.patch
9. 0009-i2c-client-v1-raw-transfer.patch
10. 0010-intel-lpss-i2c-v1-raw-provider.patch
11. 0011-allow-gpio-less-acpi-i2c-hid-polling.patch
12. 0012-runtime-hid-config-register-acpi-dsm.patch
13. 0013-tp-iichid-native-client-attach.patch
14. 0014-tp-iichid-kernel-input-objects.patch
15. 0015-tp-iichid-kernel-input-dispatch-and-vuid.patch
16. 0016-tp-iichid-consms-dacf-link.patch
17. 0017-tp-iichid-streams-ioctl-and-recovery-fix.patch

The production workflow first verifies the immutable bootstrap archive SHA-256 and
its internal file manifest. It then rebases two stale line coordinates in patch
0001 to the actual exact-target locations verified on illumos commit
c893fd03ad8b8be59f62b9f3a1573835ff5b1b67:
- i2cnex.h device struct begins at line 104 (not 105)
- i2cnex.c detach guard begins at line 1842 (not 1839)

Only hunk coordinates change; source context and implementation remain intact.
Each patch is then applied in order to a pristine exact-target checkout using
`git apply --stat`, `git apply --check`, `git apply`, and `git diff --check`.
