# CHUWI MiniBook X N150 — Phase H execution journal

Date: 7 December 2026  
Target: OpenIndiana Hipster 2026.10, x86_64  
Immutable kernel: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
Expected kernel tree: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`  
Project branch: `touchpad-standalone`

## Checkpoint: exact-target source integration repaired

The current branch HEAD was read before editing: `b9afbcf0a0381ec97c7cdc152b799db92a0cb0b9`, tree `dadeff26e7aea9e92e4661ccc3516478b0189194`. No other branch was modified. No GitHub write or production workflow dispatch has been performed yet.

The three supplied project ZIPs were verified against the SHA-256 values in the Team Lead directive and all passed ZIP integrity checks. The upstream target was obtained from the successful GitHub Actions exact-source export; its clean Git checkout independently reported the expected commit and tree above. No full upstream source archive was requested from the owner.

### Patch failure analysis and corrected patch sources

The previous production runs `47809489339` and `47811158467` stopped at patch 0001 before the kernel build. The current bootstrap series was not applicable to the immutable target as published.

Six effective patches were regenerated and retained as exact-target replacements:

- **0001**: rebuilt against actual `i2cnex.h` / `i2cnex.c` preimages. The old diff had stale context, an incorrect hunk line count, and a whitespace mismatch. This is a structural diff correction, not a line-number-only edit.
- **0005**: rebuilt against the intermediate Makefile state after 0001–0004; the original continuation context differed in tabs versus spaces.
- **0008**: reconciled against the 0007 ACPI firmware-child state; clarified the controller-scoped duplicate endpoint contract and corrected the conflicting context.
- **0009**: regenerated against the actual 0008 intermediate state, including the exact target comment context.
- **0015**: reconstructed from the canonical production `driver/` overlay. The previously published 35,260-byte patch was incomplete and did not match the SHA in its earlier manifest. The new patch does not claim that historical SHA.
- **0017**: regenerated as the exact delta from the reconstructed pre-0017 state to the final canonical `tp_iichid.c` overlay; the earlier diff omitted trailing source content.

The six replacement patches are in `patches/exact-target-patch-overrides.zip`, SHA-256:
`6a6f5b8d6c9c603a6430169dfcb7a0247fa559e75f9f36ac07e8fb419eb1e51b`.

The full effective patch order and individual patch SHA-256 values are recorded in:
- `patches/SHA256SUMS-PRODUCTION-OVERRIDES.txt`
- `patches/SHA256SUMS-0014-0017.txt`
- `patches/SHA256SUMS-PATCH-SERIES-0001-0017.txt`

The original bootstrap archive and its internal manifest remain unchanged as provenance.

### Reproducible exact-target replay

A new clean worktree was created from the pristine exact target. Patches 0001 through 0017 were then applied sequentially. Every patch passed:
1. `git apply --check`
2. `git apply`
3. `git diff --check`

Resulting integrated source tree SHA-1:
`ebb194043a8515df4076087eaf9e04e7e596b5af`.

Verification after integration:
- 18 of 18 production kernel overlay files are byte-for-byte identical to the canonical driver overlay.
- `TP_IICHID_OBJS` resolves to the full expected nine-object list.
- `tp_iichid:mouse` DACF post-attach and pre-detach rules each occur exactly once.
- Intel LPSS I²C3 configuration matches the inventoried PCI identity `8086:54EB` (`00:15.3` is the recorded candidate BDF).
- `git diff --check` passes.

Local source checks:
- `check-source-blockers.py`: PASS.
- revised `prepare-patches.py`: PASS for the preserved bootstrap archive, ZIP integrity, six overrides and complete 17-patch SHA manifest.
- production build script shell syntax check: PASS.
- object-list verifier: PASS (9 objects).

### Production build preparation

The production workflow retains concurrency group `touchpad-standalone-openindiana` with `cancel-in-progress: false`, so overlapping builds are not cancelled or started concurrently.

Run #10 evidence showed the OpenIndiana runner lacked the architecture-qualified Perl 5.22 executable paths used by illumos `Makefile.perl` (`.../bin/i386/perl` and `.../bin/amd64/perl`). The workflow preparation now checks the installed Perl 5.22 runtime and xsubpp files, then creates the missing architecture-qualified interpreter symlinks to the installed Perl 5.22 executable. The build remains pinned to the target kernel and still uses the normal illumos `nightly` build.

The production verifier was corrected to parse Makefile continuation lines correctly (all nine objects, not just the first three), fail closed on a non-zero `nightly` exit status, inspect ELF class/machine/type/Solaris OSABI, and parse CTF headers and type data using `ctfdump`.

## Acceptance state

| Criterion | State |
|---|---|
| Exact target commit/tree verified | PASS |
| Sequential 17-patch application on a clean exact-target worktree | PASS |
| Kernel overlay equality (18/18) | PASS |
| Makefile object list (9/9) | PASS |
| DACF rule uniqueness | PASS |
| OpenIndiana production kernel build | NOT RUN |
| Production module artifacts | NOT BUILT |
| ELF/CTF/dependency/alias verification | NOT RUN |
| Installable package | NOT BUILT |
| Physical laptop install / module load / I²C transactions | NOT RUN — requires owner authorization |

This checkpoint is not a claim that the touchpad driver is built, installable, or physically working. The next acceptance evidence must come from the single production OpenIndiana Actions run against the exact target. Any physical hardware verification remains separate and requires explicit owner authorization.


## 2026-12-08 — Authoritative 0015 V3 recovery

- Prompt V3 outer archive SHA-256: `da46ac44dbf2a764f1449d4c8f424519adc2094f015085b16329773406659ec1`; ZIP integrity PASS.
- Authoritative patch 0015: 101,689 bytes, SHA-256 `55d3eab7ce7f66deb57fd1fc93f0a5cad240f8097a5ce4d58dba4015fea0be09`; exact byte match to the appendix payload.
- Patch 0015 applied successfully on the exact post-0014 preimage. 0016 and corrected 0017 then applied sequentially. A full fresh replay of 0001–0017 on exact illumos commit/tree passed `git apply --check`, `git apply`, and `git diff --check` for each patch.
- Integrated tree SHA: `df400afd5b2eaf208c3a6bfb6eb9020113c0d438`. Kernel overlay equality 18/18; expected kernel object list 9/9; DACF post/pre attach rules each occur once.
- Supersedes the previous reconstructed-0015 replay tree `ebb194043a8515df4076087eaf9e04e7e596b5af`. Do not use the reconstructed patch digest `28ba4f8b...`; use `55d3eab7...`.
- Production build, module artifacts, ELF/CTF/dependency verification, installable package, and physical hardware test remain NOT RUN.

### Updated acceptance state

| Criterion | State |
|---|---|
| Exact target commit/tree verified | PASS |
| Original authoritative patch 0015 hash and bytes verified | PASS |
| Sequential 17-patch application on a clean exact-target worktree | PASS |
| Kernel overlay equality | PASS (18/18) |
| Makefile object list | PASS (9/9) |
| DACF rule uniqueness | PASS |
| OpenIndiana production kernel build | NOT RUN |
| Production module artifacts | NOT OBTAINED |
| ELF/CTF/dependency/alias verification | NOT RUN |
| Installable package | NOT BUILT |
| Physical laptop install / module load / I²C transactions | NOT RUN |


## 2026-12-08 — Production execution hardening before publication

- Recovery ZIP SHA-256 verified; all 70 files listed in its root manifest matched. The ZIP integrity test passed.
- Full authoritative patch 0015 SHA-256 verified as `55d3eab7ce7f66deb57fd1fc93f0a5cad240f8097a5ce4d58dba4015fea0be09` (101,689 bytes).
- Locally reran `prepare-patches.py`: bootstrap archive, all 13 bootstrap patch hashes, six exact-target override hashes, and the complete effective 17-patch manifest passed. `check-source-blockers.py` also passed.
- Production patch overrides are being published as direct text patch files; the workflow no longer depends on a nested override ZIP or a Base64-encoded full-project payload.
- Hardened `run-production-build.ksh`: it now records the full-nightly result but continues to inspect all three required target modules even if unrelated nightly phases fail. It packages only if `i2cnex`, `intel_lpss_i2c`, and `tp_iichid` all exist and each passes ELF64/AMD64/ET_REL/Solaris-OSABI, CTF, symbol and dependency verification. A failed/missing module still fails the workflow and leaves logs for diagnosis.
- Hardened the installer to run package verification before writes and to invoke rollback on any nonzero exit, not only signals.
- These are workflow/package safety changes only. Production build and hardware test remain NOT RUN at journal time.


## 2026-12-08 — Direct-file publication format

This entry supersedes earlier packaging notes that described `exact-target-patch-overrides.zip` as a production prerequisite. The effective six exact-target overrides are committed as direct text files under `patches/`; `prepare-patches.py` verifies them using `SHA256SUMS-PRODUCTION-OVERRIDES.txt` and the complete 17-patch manifest. The workflow no longer restores a nested source-update archive. This keeps source changes reviewable and removes the large Base64 packaging loop from the production path.

## 8 December 2026 — serialized production workflow trigger

The Phase H publication commit is `9790931e9d4a8c2ef910612f8793fbceb8dd9c34`. It publishes the authoritative 17-patch source set, including full patch 0015 (SHA-256 `55d3eab7ce7f66deb57fd1fc93f0a5cad240f8097a5ce4d58dba4015fea0be09`), exact-target replay evidence, the source/overlay updates, and production build/package hardening. The replay evidence reports integrated target tree `df400afd5b2eaf208c3a6bfb6eb9020113c0d438`; this is integration evidence, not a production build result.

The Git data ref update did not expose a corresponding Actions run in the workflow-run listing. This journal-only commit uses the repository Contents API on a path matched by the production workflow's push filter to ensure the validated source set receives its single serialized production build. No second workflow is dispatched manually, and the workflow concurrency group remains non-cancelling.

Production build status at publication: NOT RUN. Production modules, ELF/CTF/dependencies, install package, and physical hardware operation remain unverified until the Actions artifact is inspected. Physical hardware test remains NOT RUN.

## 8 December 2026 — Production Build #5 Perl preflight failure and correction

Production Build #5: run `47905787773`, commit `d55ca78ae249a857b322de70780cff8f78dcea4c`. The host regression and patch-bundle preparation passed. The OpenIndiana 202610 VM started and package installation completed, but the VM `prepare` block stopped at `test -x /usr/perl5/5.22/bin/perl`. No `run-production-build.ksh` execution, exact-target patch application, or kernel module compilation occurred in this run. No build artifact was uploaded.

Root cause: the workflow assumed a top-level Perl executable path not guaranteed by the OpenIndiana IPS package layout. The illumos source expects architecture-qualified helper paths under `/usr/perl5/5.22/bin/{i386,amd64}/perl`; prior Run #10 evidence showed missing architecture-qualified helpers can cause unrelated Perl XS subtargets to fail while at least the LPSS module still independently built and passed ELF verification. The production preparation must discover the actual installed Perl using IPS contents/mediator and must not abort before target kernel modules are independently built and checked.

Correction published in commit `ce0fb597fb081c80b93c02c61d92238c7eceab88`: remove the invalid hard assertion on `/usr/perl5/5.22/bin/perl`; record IPS package contents and Perl mediator diagnostics; select an executable Perl 5.22 path from package contents or the mediated `/usr/bin/perl`; create architecture-qualified helpers only when a valid 5.22 binary is available; and treat missing Perl helper paths as a diagnostic rather than a preflight blocker. The build script continues to validate required kernel modules independently of the global nightly return code.

Production Build #6: run `47908191709`, commit `ce0fb597fb081c80b93c02c61d92238c7eceab88`, was triggered by this correction. Status at journal entry: IN_PROGRESS. No production module or package result is claimed yet.

## 8 December 2026 — Production Build #7 failure analysis and corrective change set

- Production Build #7: run `47911534668`, workflow `444050016`, commit `8fd6a36357203a8ead0e82f9f628042765be13e8`; conclusion `failure`. The complete workflow-run listing was checked (19/19 rows); all seven production runs were terminal and no queued/in-progress production run remained before this correction set.
- Artifact `16105481975` was independently downloaded and inspected; ZIP integrity passed and SHA-256 was `0d9a65a9564151ede538d370e4da30f56dc5f22322439801ec457ffadc184060`.
- First confirmed driver compile blocker: `usr/src/uts/common/io/i2c/nexus/i2cnex_firmware.c:596` defined static `i2c_fw_unmaterialize()` without any callers; compiler treated `-Wunused-function` as an error under `-Werror`. The corrected patch removes only this unused wrapper. It retains `i2c_fw_unmaterialize_busy()`, all update/unregister/rollback callers, and their existing locking/lifecycle logic. A source regression test checks wrapper absence, busy-helper presence, all three legitimate call sites, and a negative control that must detect reintroduction of the wrapper.
- Second confirmed nightly blocker: Perl 5.42 build commands selected `i86pc-solaris-64int/CORE`, while the installed OpenIndiana `runtime/perl-542` package contains the native 64-bit threaded CORE at `i86pc-solaris-thread-multi-64/CORE`. The immutable target `Makefile.master` derives these paths from `PERL_VARIANT`; `Makefile.perl` consumes `PERL_ARCH64`. The corrected build environment sets `PERL_VARIANT=-thread-multi`, verifies `Config{archname}` and `CORE/EXTERN.h`, and disables only the unavailable 32-bit Perl XS subdirectories via supported `BUILDPERL32='#'`. The 64-bit Perl XS build remains enabled. No fake header or arbitrary CORE symlink is added.
- Third confirmed nightly blocker: `pkgfmt` rejected the patched `usr/src/pkg/manifests/system-i2c.p5m` because the patch-added firmware header entry left the manifest outside canonical format. The production script now runs `pkgfmt` in normalizing mode on the patched target manifest and then runs `pkgfmt -c`; it captures the before/after diff and digest. The installer package manifest is likewise normalized and checked before its checksum is generated. No pkgfmt validation is disabled.
- Exact kernel target remains immutable: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. Patch integration checks remain in place. This corrective change set is not proof of a successful production build; all three real module artifacts and ELF/CTF/dependency checks must pass in the next serialized OpenIndiana Actions run. Physical hardware testing remains `NOT_RUN`.


## 8 December 2026 — Production Build #8 failed before target compilation

- Production Build #8: run `48005301480`, workflow `444050016`, commit `8f5a62614b30541fc7833551bcef849bb3428b63`; status `completed/failure`.
- GitHub Actions steps 1–3 passed (runner setup, checkout, and source/blocker plus patch-bundle validation). Step 4, `Apply exact patch series and build native illumos modules`, failed while applying the first patch. The OpenIndiana VM checked out the pinned kernel commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`; no target C compilation started.
- Exact error: `git apply` reported `corrupt patch at .../0001-i2cnex-firmware-children.patch:846`, followed by SSH exit code 128. Artifact `16143592897` (11,408 bytes) has SHA-256 `0b9adee3777a76b99df304d719d74e6b29525fb5bcd6fdeb9846324b668accfe`.
- Root cause in the published unified diff: after deleting the unused `i2c_fw_unmaterialize()` wrapper, an unprefixed empty line remained inside the `/dev/null` added-file hunk. Unified diff lines must carry a context, addition, or deletion prefix; the stray raw blank line made the patch unparsable. The prior host preflight verified patch digests and semantic text patterns but did not parse unified diffs, so it passed this invalid file. This was an error in patch editing and validation, not a kernel/compiler failure.
- Correction: remove the stray raw blank line without changing the resulting source content; update both effective patch SHA-256 manifests. Extend `prepare-patches.py` to run `git apply --stat` on every one of the 17 effective patches on the inexpensive GitHub-hosted runner before provisioning the OpenIndiana VM. This validates unified-diff syntax before the expensive build stage; exact-target applicability is still checked in the production VM.
- No module artifacts, ELF/CTF checks, installer, or hardware test were produced by Run #8. Immutable kernel commit/tree remain unchanged. Physical hardware test remains `NOT_RUN`.


