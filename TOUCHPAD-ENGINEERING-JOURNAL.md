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


## RUN index update — RUN #6

| 6 | 47258092021 | 1 | 7d7afe333e7fa6985e01fbb7109829a204ee5244 | FAILURE | full nightly returned 1; target module compile/link/install confirmed by retained log | INC-007 | FIX-007 prepared: capture and independently verify the driver module | one push-triggered validation after publication |

## INC-007 — RUN #6: target driver module built, but the workflow discarded the primary artifact

- Timestamp: 2026-12-04; GitHub run 47258092021, attempt 1. Nightly log records the target driver work during the DEBUG pass and the overall nightly ended at 04:48:48 UTC with exit code 1.
- Workflow run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47258092021
- Job: build-touchpad-diagnostic; job ID 144790412837; conclusion FAILURE. Target SHA/tree preflight, registration patch tests, and build-prerequisite tests passed. Nightly was invoked and the guest artifact upload step retained the logs.
- Target identity: CONFIRMED inside the guest: commit c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 and tree 9d4100ed5e07833d4ccabb21341749c11dbfb6ee.
- Driver build evidence in the downloaded nightly.log: the -m64 compilation of ../../intel/io/intel_lpss_i2c.c into debug64/intel_lpss_i2c.o completed; ctfconvert ran; the amd64 linker ran with -ztype=kmod and output debug64/intel_lpss_i2c; ctfmerge ran; and install -s -m 755 copied the module to proto/root_i386/kernel/drv/amd64/intel_lpss_i2c. This is direct evidence of compile, kmod link, CTF merge, and install to the expected guest path.
- Overall nightly: exit code 1. mail_msg reports repeated dmake: Warning: Target 'install' not remade because of errors and dmake: Warning: Command failed for target 'perl'. The full nightly.log shows missing /usr/perl5/5.22/bin/i386/perl and /usr/perl5/5.22/bin/amd64/perl paths (six occurrences each). The driver compile/link/install segment itself contains no corresponding compiler or linker failure. Do not describe the overall nightly as successful.
- Artifact: ID 15810635982; name touchpad-standalone-build-logs-47258092021; size 4,493,830 bytes; GitHub digest sha256:8c03c0c7f89dad6e0199437042b7fe58cd0e014ceca1ed85b244946592100c38. The downloaded ZIP passed integrity validation and its local SHA-256 matched the GitHub digest. It contains nightly.log (241,132,833 bytes), nightly-console.log, mail_msg and build sidecars.
- Evidence gap: the artifact did not contain proto/root_i386/kernel/drv/amd64/intel_lpss_i2c. The prior workflow searched nightly-console.log for driver context, but the actual compiler/linker/install commands were in the full nightly.log. Thus no actual ELF header, AMD64 machine, CTF section, module entry-symbol, module-size, or .ko SHA-256 verification was possible in RUN #6. The 0-byte compiler-errors sidecar generated by the old workflow is not an independent proof of a clean complete nightly.
- Scope assessment: RUN #6 is a confirmed successful driver compile/link/install embedded in a failed global nightly. It is not proof of a loadable or operational touchpad driver. Physical attach, BAR map, I2C controller operation, HID-over-I2C communication, pointer and button behavior remain unverified.

## FIX-007 — preserve and verify the actual amd64 kernel module

- Addresses INC-007. Does not alter driver C source, module Makefile, the registration patch, the target illumos SHA/tree, target VERSION, NIGHTLY_OPTIONS, architecture, firmware or pinned upstreams.
- Keep the existing runtime/perl-522, PERL_VERSION=5.22, and PERL_PKGVERS=-522 settings. A move to Perl 5.44 is not justified by this incident: the OpenIndiana oi-userland components/perl/perl-544/perl.p5m manifest (blob d1d8a21faca0b5c8e56a47c257bdc4255ca87143 at oi/hipster) lists the general /usr/perl5/5.44/bin/perl path and ExtUtils files, but does not establish the bin/i386/perl and bin/amd64/perl paths assumed by illumos Makefile.perl. No guest-side Perl 5.44 runtime proof exists; do not install it or claim it solves this issue.
- Workflow change: extract driver build context from the full guest nightly.log; retain nightly-exit-code.txt and separate full-nightly status from the target driver artifact gate; require explicit compile, ld -ztype=kmod, CTF merge, and install log evidence; copy the fresh guest module from proto/root_i386/kernel/drv/amd64/intel_lpss_i2c into the artifact as intel_lpss_i2c.ko.
- New guest verifier: run file, elfdump -e, elfdump -c, elfdump -s, and digest -a sha256; require ELF64, AMD64, .SUNW_ctf, and _init, _fini, _info. Preserve the report files, module, and SHA-256 in the uploaded artifact. A nonzero global nightly exit remains explicitly reported; the workflow success gate represents only the freshly built and independently verified target module, not a successful full nightly.
- Regression tests run on the authoring host: registration patch positive test PASSED; kernel-module verifier positive control and 5 negative controls PASSED; workflow/prerequisite check positive control and 7 negative controls PASSED; shell syntax checks PASSED; YAML parser check PASSED. The verifier's checks are mock-tested only at this stage.
- Guest-side verification of the actual .ko, actual elfdump output format, artifact upload, digest, and exact target source are NOT YET RUN under FIX-007. The next single push-triggered workflow must prove these before claiming a verified module artifact.
- No physical load/attach or pointer validation is included. This FIX-007 only closes the build-evidence and module-artifact gap.


## RUN index update — RUN #7

| 7 | 47291946918 | 1 | 442b38581ed130a14db264a01a5af704542a599a | FAILURE | host prerequisite regression step; VM build skipped | INC-008 | FIX-008: set kernel-module verifier Git mode executable | one push-triggered validation |

## INC-008 — RUN #7: prerequisite gate rejected the verifier's non-executable Git mode

- Run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47291946918; run_id 47291946918; run number 7; attempt 1; branch touchpad-standalone; HEAD 442b38581ed130a14db264a01a5af704542a599a.
- Job: build-touchpad-diagnostic; job ID 144902205371; conclusion FAILURE. Checkout succeeded. The registration patch positive/negative test succeeded. The OpenIndiana prerequisite step failed before provisioning the VM. The VM build step was skipped. Artifact upload ran but no files were available.
- Exact error from the job log: kernel module verifier is not executable.
- Root cause: illumos_i2c_diag/tests/check-build-prerequisites.sh correctly asserts test -x for verify-kernel-module.sh, but FIX-007's Git tree stored that verifier with mode 100644. The verifier is intentionally called through sh in the guest script, but the explicit prerequisite gate also demands executable mode. This is a Git file-mode packaging error, not a verifier logic, C compiler, or driver defect.
- No OpenIndiana guest was provisioned and no build ran in RUN #7. No new module or build artifact was produced. Target C compile/link evidence remains the historical RUN #6 evidence only.

