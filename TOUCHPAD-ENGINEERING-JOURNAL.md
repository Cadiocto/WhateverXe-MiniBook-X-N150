# CHUWI Touchpad Engineering Journal

Append-only engineering record for the native CHUWI MiniBook X N150 touchpad driver on OpenIndiana Hipster 2026.10.

## RUN index

| RUN | run_id | attempt | commit | result | failed stage | incident | fix | next |
|---|---:|---:|---|---|---|---|---|---|
| 2 | 47212665221 | 1 | 1b418fd4ff3de38c5cc821224da6f754fd9d4b2d | FAILURE | target source checkout preflight | INC-002 | FIX-002 | RUN 3 |

## INC-002 — RUN #2 selected the wrong illumos checkout

- Timestamp: 2026-12-04 00:11 Europe/Helsinki (2026-12-03 22:11 UTC review time).
- Status: CONFIRMED from GitHub Actions job log.
- Workflow run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47212665221
- Run ID: 47212665221; run number: 2; attempt: 1.
- Branch: touchpad-standalone.
- Commit: 1b418fd4ff3de38c5cc821224da6f754fd9d4b2d.
- Job: build-touchpad-diagnostic; job ID 144633894343; conclusion FAILURE.
- Steps: checkout SUCCESS; create log directory SUCCESS; OpenIndiana VM step FAILURE; artifact upload SUCCESS as a step but warned no files found. GitHub artifact list is empty.
- Exact failure: immediately after cloning illumos-gate, workflow executed `test "$(git rev-parse HEAD)" = "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"`. Actual cloned HEAD was `4a9390ddf8d29a0f419988ae5294dacd754b4460`; test exited 1. The subsequent `git checkout --detach c893fd...` was never reached.
- Root cause: workflow validated the default branch HEAD before checking out the required immutable target commit. A normal clone resolves current upstream HEAD, not the laptop's pinned revision.
- Consequence: target commit/tree identity was NOT established in this run; patch application, nightly, native C compile, linking, ELF inspection and module creation were NOT RUN. This is not a compiler failure.
- No build artifact was uploaded; the upload step reported no files. The job log itself is the evidence.
- Historical reference commit 098e958... remains prohibited. Required target remains commit c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 and tree 9d4100ed5e07833d4ccabb21341749c11dbfb6ee.

## FIX-002 — checkout target before validating identity

- Addresses: INC-002.
- Change: move `git checkout --detach c893fd...` before both HEAD and tree assertions. Add a workflow concurrency group `touchpad-standalone-openindiana` with `cancel-in-progress: false`.
- Reason: validate the actual detached target checkout, not the default branch commit returned by clone. Concurrency prevents a newer run from cancelling the active run; the controller still checks queue state before any new push.
- Regression evidence: the prior run is a negative control: clone produced 4a9390d... and the old pre-check correctly failed. The revised ordering makes the checkout command precede the identity assertions. A full guest rerun is required to prove this in the target environment.
- Tests: workflow text replacement anchored to exact live blob SHA; remote blob fetched back and compared byte-for-byte. Full YAML parser/actionlint and OpenIndiana guest validation are NOT RUN in this automation pass.
- Commit: pending at journal creation.
- Next: exactly one push-triggered RUN 3 after this combined workflow+journal commit. Do not start another run until RUN 3 is terminal and analyzed.


## RUN index update — RUN #3

| 3 | 47214788622 | 1 | e6fb786646a6d3c0d547b76b55e21b0dedfec81c | FAILURE | registration patch preflight | INC-003 | FIX-003 | RUN 4 |

## INC-003 — malformed registration patch

