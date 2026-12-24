# RETRY-14 preparation — strict host Run #26 and RETRY-13 native prepare failure

**UTC:** 2026-12-24T19:20:04Z  
**Branch HEAD:** `4a6cbdf1a01044d242d2c8b4c755dd9784438de5`

Run [51651258134](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651258134) completed SUCCESS in strict `INPUTS_ONLY` mode. The isolated-import regression executes `stage_pair.py --help` with `python -I -B` and passed. Nine unittest groups totaled **58/58**. Ten source tree OIDs, 22 changed paths, all three CTF target controls and full reverse proof passed.

- A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`.
- A0 1,579 files / SHA `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- A1 1,594 files / SHA `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`.
- `stage_pair.py` SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- Artifact `17794103388`, 154,495 B, outer SHA `9769dffe26ccf8e1106c5bb2c7550ab3e806a50480c62e9d27e4ac6d24dda308` matches GitHub. 15 files. Both SHA manifests independently recomputed from extracted bytes.

CTF targets are PASS_NON_NATIVE only, not OpenIndiana native outputs or KMOD acceptance.

Immutable RETRY-13 request commit `4d186929c506774285901ccae2cf848bcd70134d`; native Run [51650728722](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650728722) FAILED at prepare before VM step 9. Request authorization and QEMU/KVM preflight passed. `python3 -I -B .../stage_pair.py` failed with `ModuleNotFoundError: ctf_flags_validation` because isolated mode omitted script directory. No guest/A0/A1 build, post-VM KVM or independent inspection ran. Artifact `17793712981`, 15,319 B, SHA `8994fc3f2d253cb7eec42751e2d5fa18e7a3efe2430a9c8473bd6eed6d32db6a`; all 27 inner SHA entries passed.

Current fix adds only `Path(__file__).resolve().parent` to `sys.path` before importing the sibling validator. Isolated-mode regression passed in Run #26. RETRY-14 / attempt 15 uses `gpu-n150/ci/requests/run012-a01-retry-14.json`; its immutable request is not yet created and must be a one-file exact-parent commit.

**Safety:** PCI Bus Master/DDI FMA P0 remain OPEN. No physical attach/probe. KMS, 2D, 3D, VA-API, installer and CHUWI physical qualification remain NOT TESTED.