## FIX-008 — mark kernel-module verifier executable in Git

- Addresses INC-008.
- Change only the Git file mode for illumos_i2c_diag/tests/verify-kernel-module.sh from 100644 to 100755. Its contents and verifier assertions remain unchanged.
- Keep the exact target illumos commit/tree, VERSION, NIGHTLY_OPTIONS, architecture, OpenIndiana release, Perl 5.22 pin, concurrency group, and no-cancel policy unchanged.
- Validation: RUN #7 proved the registration patch check passes and pinpointed the verifier mode failure. The seven workflow invariant negative controls and five module-verifier mock negative controls had passed on the authoring host before publication of FIX-007. The next workflow must re-run those tests after the mode-only fix and proceed to the guest only if all pass.
- No parallel build is active or queued at the time of this journal update. Exactly one further push-triggered validation is permitted. Do not manually dispatch or rerun.

## RUN index update — RUN #8

| 8 | 47292166363 | 1 | a7d7ce1017b62563a307f551e326c9382d311457 | FAILURE | post-nightly log collection used the pre-rotation path | INC-009 | FIX-009: collect log/latest/nightly.log and add regression control | one push-triggered RUN #9 |

## INC-009 — RUN #8: nightly log was rotated before the workflow tried to copy it

- Timestamp: 2026-12-04 08:58:20 UTC (GitHub Actions terminal update).
- Workflow run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47292166363; run ID 47292166363; run number 8; attempt 1; branch touchpad-standalone; commit a7d7ce1017b62563a307f551e326c9382d311457.
- Job: build-touchpad-diagnostic; job ID 144902924551; conclusion FAILURE. Checkout, registration patch positive/negative controls, and OpenIndiana prerequisite positive/negative controls succeeded. The OpenIndiana VM ran and the guest nightly command returned 1. Artifact upload succeeded.
- Exact target source identity: CONFIRMED in the guest. Commit c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 and tree 9d4100ed5e07833d4ccabb21341749c11dbfb6ee.
- Exact workflow failure: after capturing nightly_rc=1, the workflow tested for `$CODEMGR_WS/log/nightly.log`, did not find it, printed `nightly.log was not produced by the guest`, and exited 1. This was the final failing guest command; the VM action reported ssh exited with code 1.
- Root cause: CONFIRMED from the exact illumos nightly script at the pinned source commit. Its `logshuffle()` computes `RELLOG="log.$(date ...)" `, creates `$ATLOG/$RELLOG` as a directory, moves `$LOGFILE` into that directory, and creates `$ATLOG/latest` as a symlink to it. After normal cleanup, the actual log is therefore available at `$CODEMGR_WS/log/latest/nightly.log`, not at `$CODEMGR_WS/log/nightly.log`. The workflow looked for the pre-rotation path after nightly had already rotated it.
- Artifact: ID 15824855599; name touchpad-standalone-module-47292166363; size 3,895 bytes; SHA-256 `f4a36d626099f89d6702baf63e3a72be4c4ce8f07d41c07c8de72eaa07409c8e`. Downloaded ZIP SHA-256 matched the GitHub digest. It contains only nightly-console.log, source-commit.txt, source-tree.txt and nightly-exit-code.txt; no full nightly.log, no module, and no ELF verifier output.
- Nightly status: exit code 1 is CONFIRMED. The internal nightly failure stage and cause are UNVERIFIED because the workflow discarded the rotated full log. Do not infer this is a C compiler/linker error or attribute it to the historical Perl failure without the actual log.
- Target driver compile/link/install, module ELF verification, module size/hash, and physical attach remain UNVERIFIED for RUN #8. The 10.6 KB console trace ends after nightly redirects build output into its private build-noise file; it does not contain the build diagnostics.
- The guest VM was ephemeral and the missing rotated log was not uploaded. RUN #8's full nightly output cannot be recovered from its artifact.
- No driver C source, module Makefile, registration patch, target illumos SHA/tree, VERSION, NIGHTLY_OPTIONS, architecture, OpenIndiana release or Perl pin was changed.

## FIX-009 — follow illumos nightly log rotation and test the rotated path

- Addresses INC-009.
- Workflow now reads `$CODEMGR_WS/log/latest/nightly.log` after the nightly command returns. This follows the symlink created by illumos `logshuffle()` to the current timestamped log directory.
- If the expected latest log is absent, the workflow now prints the available guest log files (up to depth 4) before exiting, preserving useful failure evidence.
- Log collection depth increased from 3 to 4 so timestamped log directories and their files are included in the artifact sidecar collection.
- Prerequisite checker now requires the exact rotated-log path and adds a negative control that removes it; the checker must reject a workflow that reintroduces the pre-rotation path assumption. Expected negative controls increase from 7 to 8. The other seven existing controls remain unchanged.
- No driver implementation, target source identity, target build options, toolchain pin, branch, or hardware assumptions changed. No source or production branch outside touchpad-standalone was touched.
- Static review: source-level cause is confirmed against illumos nightly at the exact pinned commit. A local shell fixture reproduced the timestamped log directory and relative `latest` symlink; `log/latest/nightly.log` resolved, the old `log/nightly.log` path remained absent, the copy/find checks passed, and `sh -n` accepted the changed shell fragment. The full prerequisite suite and YAML parser are not independently run in this authoring turn; the workflow's host-side prerequisite step will run the full regression suite in RUN #9.
- Next: verify current branch HEAD and global queue/in-progress are both clear; publish this combined workflow+test+journal change as one commit; permit exactly one push-triggered RUN #9. Do not manually dispatch or rerun.

## RUN index update — RUN #9

| 9 | 47303014780 | 1 | 6e316aa4966753e364a123d2f6220470e819a7c5 | SUCCESS (workflow/module gate); full nightly FAILURE | unrelated illumos Perl XS install stage | INC-010 | module build + ELF evidence captured; Stage 1 source safety audit opened | harden Stage 1 read-only/PCI-match contract, then Stage 2 I2C provider |

## INC-010 — RUN #9: exact-target amd64 diagnostic module built and verified; global nightly remained failed