- Timestamp: 2026-12-04 00:46 Europe/Helsinki (2026-12-03 22:46 UTC).
- Status: CONFIRMED from GitHub Actions job log; workflow run https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47214788622.
- Run ID 47214788622; run number 3; attempt 1; branch touchpad-standalone; commit e6fb786646a6d3c0d547b76b55e21b0dedfec81c.
- Job build-touchpad-diagnostic, ID 144641330281, conclusion FAILURE. Checkout, log-directory creation, VM provisioning and package preparation succeeded. Guest build step failed; upload step ran but found no files.
- Exact failure: `git apply --check "$I2CDIAG/patches/0001-register-intel-lpss-i2c-driver.patch"` exited 128 with `error: corrupt patch ...:6`; SSH exited 128.
- Before failure, guest cloned and checked out exact target illumos commit c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 and verified tree 9d4100ed5e07833d4ccabb21341749c11dbfb6ee. This target identity is CONFIRMED.
- Root cause: unified-diff context lines in the committed patch omitted the mandatory leading space marker. The patch body showed raw tab-prefixed Makefile lines, so the parser treated the hunk as malformed. This is a patch-format failure, not a C compiler or illumos API failure.
- Native patch application, nightly, C compilation, linking, ELF inspection and module creation were NOT RUN. Artifact list is empty; upload warning says no files found.
- Independent target source lookup at the pinned illumos commit confirms the insertion point: lines 247–249 are intel_nhm, ip, ip6. Target Makefile blob SHA: 334ced6f193ca2f650197c8cf2a088095aa5dd97.

## FIX-003 — repair unified diff and add parser regression test

- Addresses INC-003.
- Correct the unified diff so every context line has its required leading space and add the driver registration between intel_nhm and ip.
- Add a deterministic shell regression test that applies the patch to a fixture matching the pinned target context, then asserts exactly one registration line. The old malformed patch is the negative control: its line-6 parser failure demonstrates the regression test's failure mode.
- Add the test as a pre-VM workflow step so malformed patch data is rejected before provisioning an OpenIndiana guest.
- Target source context is confirmed from the exact pinned commit. Host execution of the new test is NOT RUN in this automation environment; the next workflow will run it. Do not claim it passed before RUN 4.
- Protected kernel SHA/tree, VERSION, NIGHTLY_OPTIONS, firmware and hardware identities remain unchanged. No production runtime or unrelated branch is touched.
- Commit and next run: pending publication; only one combined fix+test+journal commit is permitted after fresh zero-active-run check.



## RUN index update — RUN #4

| 4 | 47221073341 | 1 | f1ed777116163f7ccfe98422187ecd9ca29fe484 | FAILURE | nightly returned nonzero; internal failing stage BLOCKED | INC-004 | no code fix yet; evidence capture required | improve guest log/artifact handoff, then one controlled rerun |

## INC-004 — RUN #4: nightly returned 1 but guest diagnostics were not retained

- Timestamp: 2026-12-04 00:19:25 UTC (terminal VM step).
- Status: CONFIRMED for target identity, patch application, nightly invocation, exit status, and missing artifacts; exact internal nightly failure stage is BLOCKED/UNVERIFIED.
- Workflow run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47221073341
- Run ID 47221073341; run number 4; attempt 1; branch touchpad-standalone; head commit f1ed777116163f7ccfe98422187ecd9ca29fe484.
- Job: build-touchpad-diagnostic; job ID 144663162655; conclusion FAILURE.
- Steps: checkout SUCCESS; log directory creation SUCCESS; registration patch positive/negative controls SUCCESS; OpenIndiana VM build step FAILURE; artifact upload step SUCCESS but warned that no files were found; post-job cleanup SUCCESS.
- Target identity: CONFIRMED inside guest. git rev-parse HEAD matched c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 and git rev-parse HEAD^{tree} matched 9d4100ed5e07833d4ccabb21341749c11dbfb6ee.
- Patch: git apply --check and git apply both passed. The patched target Makefile contained DRV_KMODS += intel_lpss_i2c at line 248. Driver source and module Makefile copies passed non-empty checks.
- Nightly: ksh93 -x tools/scripts/nightly /tmp/touchpad-illumos.env was invoked. The shell captured rc=1; the final guest command was exit "$rc", and the VM action reported ssh exited with code 1.
- Exact compiler/linker error: UNVERIFIED. The job log does not contain the contents of nightly-console.log; it only shows the redirection to that file and later grep/copy commands. No artifact was uploaded; GitHub's artifact API returned an empty list. Therefore the exact failing substage (environment validation, build preparation, C compilation, linking, or later nightly phase) cannot be established from retained evidence.
- Root cause: BLOCKED. The known failure is a nonzero nightly result, but the workflow did not successfully transport the guest log directory into the host artifact workspace. Do not label this a C compiler failure and do not make a speculative driver source change.
- Last observed command/exit: guest exit "$rc" with rc 1; outer VM action ended ssh exited with code 1.
- Native C compilation, module link, ELF inspection, module packaging: UNVERIFIED/NOT CONFIRMED. No .ko or build artifact was retained.
- Next action: repair and test the guest-to-host diagnostic/artifact handoff without weakening the exact-kernel or build gates. Then, only after zero active/queued runs and a fully reviewed change, perform one push-triggered run. Obtain the complete nightly console and build logs before diagnosing the next failure.
- Evidence: run/job logs above; artifacts API returned an empty list. This entry records only what those sources establish.