## 8 December 2026 — Production Build #9: exact-target replay passed, kernel Makefile source rules missing

- Production Build #9: run `48007142436`, workflow `444050016`, commit `e12dbb839ddb026a0bd7375df9e67a54b8aca5e1`; conclusion `failure`. Artifact `16146639950`; SHA-256 `397d8a998e950408670f3010cca2b2ab19c6bbdd467c93919363827631ad34e2`; ZIP integrity PASS.
- All 17 patches applied successfully to the immutable kernel source. Target identity PASS: commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. The patched `system-i2c.p5m` was normalized and `pkgfmt -c` passed. Perl 5.42 resolved to `i86pc-solaris-thread-multi-64` with the expected CORE header.
- Confirmed kernel build integration failure: for every object in the new `intel_lpss_i2c` and `tp_iichid` modules, `dmake` emitted `Don't know how to make target debug64/<object>.o`. The module Makefiles and object lists were discovered by the build and clean targets, but illumos `uts/intel/Makefile.rules` had no source pattern rules for the local source directories `uts/intel/intel_lpss_i2c/` and `uts/intel/tp_iichid/`. Existing Intel rules cover paths such as `uts/intel/io/pchtemp/` and do not match these sibling paths. This explains why all those objects had no compile source rule; it is a kernel build-system integration failure, not a C compiler diagnostic.
- `i2cnex` did compile/link and was installed as ELF64, AMD64, Solaris OSABI, ET_REL. Its ELF has a non-empty `.SUNW_ctf` section (size `0x1c4b`). Its verifier nevertheless failed at `/usr/bin/ctfdump -h`; the previous script did not retain stderr, so whether this is tool invocation, tool availability, or malformed CTF was not established. The next run preserves both `ctfdump` stderr streams and copies built module binaries into the artifact; CTF validation remains mandatory.
- Corrective change set adds patch `0018-intel-kernel-source-build-rules.patch` with explicit C compile and CTF-convert rules for both driver source directories. The build script applies it after patches 0001–0017. Host preflight now syntax-checks all 18 effective patches before provisioning the VM. The regression checker asserts both source rules and their CTF steps. The build verifier also saves the raw module files and detailed `ctfdump` stderr without weakening acceptance criteria.
- No `intel_lpss_i2c` or `tp_iichid` kernel object was produced in Run #9; no production installer or physical hardware test exists. Kernel commit/tree remain immutable, automation remains disabled, and only `touchpad-standalone` is being modified.