- Timestamp: 2026-12-04 10:43:24 UTC (GitHub Actions terminal update).
- Status: CONFIRMED from Actions API, job log, downloaded artifact, and guest-generated reports.
- Workflow run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47303014780
- Run ID 47303014780; run number 9; attempt 1; event push; branch touchpad-standalone; head commit 6e316aa4966753e364a123d2f6220470e819a7c5; branch tree a4a18eee4918a0f698eb0cec43109d644ba0cf05.
- Job: build-touchpad-diagnostic; job ID 144938984776; conclusion SUCCESS. Steps 1–7 completed SUCCESS, including registration patch validation, prerequisite checks, pinned illumos build/module verification, and artifact upload.
- Exact target source identity inside guest: CONFIRMED. ILLUMOS_COMMIT=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67; ILLUMOS_TREE=9d4100ed5e07833d4ccabb21341749c11dbfb6ee. Required VERSION and NIGHTLY_OPTIONS were preserved.
- Driver build evidence in full nightly.log: amd64 compile of ../../intel/io/intel_lpss_i2c.c to debug64/intel_lpss_i2c.o; ctfconvert; link using ld -ztype=kmod; ctfmerge; install into proto/root_i386/kernel/drv/amd64/intel_lpss_i2c. The workflow's evidence greps for all four stages passed.
- Module artifact: artifact ID 15830734739; name touchpad-standalone-module-47303014780; size 4,509,298 bytes; GitHub digest sha256:54bdfadc693c443b3c9a36bbc701776150c9f8cd45b025a792ffc7ba7013b3b9. Downloaded ZIP SHA-256 independently matched this digest and unzip integrity test passed.
- Built artifact module: module-verification/intel_lpss_i2c.ko; size 11,640 bytes; SHA-256 08820e3cec21d47aaf4634d84db502eed56d611207e204e7df6672616e152f6d. Guest file/elfdump reports confirm ELFCLASS64, ELFDATA2LSB, ELFOSABI_SOLARIS, EM_AMD64, ET_REL, .SUNW_ctf, and symbols _init, _fini, _info.
- Verification scope limitation: the current verifier did not run elfdump -d and did not verify the module dependency table or target kernel module metadata/ABI details beyond exact-source build identity and the above ELF properties. These remain UNVERIFIED. Artifact contains the module and ELF reports; no physical load was attempted.
- Full nightly result is distinct from the module gate: nightly-exit-code.txt contains 1 and nightly-status.txt reports full_nightly=FAIL. nightly.log shows Perl XS installation failures because /usr/perl5/5.22/bin/i386/perl and /usr/perl5/5.22/bin/amd64/perl do not exist; dmake reports error 127. This is not a failure of the target driver's C compile/link/install segment, but the complete illumos nightly has NOT passed.
- No physical PCI attach, BAR mapping on the laptop, interrupt delivery, I2C transaction, ACPI TPAD child discovery, HID-over-I2C, HID report reception, pointer movement, or button mapping was tested. All remain NOT RUN/UNVERIFIED.

## STAGE 1 SOURCE AUDIT — confirmed safety gaps found after RUN #9

- Audit base: branch commit 6e316aa4966753e364a123d2f6220470e819a7c5; source blob illumos_i2c_diag/intel_lpss_i2c.c = b339eada0aaeeab3e6ef8f338af408d08fa39af2.
- CONFIRMED: intel_lpss_i2c_probe_interrupt(sc) is called during attach at source line 466 and its helper invokes ddi_intr_alloc at approximately line 235. This contradicts the Stage 1 boundary that prohibits interrupt allocation, even though no ISR is installed and the interrupt is not enabled.
- CONFIRMED: intel_lpss_i2c_read_snapshot() reads COMP_VERSION, COMP_PARAM_1, STATUS, TXFLR, and RXFLR immediately after COMP_TYPE, then checks COMP_TYPE at line 307. The required COMP_TYPE guard therefore occurs too late; a mismatched hardware block is read before it is rejected.
- CONFIRMED: the driver reads and logs vendor-id/device-id properties (lines 176–178) but does not reject values other than the supplied laptop PCI identity 8086:54EB. No physical binding/attach has been proven; an explicit PCI match/alias path remains to be implemented and verified.
- Safety decision: do not load this current diagnostic module on the laptop or treat it as a safe hardware probe until these Stage 1 gaps are fixed, regression-tested, and rebuilt. The successful RUN #9 establishes native module compilation and ELF architecture, not correctness of hardware attach.
- Next implementation: remove all DDI interrupt allocation/probe code from Stage 1; guard COMP_TYPE immediately after its read and return before any other MMIO register reads on mismatch; enforce vendor/device ID validation before BAR mapping; add deterministic positive/negative regression tests. Keep Stage 1 read-only and preserve the exact target commit/tree. Combine those changes with this journal update in the next source commit where feasible.


## STAGE 1 SAFETY CORRECTION — FIX-010

- Base branch state verified immediately before preparation: `touchpad-standalone` HEAD `46b40acc720c6bec4635425601e21033c98a70d4`, tree `fd1bdcd6d24ded0ae137a67df025b7ef3fcf3d00`. RUN #9 was terminal; global queued and in-progress Actions lists were both empty.
- Confirmed source defect: DesignWare component register constants were swapped. The old driver read offset `0xf4` as `COMP_TYPE` and `0xfc` as `COMP_PARAM_1`. Synopsys DW_apb_i2c Databook identifies `COMP_PARAM_1=0xf4`, `COMP_VERSION=0xf8`, `COMP_TYPE=0xfc`; `COMP_TYPE` must read `0x44570140`.
- FIX-010 changes: correct all three offsets; reject every PCI function except the inventoried `8086:54EB` before BAR size/map; read `COMP_TYPE` first and stop all further MMIO reads on mismatch; remove DDI interrupt allocation/query/free from Stage 1; reduce kstat to ten read-only fields.
- Added deterministic host test `illumos_i2c_diag/tests/check-stage1-safety.py`: positive control plus nine negative controls for vendor ID, device ID, COMP_TYPE offset, COMP_PARAM_1 offset, missing fail-closed COMP_TYPE return, DDI interrupt allocation, MMIO write, DDI interrupt header, and PCI-gate ordering after BAR sizing. Workflow invokes it before OpenIndiana VM provisioning; prerequisite checker requires the step and rejects its removal.
- Updated `touchpad-tools/dw-i2c/README.md` to identify the exact target commit/tree and correct the I2C provider contract: target `i2c_ctrl_register()` rejects an `I2C_CTRL_TYPE_I2C` provider without `i2c_io_i2c_f`; there is no SMBus fallback.
- Safety boundary: read-only diagnostic only. No interrupt resources, MMIO writes, controller reset/enable, I2C transactions, automatic driver binding, physical attach, Stage 2 provider, or laptop access.
- RUN #9 remains separate evidence: target driver compile/link/install and basic ELF checks passed; the full illumos nightly returned 1 because Perl 5.22 arch-qualified xsubpp paths were absent. This correction does not change Perl pins or claim a full-nightly pass.
- Source evidence: target illumos `usr/src/uts/common/io/i2c/nexus/i2cnex_ctrl.c` and `usr/src/uts/common/sys/i2c/controller.h`; Synopsys DW_apb_i2c Databook component register map. No Linux-specific power/reset sequence is adopted.