## INC-005 / FIX-005 — preserve guest logs when nightly exits nonzero

- Timestamp: 2026-12-04 01:39 UTC.
- Evidence: RUN #4's guest nightly command returned rc=1, but the job artifact API returned no artifacts and the host upload step reported no files. The host job log contains only the guest command trace, not nightly-console.log contents. This prevented diagnosis of the first internal nightly failure.
- Root cause of evidence loss: CONFIRMED at the workflow boundary: the guest-generated log files were not present in the host artifact workspace after the VM action returned failure. The underlying nightly failure remains BLOCKED/UNVERIFIED.
- Change: configure vmactions/openindiana-vm to use sync=sshfs. The VM Actions documentation describes sshfs as a live workspace mount, so guest-created log files should be visible to subsequent host artifact upload even when the VM run command exits nonzero. This is a telemetry/diagnostic change only; it does not change target source, build flags, target SHA/tree, or acceptance gates.
- Validation basis: official VM Actions documentation describes sshfs/nfs as live mounts and rsync/scp as copy-based synchronization. Documentation: https://github.com/vmactions/solaris-vm and https://github.com/vmactions/openindiana-vm. Actual OpenIndiana workflow behavior remains to be verified by the next run.
- Test status: no separate host YAML parser is available in this pass (NOT RUN). Existing registration patch regression test remains unchanged. The next run must prove that a guest-created marker/log is visible to host upload and retain the nightly console even on failure.
- Driver status: no source fix made; RUN #4 did not provide enough evidence to identify a driver/compiler defect.
- Next: exactly one push-triggered RUN after this commit; do not make further changes until that run is terminal and analyzed.


## RUN index update — RUN #5

| 5 | 47245399144 | 1 | 7dd2ed38775c18effc9d6a15344d7e6a1daf2d9a | FAILURE | full nightly build / prerequisite environment | INC-006 | FIX-006 | RUN 6 |

## INC-006 — RUN #5 full nightly failed on host Perl runtime assumptions