## 8 December 2026 — Production Build #10 stopped by regression-test count error

- Production Build #10: run `48017396373`, workflow `444050016`, commit `b5b73349a9d990ad74477b0047cef0012156b432`; conclusion `failure`. Runner setup and checkout passed; host validation step failed before patch preparation or OpenIndiana VM provisioning. No kernel compilation occurred.
- Exact failure: `check-source-blockers.py:79` asserted that patch 0018 contains exactly two `$(CTFCONVERT_O)` lines, but the patch deliberately includes one existing `vmm` rule as unchanged hunk context plus the two new CTF conversion recipes. The actual count is three. The analogous `$(COMPILE.c)` count is also three.
- Root cause: the newly added regression test counted unchanged context lines in the unified diff as if they were only newly added rules. This is a test expectation error, not a driver source or kernel build failure.
- Correction: assert three occurrences for each make recipe (one existing vmm context line plus two new driver-directory rules). The patch still introduces exactly one LPSS source rule and exactly one touchpad source rule; both include normal compile and CTF-convert recipes. The kernel commit/tree remain immutable. No build artifacts or installer were produced. Physical hardware test remains `NOT_RUN`.


## 8 December 2026 — Production Build #11: patch 0018 exact-target hunk repair

- Production Build #11: run `48017703159`, commit `b1f44e9885791f9cc1e5ac92f64e5e02e7b89e09`; conclusion `failure`. The OpenIndiana VM verified the exact target and applied patches 0001–0017, including authoritative patch 0015 with SHA-256 `55d3eab7ce7f66deb57fd1fc93f0a5cad240f8097a5ce4d58dba4015fea0be09`.
- Failure occurred at `0018-intel-kernel-source-build-rules.patch`: `git apply` rejected the `usr/src/uts/intel/Makefile.rules:283` hunk. No kernel compilation began in Run #11.
- Reconstructed 0018 as a real diff against the exact post-0017 target preimage. It adds one C compile + CTF-convert implicit rule for `intel_lpss_i2c/*.c` and one for `tp_iichid/*.c`. New patch SHA-256: `0c93bcd7c78aac7a25216c35594c328c68204772cc7317a7d812745c1246b6eb`. The regenerated patch passes `git apply --check` and applies cleanly after the exact 17-patch series.
- Replayed patches 0001–0018 locally on the immutable target commit/tree. Integrated target tree SHA: `cf0c9f8d4d523e990f86c14015f983c83c6a29a8`. All 18 kernel overlay files match; all nine `TP_IICHID_OBJS` entries are present; DACF attach/detach entries are unique; `git diff --check` passes.
- Run #9 logs also identified the separate CTF verifier path bug. The target-built tool exists at `usr/src/tools/proto/root_i386-nd/opt/onbld/bin/i386/ctfdump`; the build script incorrectly called `/usr/bin/ctfdump`. The production script now resolves and records the target-built tool. The package verifier uses the tool when available, while on-device verification still checks the `.SUNW_ctf` section without requiring build tools.
- No post-fix production build has run yet. The next single commit is expected to trigger one serialized Run #12. Physical laptop operations and hardware acceptance remain `NOT RUN`.