## 2026-12-06 — Phase E checkpoint documentation publication

- Branch: `touchpad-standalone`.
- Parent HEAD at publication: `7f9677e28e0155c5abadfa5e50e9bf6d569a8953`; parent tree: `1ca62812f8d09da53474a783a30245d69fe4aeda`.
- Target illumos commit/tree: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` / `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- Phase E package checksum verified: `a505d72a033e40c52cb0e72ea33e581402bd00a9c903288fe1a71d2b09d81a29`.
- Phase E contains candidate ACPICA adapter, ACPI SerialBus/GPIO normalizer, i2cnex firmware endpoint API, Intel LPSS I²C3 PCI/DDI provider, DesignWare planner/executor/probe, BXT timing and IC_TAR retarget helpers, seven ordered patches and host tests.
- Phase E corrections: `chuwii2c3` naming; BXT profile 133 MHz, SCL fall 208 ns, SDA fall 171 ns, SDA hold 42 ns; HCNT/LCNT/SDA_HOLD; safe IC_TAR retarget; firmware-only reservation accounting; firmware identity/locking; cleanup preservation.
- Host evidence: portable suite 17 PASS/0 FAIL; BXT 4 cases PASS; IC_TAR 7 groups/11 scenarios PASS; cleanup fault injection 3 PASS; firmware lifecycle model PASS; static checks PASS; ASan/UBSan PASS. All are host/static evidence only.
- Seven patches pass `git apply --stat`. Patches 0005 and 0007 received synthetic apply/check with byte comparison; 0006 received a synthetic detach fixture check. No complete exact-tree `git apply --check` was performed.
- Phase F source retrieval did not obtain a complete illumos checkout; Git and direct archive methods failed DNS. Exact commit/tree metadata was verified through GitHub API only. No kernel build, ELF/CTF/module verification was run.
- No PCI attach, physical MMIO, I²C transaction, HID read, live report, native input event or physical touchpad acceptance occurred.
- GitHub documentation update: `touchpad-docs/README.md`, `touchpad-docs/PHASE-E-CHECKPOINT-2026-12-06.md`, `touchpad-docs/MASTER-HANDOFF-2026-12-06.md`, and this journal were updated together in a documentation checkpoint. Root README, Stage 1 diagnostic driver and existing workflow were not changed.
- The binary Phase E implementation package remains a local handoff artifact and has not been uploaded into the repository. Candidate patches are not represented as integrated kernel source.
- No GitHub Actions run was triggered. Queue and in-progress checks for `touchpad-standalone` were both zero immediately before publication.
- Next: agent should continue with exact source acquisition and exact-blob patch verification where possible, complete remaining patch reviews and tests, then obtain full source to apply the complete series and compile. No CI or physical operations without separate authorization.

## 2026-12-07 — Phase H takeover package and remote-state reconciliation

- Authorized implementation takeover started from the supplied `CHUWI-TOUCHPAD-PRODUCTION-DRIVER.zip`. Its SHA-256 matched the requested `85b114ffc566103f05d623f988d4dc89bd01314ea68d89f9363709ce018f2139`; ZIP integrity passed.
- The internal package manifest verified 524/524 files with zero mismatches. Nested Checkpoint 03 matched SHA-256 `5b9d664d9ecf1dc6235048b8a64ba3f8e5d6c03f4c0f68edb785d5cf0e0fc1`; its ZIP integrity passed.
- Patch files 0001–0013 were located in their Phase F and Phase H directories; individual SHA-256 values were computed. The original handoff archive was preserved unchanged.
- Remote pre-publication branch state was `touchpad-standalone` HEAD `95b78709ca7378acd40d55f04b6c3538c363d65b`, tree `d4ca4f5605345eb6827797b9f996f7f8bb4055aa`. The branch tree had 512 entries and contained Stage 1 diagnostic source, host-side touchpad tools and Phase E documentation. It did not contain the Phase H patch series/overlay from the supplied handoff. Parent history was preserved; no other branch was touched and no force push was used.
- Current runner evidence was recovered from GitHub Actions Run #10: [47340897950](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47340897950). It cloned the full illumos gate, checked out exact commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, and verified tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. This is exact-source acquisition evidence inside that job.
- Run #10 built and verified only the Stage 1 diagnostic `intel_lpss_i2c.ko`, SHA-256 `6e45c43026d834e27135226e22d462321e86f423ec59da02ee9eccf683b6f1a6`. Artifact ID `15855715979`; artifact ZIP digest `4204e1d734cb6b3b387b6e2e99a3a9bc00a5ca03028c33a1c8222dcf527ef293`. The nightly exit code was 1 due to global Perl 5.22 arch-qualified xsubpp paths; the workflow separately verified the diagnostic module. This is not a production HID touchpad build.
- The latest 10 workflow runs were all terminal; no queued or in-progress Actions run was present at takeover. No new build was started by this documentation reconciliation.
- Sequential handoff regressions passed: adapter 9 cases; DDI host syntax 3 objects with mock headers; I²C V1 raw contract 24 checks; runtime DSM 16 checks; tp_iichid source contract 19 checks; GPIO-less polling 6 checks; Phase G 17/0. Patch parsing remains `git apply --stat only`; no exact-tree apply is claimed.
- Kernel HID Core, live Input Report taskq/callout polling and dispatch, kernel HMT/pointer, and native STREAMS/VUID publisher are still incomplete in the kernel path. No production kernel build, production ELF/CTF verification, installer/rollback package, or physical hardware operation was performed.
- Publication from this takeover adds the current Phase H audit document and updates this append-only journal and the touchpad docs index. It does not import candidate source as integrated kernel code or claim production readiness.
- Full acceptance detail and next exact-tree integration gate: `touchpad-docs/PHASE-H-TAKEOVER-AUDIT-2026-12-07.md`.
## 2026-12-07 — Phase H production publication/build execution