- Timestamp: 2026-12-04 02:49:55 UTC (GitHub terminal update).
- Status: CONFIRMED from downloaded artifact and GitHub Actions API.
- Run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47245399144; run_id 47245399144; run number 5; attempt 1; branch touchpad-standalone; head 7dd2ed38775c18effc9d6a15344d7e6a1daf2d9a.
- Job: build-touchpad-diagnostic; job ID 144747277384; FAILURE. Checkout SUCCESS; log directory SUCCESS; registration patch positive/negative controls SUCCESS; OpenIndiana VM/nightly FAILURE; artifact upload SUCCESS.
- Artifact: ID 15803905907; name touchpad-standalone-build-logs-47245399144; GitHub digest sha256:6f22670cd16358b355c8c3952b1aeaf11b53935035eb4a84a4b826b482c41d62. Downloaded ZIP SHA-256 independently equals that digest. ZIP integrity test passed. Contents: build-exit-code.txt, compiler-errors.txt, intel_lpss_i2c-build-context.txt, mail_msg, nightly-console.log, nightly.log, source-commit.txt. ZIP contains no driver .ko.
- Exact source identity: source-commit.txt confirms ILLUMOS_COMMIT=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67. The workflow's earlier assertions verified tree 9d4100ed5e07833d4ccabb21341749c11dbfb6ee. Build VERSION in mail_msg is illumos-c893fd03ad.
- Nightly start/end: 2026-12-04 01:46:12 UTC to 02:49:36 UTC; build-exit-code.txt=1. Last nightly phase was Make check, then nightly exit 1. cstyle/hdrchk and check-paths reports were empty.
- Confirmed fatal Perl failures: repeated `sh: /usr/perl5/5.10.0/bin/i386/perl: not found [No such file or directory]` and `sh: /usr/perl5/5.10.0/bin/amd64/perl: not found [No such file or directory]`; dmake target `perl` failed with command exit 127. OpenIndiana build environment did not supply the legacy Perl 5.10 executable path expected by the unmodified illumos.sh defaults.
- Additional confirmed error: `fatal: No tags can describe 'c893fd03ad8b8be59f62b9f3a1573835ff5b1b67'. Try --always, or create some tags.` from BUILDVERSION_EXEC=`git describe --all --long --dirty`, causing nsadmin install failure (exit 128). It is independent of the Perl failures.
- This is not a touchpad driver C compiler failure. The captured compiler-errors.txt is empty. The nightly reached broad userland build work and failed on environment/version metadata prerequisites. No proof that intel_lpss_i2c C compilation/linking occurred; module path and ELF inspection remain NOT RUN/UNVERIFIED.
- Guest uname in mail_msg: SunOS openindiana 5.11 illumos-336772c3cc i86pc i386 i86pc. This describes the VM's running host kernel; it does not replace the separately confirmed target source commit/tree preflight. Physical laptop kernel/module compatibility remains unverified.

## FIX-006 — pin OpenIndiana Perl runtime and tolerate untagged target commit metadata

- Addresses INC-006.
- Root cause evidence: RUN #5 repeatedly invoked /usr/perl5/5.10.0/bin/{i386,amd64}/perl, but those executables were absent. Official illumos build documentation for OpenIndiana specifies PERL_VERSION="5.22" and PERL_PKGVERS="-522"; OpenIndiana IPS package is runtime/perl-522. The same run's nsadmin install called git describe without --always and failed because no reachable tag described the exact target commit.
- Changes: add runtime/perl-522 to VM package provisioning; append PERL_VERSION="5.22" and PERL_PKGVERS="-522" to the build environment; set BUILDVERSION_EXEC to git describe --always --all --long --dirty so an untagged exact commit receives a deterministic hash-based description. The required VERSION and target commit/tree checks remain unchanged.
- Regression test: add check-build-prerequisites.sh, run before VM provisioning. It asserts the package and all three environment settings; negative control removes the Perl override and must be rejected.
- Static test execution in this authoring turn: NOT RUN against OpenIndiana; workflow will execute it on Ubuntu host before VM. Target guest availability of /usr/perl5/5.22 remains to be verified by RUN #6.
- No driver source implementation change. Stage 1 native driver compile/link, .ko output, ELF validation and physical attach remain NOT RUN/UNVERIFIED.
- Evidence: artifact ZIP digest/integrity verified; nightly.log and mail_msg retained in artifact. Official build guidance: https://illumos.github.io/docs/developers/build/ and OpenIndiana package guidance: https://www.openindiana.org/packages/.
- Next: exactly one push-triggered RUN #6. Preserve target commit/tree and do not publish further changes until RUN #6 is terminal and analyzed.
