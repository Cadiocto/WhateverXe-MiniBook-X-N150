# RETRY-13 native prepare failure — isolated Python import root cause

**UTC:** 2026-12-24T19:15:42Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Request:** `4d186929c506774285901ccae2cf848bcd70134d`  
**Approved parent:** `5188cdea9285ec8a11495b62ef8baef002c721cd`  
**Native run:** [51650728722](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650728722)

## Result

The native workflow ended FAILURE before a guest was created. Steps 1–7 passed, including request/Owner authorization validation, QEMU runtime installation and actual KVM-only preflight. Step 8 failed during `prepare_a01.py`; steps 9–14 (VM, native build, actual-VM KVM check, independent inspections, final seal and native object/ELF artifact) were skipped.

## Exact root cause

`prepare_a01.py` launches source-pair replay as:

```text
/usr/bin/python3 -I -B gpu-n150/ci/stage_pair.py ...
```

`stage_pair.py` imported its sibling helper with a normal `from ctf_flags_validation import verify_ctf_flags_pipeline`. Python isolated mode `-I` intentionally omits the script directory from the import search path, so the import failed:

```text
ModuleNotFoundError: No module named 'ctf_flags_validation'
```

The same script passed in the host workflow without `-I`, which is why the strict host qualification did not expose this mismatch. No A0/A1 source export or target compilation was started by native Run #13.

## KVM / evidence

- QEMU: 8.2.2, binary SHA-256 `774bfda7b6e41beece5b3abff3568b08b268e0df126eb3b301c1d533a25f2510`.
- KVM API version: 12.
- QEMU KVM-only smoke: PASS; QMP KVM: PASS; TCG fallback forbidden.
- Request authorization/ancestry validation: PASS.
- Artifact `17793712981`, 15,319 bytes; outer SHA-256 `8994fc3f2d253cb7eec42751e2d5fa18e7a3efe2430a9c8473bd6eed6d32db6a` matches GitHub. All 27 internal SHA256SUMS entries pass.
- Final status: `FAIL_OR_INCOMPLETE`; acceptance NOT RUN; VM skipped; no OpenIndiana native compile is claimed.

## Fix / regression test

The corrected `stage_pair.py` inserts only its own resolved directory (`Path(__file__).resolve().parent`) into `sys.path` before importing the sibling CTF validator. This is explicit source-controlled lookup and remains compatible with `python -I`; it does not depend on PYTHONPATH, CWD, user site-packages or network access. New A01 host test launches `stage_pair.py --help` with `[sys.executable, "-I", "-B", ...]` and checks exit code 0.

The import fix changes the exact `stage_pair.py` SHA-256 to `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`. Its contract and template are advanced to RETRY-14 / attempt 15; RETRY-13 request file remains immutable.

## Next

Strict host-only Run #26 must pass the new isolated-import test, all source-tree pins, three CTF PASS_NON_NATIVE controls, manifests and complete reverse proof. Then create a fresh exact-parent one-file RETRY-14 request using the same existing Owner authorization IDs. No native guest before that PASS.

**Safety:** PCI Bus Master and DDI FMA P0 remain OPEN. Physical attach/probe not run. Driver load, KMS/2D/3D/VA-API, installer and CHUWI qualification not tested.