- Preserved the current Phase D–H source and ordered patch history.
- Canonicalized `tp_iichid_find_wqueue_locked()` to one protected instance-list traversal using `WR(ti_readq) == wq`; the implementation does not trust consms-modifiable `q_ptr`.
- Corrected patch 0017 to add the queue lookup helper once, and corrected patch 0014 Makefile continuations to one backslash each. The object list is the nine expected objects with no duplicates.
- Added a production OpenIndiana workflow which checks out only illumos commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, verifies tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`, applies patches 0001–0017 sequentially on a pristine tree, compares the integrated driver sources to the published overlay, then builds and verifies the native modules and creates a checksummed installer package.
- Target-tree application and target compilation are not claimed until the production workflow produces logs and artifacts. Physical laptop installation and hardware testing remain NOT RUN.


## 2026-12-07 — Production Run #1: exact-target patch blocker and correction

- Production Actions run: `47809489339`, job `146595914057`. It verified the exact target identity before patching: commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- The first target application failed in patch `0001-i2cnex-firmware-children.patch` at two stale hunk coordinates. The actual target source contains the exact required context, but at `i2cnex.h:104` (not 105) and `i2cnex.c:1842` (not 1839).
- The correction changes only the two hunk coordinates: `@@ -105,12 +106,28 @@` to `@@ -104,12 +105,28 @@`; and `@@ -1839,5 +1850,11 @@` to `@@ -1842,5 +1853,11 @@`. The source implementation/context is not changed.
- Updated `prepare-patches.py` to verify the immutable archive and internal SHA manifest first, then deterministically rebase those two exact hunk coordinates and fail closed if either expected header is missing or duplicated.
- Target patch application stopped before any kernel compilation. No target object or module was produced in Run #1. The next production run will be started only after this correction is committed.


## 2026-12-07 — Production Runs #1 and #2: exact-target patch 0001 still fails

- Run #1: Actions run `47809489339`, head `74c7ca4af2cc4006a8c7d394eb247520c5825013`, completed with failure. The VM checked out and verified target commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` and tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. Patch `0001-i2cnex-firmware-children.patch` stopped at:
  - `error: patch failed: usr/src/uts/common/io/i2c/nexus/i2cnex.h:105`
  - `error: usr/src/uts/common/io/i2c/nexus/i2cnex.h: patch does not apply`
  - `error: patch failed: usr/src/uts/common/io/i2c/nexus/i2cnex.c:1839`
  - `error: usr/src/uts/common/io/i2c/nexus/i2cnex.c: patch does not apply`
- Run #2: Actions run `47811158467`, head `ed531bb2da4a3fe6b932c517605de8105e29d89e`, completed with failure. The workflow rechecked the same exact target commit/tree. After changing the two hunk line coordinates, `0001` still failed:
  - `error: patch failed: usr/src/uts/common/io/i2c/nexus/i2cnex.h:104`
  - `error: usr/src/uts/common/io/i2c/nexus/i2cnex.h: patch does not apply`
  - `error: patch failed: usr/src/uts/common/io/i2c/nexus/i2cnex.c:1842`
  - `error: usr/src/uts/common/io/i2c/nexus/i2cnex.c: patch does not apply`
- Correction to the previous Run #1 note above: changing the hunk line coordinates from 105/1839 to 104/1842 did **not** make the patch applicable. The remaining defect is a mismatch in the hunk context against the exact target preimages, not merely a line-number offset. The next correction must be regenerated by comparing the complete hunk context with the immutable target versions of `i2cnex.h` and `i2cnex.c`, then independently passing `git apply --check` on a pristine exact-target checkout.
- In both runs, `git apply --stat` listed seven changed files (827 insertions, 3 deletions), but patch application/check failed before any kernel object compilation, linking, CTF, ELF or package step. These are patch-integration failures, **not compiler failures**.
- Both uploaded Actions artifacts were preserved and inspected. Each is 647 bytes and contains only `patch-application.log` and `source-identity.txt`; neither contains a module, compiler output or package.
- No production module was produced in either run. Do not start another production run until patch 0001 passes against the exact immutable preimage. Physical hardware testing remains NOT RUN.


## 2026-12-07 — Exact-target Phase H integration reconstructed and verified

- Downloaded the exact-target Actions preservation artifact. Its `source-identity.txt` records illumos commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` and tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. The pristine Git worktree was clean before integration.
- Rebuilt patches 0001, 0005, 0008 and 0009 as diffs from their real exact-target intermediate preimages because the originals contained mismatched hunk metadata/context and/or whitespace. Reconstructed patch 0015 against the canonical production driver overlay and regenerated 0017 from the exact pre-0017 source to the final overlay.
- Replayed all 17 patches, in order, against a fresh exact-target worktree. For each patch: `git apply --check` passed, `git apply` succeeded, and `git diff --check` passed. Final reproducible Git tree: `ebb194043a8515df4076087eaf9e04e7e596b5af`.
- Compared the 18 kernel implementation files in `touchpad-production/driver` against the integrated `usr/src/uts/intel/tp_iichid` tree: 18/18 byte-identical. The I²C nexus firmware child source, LPSS provider, module object list, PCI alias, and both DACF rules were checked in the integrated target.
- Corrected the production script's Makefile continuation parser so that it validates all nine `TP_IICHID_OBJS`, not only the first physical line. Added ELF type/OSABI and CTF dump checks. Corrected the installer package verifier with corresponding ELF/CTF checks.
- Updated the production workflow's OpenIndiana VM preparation to verify Perl 5.22 and restore architecture-qualified Perl launcher paths required by illumos `xsubpp` on the 202610 runner.
- The six exact-target patch overrides and their SHA manifests are packaged in `touchpad-production/patches/exact-target-patch-overrides.zip`. The effective 17-patch series has its own manifest. No authoritative copy of the old published patch-0015 digest was found; the reconstructed 0015 is a newly generated exact-target diff with a new hash, not a forged restoration of the old digest.
- This is integration and build-preparation evidence only. A complete OpenIndiana production build, native module outputs, ELF/CTF/dependency verification, installable package creation, and physical laptop testing are still NOT RUN at the time of this journal entry. No module has been installed or loaded on the laptop, and no controller transaction has been performed.


## 2026-12-08 — Prompt V3: authoritative original patch 0015 recovered and replayed

- Received `CHUWI-PROMPT-V3-AND-AUTHORITATIVE-PATCH-0015.zip`. Outer ZIP SHA-256: `da46ac44dbf2a764f1449d4c8f424519adc2094f015085b16329773406659ec1`; ZIP integrity passed.
- The standalone `0015-tp-iichid-kernel-input-dispatch-and-vuid.patch` is 101,689 bytes with SHA-256 `55d3eab7ce7f66deb57fd1fc93f0a5cad240f8097a5ce4d58dba4015fea0be09`. It matches the payload embedded in the Prompt V3 appendix byte-for-byte and matches the authoritative digest recorded in the existing patch manifest.
- Applied this exact original patch to a clean intermediate target containing patches 0001–0014. `git apply --check`, `git apply`, and `git diff --check` all passed. Its resulting `tp_iichid.c` matched the preserved pre-0017 source byte-for-byte. Then patches 0016 and 0017 applied successfully.
- Rebuilt the effective override manifests and override archive with the original 0015 bytes. The earlier locally reconstructed 0015 (SHA-256 `28ba4f8b...`) is superseded and must not be used. The earlier replay tree `ebb194043a8515df4076087eaf9e04e7e596b5af` was based on that reconstructed 0015; it is superseded by this replay.
- Replayed the complete effective patch series 0001–0017 from a fresh clean checkout of exact illumos commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` / tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. Every patch passed `git apply --check`, `git apply`, and `git diff --check` in order.
- New integrated Git tree SHA: `df400afd5b2eaf208c3a6bfb6eb9020113c0d438`.
- Kernel overlay comparison: 18/18 exact byte matches. Four overlay files (`tp_hid_layout.c`, `tp_hid_layout.h`, `tp_iichid_input.c`, `tp_iichid_input.h`) were normalized with a final LF so they match the exact bytes produced by patch 0015.
- `TP_IICHID_OBJS`: 9/9 expected objects. DACF post-attach and pre-detach entries: one each. `check-source-blockers.py`: PASS.
- This remains source-integration evidence only. OpenIndiana production kernel build: NOT RUN. Production module artifacts: NOT OBTAINED. ELF/CTF/dependency/alias verification: NOT RUN. Installable package: NOT BUILT. Physical hardware testing: NOT RUN. The driver is not declared ready or working.
- The current local recovery bundle contains the corrected patch overrides, authoritative original 0015, corrected production build script and updated manifests. Remote branch publication is not recorded here; the repository branch must be updated and its resulting commit/Actions run verified separately.


