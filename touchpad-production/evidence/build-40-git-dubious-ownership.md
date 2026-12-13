# Production Build #40 — failure diagnosis and Git ownership fix

- Run: `48950097948`
- Commit: `a6bde5657b91f10a3a0ef8880a79fdbd0cf74bb2`
- Workflow: `444050016`
- Event: `push`
- Terminal conclusion: `failure`
- Artifact: `16607225959`, `chuwi-touchpad-production-48950097948`
- Artifact SHA-256: `5c8ae28b422ce84e5c0b4e80e0927068bccac9a76611dea66851de159f9580a9`

The 25-patch host preflight passed. The OpenIndiana 202610-build VM started and the prepare step installed the requested build dependencies successfully. The production runner then failed before nightly, on its first target-repository Git access:

`fatal: detected dubious ownership in repository at '/home/runner/work/WhateverXe-MiniBook-X-N150/WhateverXe-MiniBook-X-N150/touchpad-production-preflight/illumos-gate'`

The source checkout was created by the Ubuntu host runner and exposed to OpenIndiana through sshfs under another UID. This is a Git trust-boundary failure, not a kernel source, PATCH 0025, DesignWare or LPSS compile failure. No nightly exit code exists because nightly did not start.

The Build #41 correction is narrowly scoped: register only the exact, already verified `$TARGET` as `safe.directory` in the OpenIndiana guest global Git config before the first `git -C "$TARGET"`; persist guest identity/ownership/safe-directory diagnostics; verify exact HEAD/tree/shallow state. No wildcard, chown, chmod, reclone, reset, kernel change or ABI change is used.

A dynamic ownership regression uses two disposable foreign-owned Git repositories: one exact path is whitelisted and becomes usable; the other remains rejected. The test does not alter the actual checkout.