## 8 December 2026 — Production Build #12 native compiler diagnosis

- Run #12 (48024795135) on commit a43de7438e2c9b6c6ad204627618e2a43cc2f8e0: exact illumos commit/tree and all 18 patches passed. i2cnex compiled and passed ELF/CTF verification; intel_lpss_i2c and tp_iichid did not.
- Native compiler errors: tp_hid_field.c lacked the kernel NULL header; tp_iichid cb_ops.cb_chpoll used nodev instead of typed nochpoll; three LPSS helper files included userspace stddef.h under -nostdinc; lpss_probe_read32 returned boolean_t where its callback expects bool; and DW_I2C_TRANSFER_MAX / DW_I2C_FIFO_MAX were undefined.
- Added a fail-closed exact-target compatibility pass. It verifies the immutable source commit/tree, applies single-occurrence replacements, logs each edit, and keeps canonical tp_iichid source files byte-identical with their post-patch kernel copies.
- Raw transfer bound comes from I2C_RAW_REQ_MAX. DesignWare component-parameter FIFO bound is 256 entries (8-bit depth encoding plus one). Only the local LPSS probe callback type changes; the public I2C and firmware APIs and pinned kernel are not changed.
- Run #12 did not produce both required driver modules or an installer. Module load and physical touchpad acceptance remain NOT_RUN.


## 8 December 2026 — Run #13 preflight regression and correction

- Run #13 (48037959421) did not enter the OpenIndiana VM. Its host preflight stopped at Python parsing of check-source-blockers.py, caused by a malformed test-regression insertion in commit bfcffd51. No illumos source was checked out and no driver build was started.
- Simplified the new assertions to direct source checks and retained the original regression checks. This is a test-script correction only; no driver or kernel source was changed in this correction.
- The compile compatibility changes from the preceding commit remain in place. A fresh serialized production run is required to exercise them.


## 8 December 2026 — Run #14 preflight checker repair

- Run #14 (48038156529), commit f50ff869c6fbfd4826e210c02e09e93bc2092701, failed before the OpenIndiana VM started. The previous attempt to repair check-source-blockers.py left a duplicated trailing fragment and Python reported `SyntaxError: unmatched ')'` at line 93.
- Replaced the checker in full with a clean, standalone implementation. The replacement preserves the existing queue-function, object-list, DACF, firmware lifecycle, and Makefile rule checks, and adds direct checks for the kernel NULL include, cb_chpoll callback, and exact-target compile-fix hook.
- The clean checker was parsed with Python 3 locally before publication. No kernel source, pinned commit/tree, or driver implementation changed in this checker-only commit.
- Production build has not yet been re-entered after these fixes. A new serialized run is required; no parallel run is allowed.


## 8 December 2026 — Production Build #15 stopped in compatibility-helper preflight

- Production Build #15 (run 48038570456, commit a574d9a9bda897e3d3458b7eda13eb427f57ab63) completed in approximately 6 minutes 32 seconds. Exact target checkout and all 18 patch applications passed; host validation passed.
- It stopped before the native nightly build. The compatibility helper expected to add the sys/null.h include to tp_hid_field.c, but the canonical overlay already contained that header; the helper reported that its expected stdint anchor was absent. The canonical tp_iichid.c overlay also already had the corrected nochpoll callback, while only the target copy created by patch 0015 still needed the change.
- Builds #13 and #14 had previously stopped in host preflight because of two malformed intermediate versions of check-source-blockers.py; neither entered the OpenIndiana VM.
- Reworked the compatibility helper to distinguish already-correct source from the exact pre-fix source produced by the patch chain. Correct files now pass as no-ops; only known old forms are modified; unexpected or partial states still fail closed.
- Extended the source regression checker to assert that both already-correct and pre-fix helper paths are present. The compile helper continues to verify the immutable kernel commit and tree before making any change.
- No C compiler was invoked in Run #15; no intel_lpss_i2c or tp_iichid module or installer was produced. Target kernel commit/tree and other branches remain unchanged. Production Build #16 is triggered by one commit only; no manual duplicate dispatch is issued. Physical hardware testing remains NOT_RUN.


## 8 December 2026 — Production Build #16 host-check assertion mismatch

- Production Build #16 (run 48042152829, commit 9be2b6a23bd6b25435bcc4ebc4fafd591b84d3aa) stopped in the GitHub-hosted source-check step before the OpenIndiana VM was provisioned.
- The source regression checker expected the helper to contain a positive comparison for ten nodev callbacks. The helper correctly uses the negative guard (reject unless the old state has exactly ten nodev entries), so the checker assertion itself was wrong. No patch application or kernel compile occurred.
- Corrected the checker to assert the actual fail-closed condition. The idempotent helper logic from the same commit is unchanged. This failure does not invalidate the helper's runtime fix, but the next run is required to exercise it against the immutable source tree.
- The target kernel commit/tree and all driver/API sources remain unchanged. No module or installer artifact was produced. Physical hardware testing remains NOT_RUN.




## 8 December 2026 — Production Build #17: STREAMS linker contract diagnosis