## 2026-12-08 — Recovery ZIP and production workflow hardening

The 70-file recovery manifest and ZIP integrity both passed. The authoritative patch 0015 is 101,689 bytes and matches SHA-256 `55d3eab7ce7f66deb57fd1fc93f0a5cad240f8097a5ce4d58dba4015fea0be09`. A fresh exact-target replay recorded integrated tree `df400afd5b2eaf208c3a6bfb6eb9020113c0d438` with 17/17 apply/check passes and 18/18 overlay matches.

Before publication, the production workflow was simplified to consume direct text sources and manifests, without the nested override ZIP restore step. The build script was hardened to preserve and verify any modules produced by the driver build even if unrelated phases make the full illumos nightly nonzero; packaging is gated on all three required modules passing ELF/CTF/dependency checks. The installer now verifies the package before modifying files and rolls back on any nonzero exit. These changes do not constitute a target production build. Physical hardware actions remain NOT RUN.


## 2026-12-08 — Production Build #11 diagnosis and build-toolchain correction

- Latest remote head before correction: `b1f44e9885791f9cc1e5ac92f64e5e02e7b89e09`; no Actions run was queued or in progress.
- Run #11 (`48017703159`) passed source validation and applied 0001–0017, including full authoritative 0015. It failed only at patch 0018 because its old `Makefile.rules` hunk did not apply to the exact target preimage.
- Replaced 0018 with a generated exact-target diff adding the LPSS and tp_iichid source pattern rules. SHA-256 `0c93bcd7c78aac7a25216c35594c328c68204772cc7317a7d812745c1246b6eb`. Full sequential 0001–0018 replay now passes on target commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` / tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`; integrated tree `cf0c9f8d4d523e990f86c14015f983c83c6a29a8`.
- Run #9 (`48007142436`) had already entered native nightly. The actual driver blocker was missing implicit source rules: dmake reported it could not make `debug64/intel_lpss_i2c.o` and all nine tp_iichid objects. This was not yet a C source compile error. The same run showed the verifier incorrectly called `/usr/bin/ctfdump`; nightly had built ctfdump at `usr/src/tools/proto/root_i386-nd/opt/onbld/bin/i386/ctfdump`.
- Updated production verification to use the target-built ctfdump path and preserve CTF header/type output. Package verification performs deep ctfdump checks when the tool is present; standalone laptop verification still checks the mandatory `.SUNW_ctf` ELF section and does not require developer tools.
- The next source commit will trigger one production run through the workflow's existing non-cancelling concurrency group. Do not start a duplicate dispatch. Physical touchpad installation, module loading, I²C transactions and hardware acceptance remain `NOT RUN`.


## 2026-12-08 — Production Build #12 native compiler diagnosis

- Run #12 (48024795135) on commit a43de7438e2c9b6c6ad204627618e2a43cc2f8e0: exact illumos commit/tree and all 18 patches passed. i2cnex compiled and passed ELF/CTF verification; intel_lpss_i2c and tp_iichid did not.
- Native compiler errors: tp_hid_field.c lacked the kernel NULL header; tp_iichid cb_ops.cb_chpoll used nodev instead of typed nochpoll; three LPSS helper files included userspace stddef.h under -nostdinc; lpss_probe_read32 returned boolean_t where its callback expects bool; and DW_I2C_TRANSFER_MAX / DW_I2C_FIFO_MAX were undefined.
- Added a fail-closed exact-target compatibility pass. It verifies the immutable source commit/tree, applies single-occurrence replacements, logs each edit, and keeps canonical tp_iichid source files byte-identical with their post-patch kernel copies.
- Raw transfer bound comes from I2C_RAW_REQ_MAX. DesignWare component-parameter FIFO bound is 256 entries (8-bit depth encoding plus one). Only the local LPSS probe callback type changes; the public I2C and firmware APIs and pinned kernel are not changed.
- Run #12 did not produce both required driver modules or an installer. Module load and physical touchpad acceptance remain NOT_RUN.


## 2026-12-08 — Run #13 preflight regression and correction

- Run #13 (48037959421) did not enter the OpenIndiana VM. Its host preflight stopped at Python parsing of check-source-blockers.py, caused by a malformed test-regression insertion in commit bfcffd51. No illumos source was checked out and no driver build was started.
- Simplified the new assertions to direct source checks and retained the original regression checks. This is a test-script correction only; no driver or kernel source was changed in this correction.
- The compile compatibility changes from the preceding commit remain in place. A fresh serialized production run is required to exercise them.


## 2026-12-08 — Run #14 preflight checker repair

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


## 8 December 2026 — Post-installation Build #19 root-cause correction

