# GPU-RUN012 — Bus Master ownership model / first implementation slice

**Date:** 2026-12-25  
**Branch parent:** `c11ff531fc804375148e83213937703214c63102`  
**Scope:** target-independent ownership transaction model and host fault-injection. This is not yet wired into LinuxKPI or i915 and does not qualify DDI FMA, native kernel ABI or hardware.

## Implemented

- Added `gpu-n150/memory/adln_busmaster_owner.h/.c`.
- States: `UNCLAIMED`, `CLAIM_IN_PROGRESS`, `CLAIMED`, `RELEASE_PENDING`, `QUARANTINED`.
- Owned-device boundary is explicit; foreign wrappers return `-EPERM` without any config callback.
- Claim only succeeds after checked read, MASTER-clear precondition, RMW setting only MASTER, post-write access check, readback, MASTER-set proof and unrelated-command-bits equality.
- Pre-existing MASTER is not claimed or cleared; claim returns `-EBUSY` and performs no write.
- Any uncertain read/write/access-check/readback after transaction start transitions to terminal `QUARANTINED`; subsequent release refuses to access config again.
- Release is idempotent after success and is permitted only from `CLAIMED`. Caller contract requires stopping submission, quiescing every GT, retiring requests and ensuring no DMA-capable context remains before calling release. The model itself does not quiesce hardware.
- Release clears only MASTER, checks the access handle, reads back, verifies MASTER=0 and verifies all other PCI_COMMAND bits were preserved.

## Host regression

Runner: `gpu-n150/tests/run-adln-busmaster-owner-tests.sh`  
Compiler: GCC/CC C99, `-Wall -Wextra -Werror -pedantic -fsanitize=undefined`.

Exact local command:

```sh
cc -std=c99 -Wall -Wextra -Werror -pedantic -fsanitize=undefined \
  -I/tmp/oi-p0 /tmp/oi-p0/adln_busmaster_owner.c \
  /tmp/oi-p0/adln_busmaster_owner_test.c -o /tmp/oi-p0/test
/tmp/oi-p0/test
```

Result: **19/19 PASS**, including successful claim/release and unrelated-bit preservation; pre-existing MASTER; foreign wrapper; read/write/access-check/readback failures in claim and release; MASTER mismatch; non-MASTER mutation; idempotence; permanent quarantine; and release after external clearing.

Candidate file SHA-256:

- `adln_busmaster_owner.c`: `cb0b67705ea232f84ae3cc07320020e209c7701b7268f6e8b3f19988072efbc6`
- `adln_busmaster_owner.h`: `038b697534071b8b4bf8da878330cab5bd6213179bea8f5152e7e20164d84dc6`
- `adln_busmaster_owner_test.c`: `5dc7fa33720ee629c6985a1f8428e9ea1431fd057c2ff462b4678f7f714c93b5`
- `run-adln-busmaster-owner-tests.sh`: `1c1b0399cec8895f91d4a243ccd183bc84f4dbc19cfe17f170ea6655c717451a`

## Explicit limits / next integration work

This slice is a standalone state-machine primitive and host model. It is not in the native `tus.txt` A1 production inventory, not called from LinuxKPI, and does not yet alter `pci_set_master()`, `pci_clear_master()`, `pci_disable_device()`, FMA init, `lkpi_cfg_read/write()`, `lkpi_pci_new()`, `lkpi_pci_detach()`, or i915 teardown. Therefore no P0 is marked closed by this commit.

Next integration patch must:
1. Add per-instance state and serialization to owned LinuxKPI wrappers; use checked callbacks that call `ddi_check_acc_handle()` on a FLAGERR handle.
2. Initialize DDI FMA ACCCHK before owned `pci_config_setup()`, verify parent and returned child capability, and finalize exactly once in attach/detach context.
3. Convert the two direct config reads in `lkpi_pci_new()` to checked config accessors; latch any access error and reject further unsafe access.
4. Introduce checked illumos APIs for claim/release and preserve foreign/pre-existing MASTER.
5. Insert release only after i915 GT/GEM quiescence and before engine/GEM/DMA backing frees; block devres/BAR/config/wrapper/module release when state is pending/unknown.
6. Extend fault injection to LinuxKPI attach/remove/detach lifetime and FMA init/fini count; then run native OpenIndiana compile/ABI verification.

No hardware, PCI config, BAR/MMIO, DMA, GPU submission, attach or probe operation was performed. Physical qualification remains blocked.


## Source-pair boundary correction — 2026-12-25

Run #36 `51680577609` reached the strict source-pair replay after the FMA review contract tests and the pinned-upstream `git apply --check` passed. It then stopped at `STOP C/H mirrors`: `stage_pair.py` correctly found 16 `adln_*.[ch]` files under `gpu-n150/memory/` instead of its pinned 14 canonical source mirrors. The two extra files were the isolated Bus Master model, not production A1 source.

To preserve the immutable A1 mirror contract, `adln_busmaster_owner.c/.h` are moved to `gpu-n150/p0/`; the model runner compiles from that directory. The strict host workflow now invokes the 19-case model test before stage-pair replay. No production source mirror, patch pin, A0/A1 tree or native request was changed by this correction. Run #36 remains historical FAIL; Run #37 will verify the relocation and strict replay.