- Run #17 (\`48042308630\`, commit \`a26b23875bdceb2fac6c29c6ddf4c0380fe8bdcb\`) passed host preflight, checked out the immutable illumos commit/tree, applied all 18 patches, and ran the exact-target compatibility helper.
- The complete nightly compiled all nine \`tp_iichid\` objects and ran \`ctfconvert\` on them. The final module link then failed under \`-z defs\` because the module's strict \`ddi.mapfile\` + \`i2c.mapfile\` whitelist does not describe the legacy STREAMS entry points used by its console publisher (\`WR\`, \`putnext\`, \`qprocson\`, \`qprocsoff\`, \`flushq\`) or several kernel interfaces. The linker listed 13 unresolved symbols. This is a module-link contract mismatch, not a C compilation failure.
- Independently verified from the pinned illumos source that the existing \`ecpp\` STREAMS driver uses the normal UTS module link path and does not include \`Makefile.mapfile\`. The tp_iichid Makefile had opted into the strict DDI/I2C mapfile template, which is not sufficient for the STREAMS publisher.
- The run verified \`i2cnex\` and \`intel_lpss_i2c\` as ELF64/AMD64/Solaris ET_REL modules with non-empty CTF data. \`tp_iichid\` was not linked; no installer package was produced.
- Corrective change: remove the incomplete strict DDI/I2C mapfile template from the STREAMS module Makefile while retaining its explicit \`-N drv/i2cnex\` dependency; convert private \`taskq_*\` calls to exported DDI taskq creation/dispatch/destruction, rely on the already existing \`ti_poll_active\` condition-variable drain before destruction, use \`ddi_get_time()\` for Firm_event timestamps, and replace overlapping \`memmove\` with kernel \`bcopy\`.
- The target illumos commit/tree, I2C client API, firmware API, and unrelated branches remain unchanged. The next single production run is triggered by one commit; no duplicate workflow dispatch is issued. Driver acceptance still requires all three modules, ELF/CTF/dependency checks, and a clean installable package. Physical laptop testing remains \`NOT_RUN\`.




## 8 December 2026 — Production Build #18 stopped on overlay/target Makefile parity

- Run #18 (48054505075, commit 5ef915a52e31aa91a48594101075fb1f5ab1fcac) completed after 6m41s. All 18 patches applied and the exact-target compatibility helper completed 33 edits/checks successfully.
- It stopped before nightly because the script compares every canonical overlay file byte-for-byte against the patched target copy. The compatibility helper correctly removed the strict \`MAPFILES += ddi i2c\` and \`Makefile.mapfile\` lines from the target Makefile, but the canonical overlay had a four-line explanatory comment at that exact position. The linker configuration itself was not rejected; the parity guard detected this textual difference.
- Corrective change: remove only the explanatory comment from the canonical overlay. Both copies retain the ordinary \`intel/Makefile.targ\` include and explicit \`-N drv/i2cnex\` module dependency; neither opts into the incomplete strict DDI/I2C mapfile list. Extend the host checker to verify this canonical form.
- Pinned illumos header verification confirmed \`ddi_taskq_create\`, \`ddi_taskq_dispatch\`, \`ddi_taskq_destroy\`, and \`ddi_get_time\` declarations in the exact target's \`sys/sunddi.h\`. The updated source uses these DDI declarations, and the taskq completion condition remains guarded by the instance mutex/CV.
- Run #18 did not invoke the C compiler. No new module or installer was produced by this run. The two modules verified in #17 remain the last successful driver artifacts. Target kernel commit/tree and other branches are unchanged. Physical hardware testing remains \`NOT_RUN\`.

## 9 December 2026 — PATCH 0020 byte-exact correction prepared

- Re-read GitHub branch `touchpad-standalone` before changes: HEAD `7331cb1c67f556dfc8e6670aef93d3830c74b1c6`, tree `72feece7bfc7bc75f962646399583d672d5d7db9`; both matched the handoff.
- Re-fetched PATCH 0020 and the `usr/src/uts/common/sys/Makefile` from immutable illumos commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`. The current GitHub patch had one TAB after `ioctl.h`; the target has two. The handoff candidate is the byte-corrected version.
- Final PATCH 0020 SHA-256: `75126b9cd8d9956811552fd36a20b600d2dc9d17de0a3f7853946bea28976d5b`. The canonical manifest's single PATCH 0020 record is updated to this digest; the remaining 20 patch digests and their origins/order are retained.
- Corrected the firmware descriptor contract test: it now compares the complete PATCH 0020 byte stream, pins all diff paths and hunk counts, checks all five target context lines, tabs, continuation bytes, LF endings and final newline, ties the digest to the manifest, and has negative controls for independent whitespace/framing mutations.
- Focused fixture built with the exact five target Makefile lines: corrected `git apply --check`, actual apply and `git diff --check` passed. The old Build #29 patch is rejected by the same strict check. This fixture result is not a full illumos replay.
- No target kernel files, branch outside `touchpad-standalone`, Wi-Fi/AX101 project, ROTFB, or laptop were modified. Exact 21-patch replay, all three modules, full nightly/protocmp, fresh installer, and physical input remain separate acceptance gates.



## 10 December 2026 — Build #30 post-install attach-order root cause and PATCH 0023

- The owner's FULL post-install diagnostic report confirms the immutable kernel identity and installed Build #30 package, but no successful `intel_lpss_i2c` attach, no `i2cnex` child under PCI `8086:54EB`, and no loaded `tp_iichid`. The kernel log repeatedly reports `attach stage=DesignWare component probe failed` for `\\_SB.PC00.I2C3`.
- Disassembly of the exact installed Build #30 `intel_lpss_i2c` module showed the attach call order was `lpss_probe_component()` followed by `lpss_init_private_block()`. The former reads DesignWare component registers; the latter performs LPSS private capability detection, function reset deassertion, and BAR remapping.
- Cross-checking the Intel LPSS initialization model showed the private-block initialization is a prerequisite to accessing the DesignWare sub-block. The failure was therefore not just a missing diagnostic value: the driver attempted the DesignWare probe before preparing the LPSS block.
- PATCH 0023 changes only this call order and its explanatory comment: `lpss_init_private_block()` now precedes `lpss_probe_component()`. No PCI ID, ACPI identity, HID/API contract, I²C address, target kernel commit/tree, or unrelated branch is changed. Existing PATCH 0022 runtime MMIO read diagnostics remain in place.
- A focused synthetic exact-context fixture passed `git apply --check`, apply, `git diff --check`, and an assertion of the resulting call order. Full target replay/build and physical hardware acceptance remain pending. The new attach path will perform the existing LPSS private-block MMIO reset/remap sequence; it issues no I²C scan or transaction. Hardware acceptance remains NOT_RUN.


## 10 December 2026 — Exact target source export, corrected PATCH 0023, and post-0022 fingerprints