- Rechecked the only permitted branch before editing: `touchpad-standalone` HEAD `d6087e0dbf18c8d224a5179560d8699914783b35`, tree `48ce29a0277b3675e89c23326c9cce50b3eb1bd3`. Immutable target remains illumos commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` / tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- Build #19: run `48056420772`, artifact `16170070295`, SHA-256 `2e053a2ee83b9927769324201e48e1fbfabc1487c3a16e841474005bbcb2b662`. All 18 patches, including PATCH 0012, applied. The three target modules passed ELF/CTF/dependency checks and the installer archive verified after clean extraction. This is build/package evidence only.
- User-installed Build #19; built-in touchpad remained non-functional after reboot, external USB mouse remained usable. Supplied `prtconf -D` shows the two visible `i2cnex` instances below PCI `8086:54A3` / `pchsmbus`, not below target PCI `8086:54EB` / `intel_lpss_i2c`. Supplied `modinfo` does not list `tp_iichid`.
- Corrected the earlier hypothesis about a wholly missing HID config-register implementation: PATCH 0012 is already in the effective #19 series and implements the V1 extension, ACPI _DSM extraction, descriptor transfer and child property publication. It was not duplicated.
- Confirmed source mismatch: PATCH 0004's `lpss_build_fw_desc()` sets `I2C_FW_CLIENT_DESC_V0`; PATCH 0012's validator requires `I2C_FW_CLIENT_DESC_V1` plus valid=1 for HID IDs. Its V0 copy routine copies only the legacy prefix ending before the extension. The HID firmware endpoint is therefore rejected at `i2c_ctrl_fw_client_register()` if attach reaches that stage, and LPSS attach unwinds before normal i2cnex port BUS_CONFIG can materialize the endpoint.
- Runtime first failure remains unobserved because #19 had no stage-specific attach diagnostics. New PATCH 0019 switches the caller to V1 and adds attach-stage diagnostics. It does not modify PATCH 0012's API, field layout, _DSM code or publisher.
- Separate full-nightly defect confirmed from `mail_msg`: protocmp found manifest entry `usr/include/sys/i2c/firmware.h` missing from proto. The immutable target's `usr/src/uts/common/sys/Makefile` `I2CHDRS` list omitted the header even though `system-i2c.p5m` declared it. PATCH 0020 adds the header to the install list.
- Added deterministic firmware descriptor contract test with V0/missing/invalid negative controls and normal i2cnex BUS_CONFIG/property publication checks. Added build-time independent assertions for V1 source and the actual installed proto header. Production packaging now produces and verifies a ZIP as well as retaining the tar archive.
- PATCH 0019 SHA-256: `5762d070ce757fde412ab8f946a2c9998ee78c0606c186abe77f167dd83290a4`. PATCH 0020 SHA-256: `4cda67b2062c52806c679c8d156ef93cad33b5a6982e45ab571a053831891e40`.
- One serialized production workflow is triggered by the corrected implementation commit; no duplicate workflow dispatch is issued. Actual run ID, full-nightly exit code, module hashes and ZIP SHA-256 are to be appended in a root-level journal-only update after that run completes. No physical install or I2C/MMIO operation is performed by the agent. Physical pointer/button acceptance remains pending.


## 8 December 2026 — Production Build #20 host preflight assertion correction

- Production Build #20 (run `48118802792`, commit `6392fb19a9830ac7840229f917be2f3be5a810d6`) completed its GitHub-hosted checkout, and the existing `check-source-blockers.py` passed.
- The new firmware descriptor contract test failed on an exact whitespace/newline string comparison for the `offsetof(i2c_fw_client_desc_t, ifc_hid_config_register)` expression in the embedded PATCH 0012 text. This was a test assertion formatting defect, not a C compile, ACPI, provider or module failure.
- The OpenIndiana VM/build step was skipped; no production kernel source checkout, compiler invocation, module build or installer package occurred in Build #20.
- Corrected the assertion to use whitespace-independent regular-expression matching and added a positive self-test for a wrapped `offsetof` expression. PATCH 0012 implementation remains unchanged.
- The one follow-up commit is limited to this regression test correction and this journal entry. No manual Actions dispatch is issued; the branch push triggers the next serialized workflow. Physical hardware remains untouched and not accepted.


## 8 December 2026 — Production Build #21 host preflight assertion correction

- Production Build #21 (run `48119208969`, commit `932966ef25be4d0902fba2b5b105107b479bdd39`) again passed the existing `check-source-blockers.py`, but the firmware regression checker failed before the OpenIndiana VM.
- The previous regex pattern was double-escaped in its Python raw string, so it matched literal backslashes rather than whitespace. This is a second test-code defect, not an ACPI, provider, driver or compiler failure.
- No exact-target illumos checkout, kernel patch replay, compiler run, module output or package was produced by #21.
- Replaced the regex with simple whitespace normalization (`" ".join(patch0012.split())`) before checking the `offsetof(i2c_fw_client_desc_t, ifc_hid_config_register)` expression. The normalization self-test passes on the wrapped source expression. PATCH 0012 remains unchanged.
- The follow-up commit is limited to the corrected test and this journal entry. No parallel or manual workflow dispatch is used. Physical laptop state remains unchanged.


## 8 December 2026 — Production Build #21 host preflight escaping failure and correction

- Production Build #21 (`48119208969`, commit `932966ef25be4d0902fba2b5b105107b479bdd39`) failed in `check-firmware-descriptor-contract.py` before OpenIndiana VM provisioning. The regex raw string contained a double-escaped `\\s`, matching a literal backslash rather than whitespace.
- No exact-target patch replay or native build occurred. This was confined to the new host-side regression checker.
- The assertion now normalizes the entire embedded PATCH 0012 text with `" ".join(patch0012.split())`, then tests the exact normalized C `offsetof` expression. An explicit wrapped-source positive control guards the newline/space case.
- PATCH 0012 and all kernel source patches are unchanged. The next controlled workflow is expected from the one commit that updates the `touchpad-production/tests` path; no manual dispatch or parallel run is issued.


## 8 December 2026 — Production Build #23 unified-diff marker assertion correction

- Production Build #23 (`48119888611`, commit `cd8390d1b3593e852ee2c6e100179381702f3869`) passed `check-source-blockers.py` and failed the new firmware contract test before the OpenIndiana VM.
- The previous check normalized whitespace in raw unified-diff text but retained the leading `+` marker on each added source line. That marker remained between the wrapped `offsetof` arguments, so the exact C expression was not found. This is still a regression-test parsing defect; no kernel patch replay, compiler run, module output or package was produced.
- The checker now extracts added source lines from PATCH 0012 and strips their unified-diff `+` markers before whitespace normalization. A positive control exercises both wrapped C source and per-line diff markers.
- PATCH 0012 remains unchanged; no duplicated HID-register API/property implementation was introduced. The next workflow is a causal test correction only, not a blind production build.


## 8 December 2026 — Production Build #24 effective patch checksum correction

- Production Build #24 (`48120114687`, commit `e23010ce51e051c12aa942caa2d7a35c72bb15ee`) passed `check-source-blockers.py` and every firmware descriptor contract test, including negative controls. The following `prepare-patches.py` check stopped on a SHA-256 mismatch for `LATE/0019-fix-firmware-descriptor-version-and-attach-diagnostics.patch`.
- Recomputed SHA-256 from the exact published PATCH 0019 bytes: `da05120412f732edcd5b3086f684f7cfb85a2ba8bb9d27299a161d88d11fb83a`. The SHA-256 implementation was checked against the standard `abc` test vector before using it. The prior manifest digest was stale.
- Corrective change updates only the PATCH 0019 manifest digest. Patch bytes, PATCH 0012 and kernel source/API remain unchanged.
- The OpenIndiana VM was skipped; no exact-target patch replay, compilation, module production or installer packaging took place in #24. A single corrected workflow push follows; there is no manual duplicate dispatch.


## 8 December 2026 — Production Build #25 unified-diff hunk count correction

- Production Build #25 (`48120471957`, commit `dee3deb262cd46a2f0b003c6f647859093db1552`) passed the existing source regression check and all five firmware descriptor/i2cnex contract checks. The host patch parser then rejected PATCH 0019 as a corrupt unified diff at line 25.
- Exact cause: the ACPI discovery hunk contained 12 added lines but its header declared 11 (`+735,11`). Corrected the header to `+735,12`.
- Independently counted old/new source lines for every one of PATCH 0019's six hunks; all six declared counts now match their actual context/deletion/addition lines.
- Corrected PATCH 0019 SHA-256: `a92db73cd6928e98a7bd419012a48853bf37b82e87f82ca7b85b2d7a3c8f7efa`. The patch-series manifest is updated to this exact digest. This remains a host-side patch syntax/preflight failure; the OpenIndiana VM and compiler did not run in #25.


## 9 December 2026 — Atomic 21-patch production pipeline reconciliation (pre-publication)

- Confirmed the branch baseline before preparing this change set: `touchpad-standalone` HEAD `e16f37101303ae283753420c1d711de2c059bc1f`, tree `e2c5c1f510c0c6ca0b467738a2efcf619c80034c`. Build #26 (`48120821550`) remains historical; it applied only 0001–0018 and its full nightly/protocmp failed on the missing proto header `usr/include/sys/i2c/firmware.h`.
- Canonical manifest now describes exactly 21 entries, 0001–0021, with the original BOOTSTRAP/OVERRIDE/LATE origin model. The nine direct patch files whose source was already materialized locally were SHA-verified; the exact current remote copies of OVERRIDE 0001 and LATE 0018 were separately checked against their canonical digests. Both paths already exist in the branch checkout used by Actions.
- Restored PATCH 0019 from exact current-branch bytes. Removed only the duplicate V0→V1 assignment; kept the eight attach-stage diagnostic points. The resulting saved file is `touchpad-production/patches/0019-fix-firmware-descriptor-version-and-attach-diagnostics.patch`, raw SHA-256 `2127020b8275c8da9f30c3b2bb3167b48804dd1f06c3ca2bb9abebab349d2c12`. Its focused ordered source replay after 0004, 0005, 0010 and 0012 passed `git apply --check`, apply and `git diff --check`.
- PATCH 0012 is confirmed as the sole owner of the V1 descriptor assignment and runtime HID-config-register implementation. PATCH 0019 now adds diagnostics only and does not mutate descriptor version or duplicate the API.
- Added PATCH 0021 to the canonical series without changing its bytes. Raw SHA-256 `322ba6be33fba41b6c087226f6ecb4fd9dfc66a69e4c2691a5af1e5b1768257f`. The ACPICA `Length = string + NUL` production function replay/compiled harness passed all eight positive/negative cases.
- Added a manifest-driven helper shared by host validation and target replay. Host validation enforces exactly 21 sequential names, path/origin validity, file existence, real per-file SHA-256 and unified-diff syntax. Target replay requires a clean target checkout and emits a separate APPLY/PASS record per patch; any failed stat/check/apply/diff-check exits before compile or nightly.
- Updated host preflight to expand/verify the immutable bootstrap archive, run the unified manifest validator, execute existing source/descriptor contract checks, run the P0 compiled-function regression test and exercise a synthetic 21-patch replay plus a digest negative control. Synthetic replay passed 21/21 APPLY/PASS records; this is helper evidence, not illumos target replay.
- Updated production runner to use only the canonical manifest/helper (removed the hardcoded 0001–0018 list), and to verify `firmware.h` exists in proto and matches target source, while retaining the IPS manifest entry. Corrected the previous acceptance bug: any nonzero full-nightly/protocmp exit now makes the production runner fail even if all three modules and a package were emitted.
- Updated PATCH-APPLICATION-ORDER.md to document all 21 origins, shared manifest, fail-closed replay semantics and evidence boundaries.
- No production commit or push has been made by this journal entry. The immutable illumos source pin, OS target, other branches and laptop were not changed. No module load, package installation, I2C transaction, MMIO/GPIO write or physical test was performed.
- Acceptance state remains distinct: P0 fixed in local source and its compiled host harness passed; P1 native child under PCI 8086:54EB is not yet demonstrated at runtime; P2 source delivery contract is retained but not proven at runtime; P3 still requires the actual Actions replay and complete production build; P4 physical cursor/button acceptance remains not run.


## 9 December 2026 — Build #27 exact-target replay finding and PATCH 0020 TAB-context correction

- Production Build #27 (run `48266165162`, commit `1e337f0ce40d84c0337e426dc00d9d486f20083a`) passed host preflight, P0 compiled-function test (8/8), and the synthetic manifest replay test. In the exact OpenIndiana VM, target replay applied PATCH 0001–0019 successfully, then stopped at PATCH 0020 before compilation.
- First causal error: `git apply --check` reported `patch failed: usr/src/uts/common/sys/Makefile:735`. No compiler or nightly phase ran.
- Exact immutable target source at commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`, has:
  `I2CHDRS=<TAB><TAB>\\`, `<TAB>controller.h<TAB>\\`, `<TAB>i2c.h<TAB><TAB>\\`, `<TAB>ioctl.h<TAB>\\`, `<TAB>mux.h` at lines 735–739.
- PATCH 0020 was corrected to preserve those exact tabs and continuations, inserting `<TAB>firmware.h<TAB>\\` between controller.h and i2c.h. The focused `git apply --check` and apply test against a fixture containing the exact immutable target lines both passed. No fuzz or whitespace relaxation was used.
- Corrected PATCH 0020 raw SHA-256: `848b1d537e4cce9bbbc4d2d076a47fb0c59a506cd7419f9fba970845e88c6d14`. The canonical 21-entry manifest row is updated to this value. The contract checker now asserts the exact target tab/context bytes, guarding against regression.
- Build #27 is a failed replay-only-before-compile run; PATCH 0021 was not reached. The next pushed commit will cause exactly one serial production workflow: target replay 0001–0021 first, then compilation/nightly/package only if replay passes. No parallel run is active. No physical device action was performed.
