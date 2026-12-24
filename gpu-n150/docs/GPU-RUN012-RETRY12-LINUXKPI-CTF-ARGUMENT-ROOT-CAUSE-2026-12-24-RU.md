# GPU-RUN012 — RETRY-12 native failure at A0 LinuxKPI: exact CTF flag source root cause

**Timestamp UTC:** 2026-12-24T15:14:45Z
**Authorized branch:** agent/oi-intel-n150-gpu
**Current remote HEAD during analysis:** f9efeff6ed24640ed77c04567750f45d1feed8f0
**Immutable request/source:** RETRY-12 / attempt 13 / 0ec7d719207215150e549aefee73d0db1f6fe7d6; exact approved parent 81d89c819fde2572015259bff5a76fe8c6990f0f.
**Native Actions:** https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51586046407 — Run 51586046407, job 159439589670, final FAILURE at A0-linuxkpi-all.

## 1. Artifact integrity and preserved evidence

Downloaded both exact Actions artifacts and verified their outer SHA-256 against GitHub metadata:
- Evidence ID 17770613041, 3,134,659 bytes, SHA-256 620201e415c9502d57757a4db8a8e7ef7b32dd799334e60cc139619fad10a0ed.
- Outputs ID 17772010254, 64,196,385 bytes, SHA-256 d4e38d5845147550f91f6ec7ec721b403042063916b033da7c5fde7476ffb070.
- Inner SHA256SUMS verification: evidence 128/128 PASS; outputs 75/75 PASS.
- Machine-readable immutable receipt: gpu-n150/evidence/run012/native/51586046407.json.

## 2. Run-level result

Native job steps 1–8 PASS: immutable request/parent validation; QEMU setup; KVM preflight; pinned input verification; source-pair replay and input staging. Guest step 9 failed. Steps 10 KVM post-verification and 11 independent host inspector were skipped; seal reports FAIL_OR_INCOMPLETE. The guest recorded failure phase A0-linuxkpi-all at 2026-12-24T13:19:49Z. No A1 build command ran. The independent in-guest A0 acceptance script was not reached.

The same request's host-only Run 51586046325 passed 51/51 tests. That is host qualification only, not OpenIndiana native acceptance.

## 3. Native sub-target that succeeded

Before LinuxKPI, A0 drm_core completed its actual native path:
- GCC compiled drm_facade_ctf.c with -DKBUILD_BASENAME=\"drm_facade_ctf\", -MD -MF <drm_facade_ctf.d>, and correct source/object targets.
- Real drm_facade_ctf.o 58,400 bytes; real depfile 7,860 bytes.
- Native /opt/onbld/bin/i386/ctfconvert -l drm completed successfully.
- The linked drm_core ELF is 17,894,384 bytes. .SUNW_ctf is present in the facade object and linked drm_core; the saved elfdump CTF text is 306,388 bytes / 2,693 type rows.
- One Solaris ld link invocation and a 9,249-byte map were archived.
This is a native drm_core sub-target pass only. Aggregate A0 did not pass.

## 4. Exact LinuxKPI failure and root cause

Guest command:
`/usr/bin/dmake build-all BUILD_STATE=.build COMPILE=$(COMPILE.tu) DEPFLAGS=-MD -MF`

Actual GCC argv for both TUs included the expected LinuxKPI compiler flags, followed by a standalone quoted input token:
- `"lkpi_bitmap" -MD -MF .../obj/lkpi_bitmap.d -c .../lkpi_bitmap.c -o .../obj/lkpi_bitmap.o`
- `"lkpi_cpu" -MD -MF .../obj/lkpi_cpu.d -c .../lkpi_cpu.c -o .../obj/lkpi_cpu.o`

Native GCC errors:

```text
gcc: warning: \"lkpi_cpu\": linker input file unused because linking not done
gcc: error: \"lkpi_cpu\": linker input file not found: No such file or directory
gcc: warning: \"lkpi_bitmap\": linker input file unused because linking not done
gcc: error: \"lkpi_bitmap\": linker input file not found: No such file or directory
```

These are real native compiler command lines, not synthetic reproductions. The exact source chain was fetched at pinned DRM commit f65a9df3079f57a8479cd1d966bcd400e5def710:

- `usr/src/uts/intel/linuxkpi/Makefile`, blob a72b29656917454113a37ab901c63a843e9910cf: sets `FLAGS_DIR=$(UTSBASE)/common/io/linuxkpi`.
- `usr/src/uts/Makefile.uts`, blob 8588e636879327246131561fb3e79698d4ed1a1c: includes generated module flags and defines `COMPILE.tu = $(COMPILE.c) $(BASENAME_CPPFLAG)\"$(@F:%.o=%)\" $(DEPFLAGS) $(@:%.o=%.d)`.
- `usr/src/tools/build/gen-flags.sh`, blob 7aba02a03cb20d4dea826bb339465e7d1efe9f96: for linuxkpi sets HERE to the common LinuxKPI directory, sources common kflags.sh, then sources HERE/flags.sh.
- `usr/src/uts/common/io/linuxkpi/flags.sh`, blob ed62827ba7189dd2e761dd7a57640e7c2346dc9f: sets CFLAGS, CPPFLAGS and LDFLAGS but omits both BASENAME_CPPFLAG and DEPFLAGS.

Run #12's generated `linuxkpi.flags.mk` records both variables empty. The dmake invocation supplies DEPFLAGS=-MD -MF on the command line, so the depfile flags appear in GCC argv despite the generated empty DEPFLAGS. BASENAME_CPPFLAG has no override and remains empty; COMPILE.tu therefore emits the separate naked quoted object name. This is the root cause.

The two LinuxKPI .o/.d pairs were emitted in the partial outputs (lkpi_cpu.o 5,504 B/.d 29,011 B; lkpi_bitmap.o 6,432 B/.d 21,384 B), and the generic object/dep scanner reports 3/3 pairs structurally. However both associated GCC commands exited nonzero. These files are retained as failure evidence and are not accepted build outputs or native compile PASS.

## 5. Corrective source change

Add a new patch `0009-linuxkpi-ctf-basename-depfile-flags.patch` targeting only the existing common LinuxKPI `flags.sh`, adding the same source-level values already used by the drm_core CTF overlay:

```sh
BASENAME_CPPFLAG='-DKBUILD_BASENAME='
DEPFLAGS='-MD -MF'
```

Preserve patch 0008 unchanged. Patch 0009 becomes a second common overlay applied before A0 export. All A1-specific patches 0001–0007 remain unchanged. The source-pair host validator must run the pinned generator for both drm_core and linuxkpi, verify the exact generated flags and execute the exact pinned COMPILE.tu through argv capture for each. It must include a pristine negative control for LinuxKPI and a host-only compile/depfile smoke marked PASS_NON_NATIVE. The native dmake invocation still supplies its DEPFLAGS override, so the regression must prove both the generated source contract and the actual native override behavior.

## 6. Other status

- PCI Bus Master ownership/teardown remains P0 OPEN.
- DDI FMA initialization and PCI config access-error handling remain P0 OPEN.
- Physical attach/probe remains prohibited.
- No driver load, DMA operation, GPU submission, display/KMS, 2D, Mesa/3D, VA-API or CHUWI physical test occurred.

**Disposition:** RETRY-12 native FAILED. drm_core native CTF sub-target PASS; LinuxKPI compile FAIL; aggregate A0 NOT ACCEPTED; A1 NOT STARTED. Next qualification is RETRY-13 / attempt 14 after patch 0009, expanded host regression and full source-pair host PASS.