- A parallel exact-source export landed on the same working branch; preserved it without reset/rebase/overwrite. Live branch HEAD at takeover refresh: `29278e007cb38dc760d978e6ee39d735bab185a5`, tree `a14e8a00fc33229719867208f139ac70ef21db24`. The two intervening commits add/fix only the exact-source export workflow; the latest run is the export workflow, not a production build. No queued/in-progress Actions runs were present at this check.
- Exact-source export workflow run `48414534536` (workflow `444217215`) completed SUCCESS: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/48414534536. It checked out the pinned illumos commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`, validated canonical patch bytes and applied patches 0001–0022 before exporting the exact post-0022 files.
- Artifact `16339147127`, name `chuwi-post22-exact-target-source`, outer ZIP SHA-256 `4ba6528279e3aa7940e63dd2158e653f5834a46ba6c5a03191064d0b6570fdc8`. All 11 internal exported-file SHA checks passed. The nested `post22-lpss-source.tar.gz` SHA-256 is `1a9481235a4648754069f9b407cca8ba5187357a23a125015ca493bacbd6c55e`.
- Exact exported post-0022 source fingerprints: `intel_lpss_i2c.c` = `069f3927bd4248c44359c8146966f3363459c0e2ce29b8ceeb820217595c6498`; `dw_i2c_probe.c` = `1f2055dd043e7258be8c6bf80e48b7b80a7a805e5ad813ce965e6f95464f1750`; `dw_i2c_probe.h` = `6d23edf427e5b34480c30abb8998264f47eef6c943f48f17a4df26858a83eb54`. The locally reconstructed three-file post-0022 fixture matched all three exported hashes exactly (3/3).
- On the exact exported `intel_lpss_i2c.c`, the previously published PATCH 0023 (SHA-256 `f7ec6a16ef47abd9dd074ba49a2b7a7e556788fcc04624d3c84e63d5fd762b2a`) independently reproduced the failure: `git apply --check` failed at line 864. Regenerated PATCH 0023 (SHA-256 `774d39025a7e6df16d66e606008b37525c0bb40b67d863cd8fde020191c79764`) passed `git apply --check`, actual `git apply`, and `git diff --check` on that exact source.
- The regenerated patch corrects both initial `lpss_attach()` and `lpss_reinitialize_locked()` (shared I/O recovery/DDI resume) to initialize the LPSS private block before the DesignWare component probe. The `sc_lpccaps_valid` guard remains first; no HID/API version, PCI ID, bus address, firmware constant, SMBus fallback, or synthetic DDI node was added.
- The updated host preflight applies PATCH 0023 to its reconstructed post-0022 source, checks SHA-256 fingerprints for all three exported source files, asserts the resulting call order in both functions, and confirms PATCH 0022 diagnostics survive. A local host harness passed 11/11 read-only DesignWare probe cases. The revised GitHub preflight still must pass against the current branch's canonical patch files before target production compilation.
- This successful run is an exact-source export/replay, not a kernel build. No new modules or installer were produced. No device activation, package install, module load/unload, reboot, MMIO write, I²C transaction, AML method execution or physical test occurred.
- Gates: P0 NOT PROVEN at runtime; P1 NOT PROVEN; P2 NOT PROVEN at runtime; P3 NOT PROVEN for the 23-patch production series (Build #30 passed only the older 21-patch series); P4 NOT PASSED for the Build #30 candidate (owner reported built-in touchpad nonworking).

Next step: publish one atomic patch/manifest/test/documentation commit on `touchpad-standalone`; allow one push-triggered production workflow to run. Do not separately dispatch a duplicate run or start hardware activation.


## 10 December 2026 — Build #37 runtime failure narrowed to controller-error observability

- The owner installed Production Build #37, rebooted, and supplied the full post-install report. The installed module hashes match the Build #37 artifact.
- The PCI 8086:54EB controller now has a native i2cnex controller and port beneath it. The ACPI firmware child XXXX0000 exists beneath that bus and binds to tp_iichid. Its properties include I2C address 0x2c, 400 kHz, and HID config register 0x20.
- tp_iichid reaches the first HID descriptor fetch, but the native transfer fails. The log shows only generic I2C-core status 1; attach fails before descriptor decoding, VID/PID validation, Report Descriptor access, or input-report polling.
- Code inspection identified an observability defect in tp_ihid_illumos_adapter.c: tp_ihid_i2c_result() copied i2c_error_t.i2c_error to the caller but discarded the independent i2c_error_t.i2c_ctrl field.
- The previous helper also returned zero if the error pointer was NULL or the core field was I2C_CORE_E_OK, even when i2c_client_transfer() itself returned false. PATCH 0024 passes the transfer boolean, logs both raw error domains plus phase/address/write/read lengths, and returns EIO if a failed transfer has no nonzero core error.
- The descriptor request uses the two-message repeated-START path: write 2 bytes (HID config register 0x20), then read 30 bytes at 7-bit address 0x2c. Its diagnostic phase is write-restart-read.
- PATCH 0024 adds no retry, bus scan, controller/MMIO access, GPIO access, AML evaluation, address change, extra I2C operation, or SMBus fallback.
- Host preflight now requires all five phase labels, both error fields, the false-transfer EIO fallback, and a 24-entry canonical patch series. Exact target replay and Build #38 remain separate checks. No physical success is claimed.



## 10 December 2026 — Build #38 stopped in host VM provisioning; pin runner image

- Commit `d3a71b5a97a0dfd55fc7a03c13ec917b690c61e9` published PATCH 0024 and updated canonical patch manifest to 24 entries.
- Production Build #38 (`48544288817`) passed all host-side preflight: all 24 patch hashes and unified-diff syntax, source blocker regressions, HID/ACPI descriptor contract, compiled ACPI PNP ID tests, DesignWare diagnostics and synthetic 24/24 manifest replay.
- It failed before the OpenIndiana guest was created. GitHub `ubuntu-latest` resolved to Ubuntu 26.04.1. The `vmactions/openindiana-vm@v1` host prerequisite installer could not locate `qemu-utils`, `qemu-system-x86`, or `ovmf`, including after retry. No exact-target replay, illumos compile, modules, or package were produced by Build #38.
- This is a host image/provisioning failure, not a PATCH 0024 compile or replay failure. The runner is now pinned to `ubuntu-24.04` to avoid the moving `ubuntu-latest` label; the OpenIndiana guest release, target architecture, kernel pin, toolchain packages and project dependencies remain unchanged.
- Build #39 must prove exact-target 24-patch replay, full nightly, all three modules, ELF/CTF/dependencies and package verification. Hardware acceptance remains NOT PASSED.

## 12 December 2026 — Targeted LPSS diagnostic snapshot locking race fix

- UTC timestamp: 2026-12-12T05:12:10Z.
- Repository/branch scope: Cadiocto/WhateverXe-MiniBook-X-N150, touchpad-standalone only; no branch write, commit, push, Actions dispatch or Build #40 was performed.
- Exact target remains illumos commit c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 / tree 9d4100ed5e07833d4ccabb21341749c11dbfb6ee (non-shallow Git checkout).
- Root cause A: lpss_log_api_reject() read sc_ready, sc_suspended and sc_exec_cfg diagnostic fields without a guaranteed sc_mutex hold. Root cause B: lpss_i2c_transfer() unlocked sc_mutex and then reread sc_suspended to select the rejection reason.
- Fix: added lpss_api_diag_snapshot_t and locked/unlocked snapshot helpers. The locked helper asserts MUTEX_HELD and copies only software diagnostic fields. The unlocked wrapper asserts the mutex is not already held, takes it once, copies, and unlocks. lpss_log_api_reject() now consumes only a const local snapshot and does not dereference lpss_i2c_t. Eight pre-lock rejection sites call the unlocked wrapper. The not-ready/suspended branch captures snapshot and rejection reason while already holding the mutex, then unlocks and logs from local values only. lpss_reinitialize_locked() now asserts mutex ownership; both transfer-recovery and DDI_RESUME callers hold sc_mutex.
- No MMIO reads were added to the snapshot. No I2C transaction, hardware access, ABI change, public interface change, firmware parameter change, or historical PATCH 0001–0024 change was made.
- Regression source: tests/test-lpss-locking.py, SHA-256 7dd570d98cdb9bec194ad2e84ab2f2eb2e6b5a95d2fb8b0fa758c269b8f86096. Actual production C source is inspected; static lock-discipline checks only (not a live Solaris mutex concurrency runtime test).
- Final PATCH 0025: 108806 bytes, 21 diff paths, SHA-256 5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345. It was regenerated from exact post-0024 source to final kernel source. Prior PATCH 0025 c36946180d254fe518f9f59185bb063b83179e882e7a48295a87db242f2011ee and intermediate patch 68cc572170910214df81860a2162a168227308624ee31c05186625e079e92094 were retained separately. Original input patch SHA remains 791a48fa02ddce6792895652c92a459935b8d4878cd42e9a1ed29bd8df984f84.
- Canonical manifest SHA-256: 7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c. Required count=25; SHA checks passed; 0001–0024 hashes were not modified.
- Final test commands and exit codes are recorded under evidence-locking-fix-final/*.command.txt, *.stdout, *.stderr and *.exit. Results: LPSS locking static regression 12/12; LPSS old-source negative control detected both races; source blockers 115 PASS; DesignWare probe diagnostics 20 PASS; Provider V2 contract 25 PASS; mapfile/export checks 9 PASS; i2cnex error C harness 9/9; DesignWare executor C harness 44 assertions; compatibility helper 21 assertions with SOURCE_COMPAT_MUTATIONS=0; existing ABI/limit/error negative controls all detected their mutants; all wrapper exit codes 0.
- Fresh disposable exact-target replay applied 0001–0025 sequentially: PATCHES_PASSED=25, PATCH_SERIES_COUNT=25, PATCH_SERIES_REPLAY=PASS, BASE_HEAD_UNCHANGED=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67, BASE_TREE_UNCHANGED=9d4100ed5e07833d4ccabb21341749c11dbfb6ee, SHALLOW=false. Replay log SHA-256 e5031ca293b00ee9d5614d14b4a8a7f326b4aabe4feb9cbecb1498abdd11f3fb.
- LPSS source SHA in working and fresh replay clones matches: 5d62452e6a157a4508b8475afdbf93a98e070daf367a7984019a540eab701de6.
- Provider ABI V2 and legacy ABI were not modified. The previous ABI layout and source-contract tests were rerun: sizeof legacy request=40, alignment=8 and historical offsets passed; V2 source contract passed 25/25.
- Production kernel compilation, module ELF/CTF checks, Build #40, package build, installer ZIP and physical laptop acceptance remain NOT RUN. Host tests use static inspection / host C mocks; there is no claim of live mutex concurrency or physical hardware success.
- Next stage after owner checkpoint: synchronize release workflow/docs with the canonical 25-patch series, inspect gates, then separately request/authorize publication and Build #40. No publication or CI build was performed in this checkpoint stage.


## 12 December 2026 — canonical 25-patch production workflow integration

- Release workspace began from the verified LPSS-locking Recovery Checkpoint; the checkpoint ZIP was not modified.
- Live branch audit before edits: `touchpad-standalone` HEAD `b0b4b673e76bea832f2835e31624ec3af85a780`, tree `4b984daa3a89ec5d7368d4aee421cec35cc7a29e`; no commits beyond that baseline and no active production runs. Workflow 444050016 still labelled and tested the 24-patch series.
- Canonical PATCH 0025 SHA-256 is `5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345`; 25-entry manifest SHA-256 is `7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c`. Target commit/tree remain pinned and unchanged.
- Added `tests/run-host-preflight.py` as the workflow entry point. It expands/verifies bootstrap patches, clones a full non-shallow illumos Git checkout, checks commit/tree, replays 0001–0025 sequentially and runs all saved host regression suites with per-command stdout/stderr/exit-code files. It includes the LPSS pre-fix negative-control fixture and checks the compatibility helper reports zero source mutations.
- Replaced the old 24-patch host workflow step with a complete 25-patch host preflight before OpenIndiana VM provisioning. Artifact upload remains `if: always()` so host/guest logs survive failure. OpenIndiana guest is configured to consume the same tested exact-target checkout instead of cloning/replaying a second source tree.
- Production build script checks exact commit/tree, 25 replay records and read-only source compatibility. It preserves full nightly status and logs; nightly failure remains fatal after collecting diagnostics. Package script creates a driver ZIP with exact kernel identity, source commit, run ID, workflow ID, patch/manifest hashes, module SHA-256 and a Russian install/rollback guide.
- Package verification checks all package SHA values, kernel identity, ELF class/machine/type/OSABI, `.SUNW_ctf`, symbols/dependencies and the `i2c_client_transfer_tagged` defined-global provider / undefined import consumer pair. Package is explicitly a driver offline ZIP, not a full IPS repository. Installer does not load modules or perform I2C/MMIO/GPIO operations.
- Documentation synchronized for patch count 25, Provider ABI V2, legacy ABI 40-byte layout, 256/4096 limits, `i2c_core` / `i2c_ctrl` handling, LPSS locking snapshot, exact replay and Build #39 root cause.
- No commit, push or Actions dispatch has been performed by this journal entry. Build #40 is allowed only after local preflight and release diff review; the push-triggered workflow must be the only production run. Physical acceptance remains UNVERIFIED.


## 12 December 2026 — final host-preflight and production shell fail-closed gate

- Revalidated the live GitHub branch before release integration:
  `touchpad-standalone` remained at HEAD
  `b0b4b673e76bea832f2835e31624ec3af85a780`, tree
  `4b984daa3a89ec5d7368d4aee421cec35cc7a29e`; no commits beyond that base and
  no active production workflow runs were present. No GitHub writes or workflow
  dispatches have occurred at this journal point.
- Canonical PATCH 0025 remains unchanged at SHA-256
  `5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345`;
  manifest SHA-256 remains
  `7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c`.
- Added `tests/test-production-build-failclosed.py` and integrated it into
  `tests/run-host-preflight.py`. The test confirms global `set -eu`, a single
  bounded `set +e` for nightly status capture, immediate `set -e` restoration,
  persisted nightly status, both PASS/FAIL status branches, fatal nonzero nightly
  acceptance, and module/package checks under errexit. A negative-control
  mutation removing the restoration is detected. Command:
  `python3 touchpad-production/tests/test-production-build-failclosed.py
  --production-root touchpad-production` — exit 0,
  `PRODUCTION_BUILD_FAIL_CLOSED=PASS` (10 checks including the negative control).
- Full local pre-publication host preflight was repeated on a fresh clean
  non-shallow clone of the exact target. Result: `HOST_PREFLIGHT=PASS`,
  `PATCH_SERIES_COUNT=25`, `PATCH_SERIES_REPLAY=PASS`, 20 recorded commands,
  0 failed commands. The logs include independent stdout, stderr, command and
  exit-code files. Exact target commit/tree remain unchanged.
- The 20-command gate set includes LPSS locking (12/12) and old-source negative
  control; source blockers (115); firmware and ACPI contracts; DesignWare probe
  diagnostics (20); Provider ABI V2 (25); mapfile/export (9); ABI/error C
  harnesses (9); DesignWare executor/planner C harness (44); three negative
  controls; 25-entry manifest helper; read-only compatibility helper (21,
  zero mutations); production shell fail-closed (10); target diff check and
  status capture. This is host evidence, not OpenIndiana nightly evidence.
- The production workflow has been updated in the release candidate to run the
  complete host preflight before OpenIndiana `202610-build` guest provisioning,
  then consume the same replayed checkout. Artifact upload uses `if: always()`.
  The guest build script preserves nightly exit status, captures diagnostics,
  requires all three ELF/CTF modules and tagged API provider/consumer symbols,
  and builds/verifies the driver offline ZIP.
- Release documentation now records the 25-patch SHA, Provider ABI V2 and
  unchanged legacy ABI, 256/4096 limits, `i2c_error`/`i2c_ctrl` propagation,
  LPSS snapshot locking, and the fail-closed production shell test.
- No commit, push, manual workflow dispatch, Build #40, physical module load,
  or hardware I2C/MMIO/GPIO operation has been performed. P3 remains NOT RUN;
  P4 remains UNVERIFIED.


## 12 December 2026 — dynamic production fail-closed control and expanded host gates

- Recovery source was taken from the LPSS-locking checkpoint with the
  expected SHA-256. A separate recovery snapshot was created before further
  edits: `CHUWI-PRODUCTION-RECOVERY-SNAPSHOT-20261212.zip`, SHA-256
  `354f45217f35cb8c557b26142a7e9265ed7a5777996b3d42ee568637c56816bd`. It
  contains the release overlay, existing host-preflight logs, the LPSS
  checkpoint and a file SHA-256 inventory.
- Inspection found that the previous `test-production-build-failclosed.py`
  was a static text matcher, not a controlled scenario runner. It was replaced
  with a dynamic shell harness and shared helper
  `build/production-acceptance.ksh`. The production runner sources the helper,
  calls `production_capture_nightly()` (capture `$?` then immediately restore
  `set -e`), and invokes the same final nightly acceptance gate exercised by
  the test.
- Dynamic shell results: success control exit 0; nightly exit 27 -> exit 1;
  packaging exit 31 -> exit 31; module verification failure -> exit 1; ZIP
  re-extraction failure exit 33 -> exit 33. All four failure scenarios are
  rejected. Per-case command, stdout, stderr and exit-code evidence is saved
  under `evidence/failclosed-dynamic/` and in host preflight logs.
- Added `tests/test-production-workflow-contract.py` and expanded
  `tests/run-host-preflight.py` with workflow contract, YAML syntax, in-memory
  Python syntax, shell/package script syntax and required-file gates.
- Full host preflight was run on a new disposable clone of the exact full
  illumos target, reusing a complete local object store. Result:
  `HOST_PREFLIGHT=PASS`, `PATCH_SERIES_COUNT=25`,
  `PATCH_SERIES_REPLAY=PASS`, `TEST_COMMANDS=25`,
  `FAILED_COMMANDS=0`. Target HEAD/tree remained the pinned values; the final
  target diff check passed. All individual command logs and exit-code files
  are saved under `local-preflight-build40-pass2-logs/`.
- Host regression totals remain the asserted historical counts: LPSS
  locking 12/12; source blockers 115; DesignWare probe diagnostics 20;
  Provider ABI V2 25/25; mapfile/export 9/9; i2cnex error C harness 9/9;
  DesignWare executor C harness 44 assertions; negative controls detected;
  compatibility helper source mutations 0. Dynamic fail-closed test has five
  scenarios (one success control plus four failures).
- Production shell syntax, Python source syntax, workflow YAML parsing and
  package script syntax all passed the new gates. No PATCH 0025, Provider ABI
  V2, pinned kernel or historical PATCH 0001–0024 content was changed.
- The release workspace itself is an overlay rather than a Git clone (no root
  `.git` metadata); the local attempt to clone the application repository
  failed because the execution host could not resolve `github.com`. GitHub
  API reads still work through the connected integration. Consequently no
  release commit/push or Build #40 has been performed in this workspace. The
  GitHub `touchpad-standalone` branch must be rechecked immediately before any
  write; live remote was last confirmed unchanged at HEAD
  `b0b4b673e76bea832f2835e31624ec3af85a780`, tree
  `4b984daa3a89ec5d7368d4aee421cec35cc7a29e`.
- No manual workflow dispatch, production build, physical module load, or
  physical I2C/MMIO/GPIO access was performed. P3 remains NOT RUN; P4 remains
  UNVERIFIED.

## 2026-12-12 — release publication handoff blocker

The current release candidate is preserved in a recovery snapshot. The final host preflight still records 25 commands and zero failures; PATCH 0025 and the 25-entry manifest retain their verified SHA-256 values (5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345 / 7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c). The dynamic fail-closed shell harness is in the current release workspace and runs five controlled scenarios (success, nightly failure, packaging failure, module verification failure and ZIP re-extraction failure).

Before publication, the live GitHub branch was reread and remains at b0b4b673e76bea832f2835e31624ec3af85a780 / 4b984daa3a89ec5d7368d4aee421cec35cc7a29e. It still lacks PATCH 0025 and the new fail-closed helper/tests; the published workflow still names 24 patches. Production workflow 444050016 has 39 completed production runs, latest #39 (48544731559), no active runs, and no Build #40.

The release workspace itself is an overlay without a repository .git directory. A local application-repository clone was attempted and failed at name resolution (see CHUWI-PRODUCTION-GIT-CLONE.stderr). The connected GitHub write integration requires file contents as direct arguments and has no supported operation to sync arbitrary files from the local container. The previously emitted candidate JSON payload is stale with respect to the final dynamic fail-closed harness. Therefore no commit/ref update was made and the stale payload was not published. Recovery is preserved; P0/P1/P2 local gates pass, P3 is not started, P4 remains UNVERIFIED.


## 12 December 2026 — release Git tree transfer preparation (append-only)

The release workspace remains a source overlay rather than a driver-repository
Git clone. To avoid a blind/incorrect publication, the entire current source
set was captured as a checksummed transfer manifest. A live API audit confirmed
that `touchpad-standalone` remained at the pre-release HEAD/tree and that no
production workflow run was active. The GitHub Git Data tree API accepted the
candidate source overlay; the resulting tree was verified against every
changed local Git blob SHA. The generated `patches/bootstrap/extracted/`
output is build-generated and must not be committed because
`prepare-patches.py` recreates it from immutable bootstrap parts.

This entry records tree preparation only. A Git commit/ref update and Build
#40 must be separately recorded after their actual terminal results; no run
ID, commit SHA, module result, installer result, or physical acceptance is
inferred here.

## Build #40 recovery — Git ownership boundary (2026-12-12)

- Production Build #40: run `48950097948`, commit `a6bde5657b91f10a3a0ef8880a79fdbd0cf74bb2`, workflow `444050016`, event `push`, conclusion `failure`.
- Host preflight and all 25-patch exact-target checks passed. OpenIndiana VM startup and package preparation succeeded.
- First guest failure: `fatal: detected dubious ownership in repository at '$GITHUB_WORKSPACE/touchpad-production-preflight/illumos-gate'`, before nightly began. The shared sshfs-mounted checkout was created by the Ubuntu runner and accessed under the guest UID.
- Fix: after verifying `$TARGET/.git` and before any `git -C "$TARGET"`, record guest UID/groups and numeric ownership of target and .git; add only the exact absolute `$TARGET` to global `safe.directory` if absent; verify the exact entry and reject wildcard; then persist HEAD/tree/shallow/status and run diff check.
- Regression: `tests/test-git-safe-directory.py` creates two disposable repositories, changes only their fixture ownership to UID `nobody`, proves the untrusted repo is rejected, whitelists exactly one repository and verifies Git commands succeed there while the second remains rejected.
- Host integration: `tests/run-host-preflight.py` runs this regression as command `17b-git-safe-directory-ownership`; the production workflow's preflight step explicitly names the ownership-boundary regression.
- Verification: full preflight on a fresh disposable exact-target clone passed 25/25 patch replay, 26 commands, 0 failures. PATCH 0025 SHA remains `5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345`; manifest SHA remains `7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c`.
- No driver source, ABI, firmware identity or kernel pin changed. Build #41 must be the single push-triggered run; no manual dispatch or rerun is authorized.
