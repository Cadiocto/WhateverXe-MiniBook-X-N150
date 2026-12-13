# Release publication recovery — 2026-12-12

This file preserves the initial publication blocker as an audit record. It is
not a current declaration that the release cannot be published.

## Initial blocker (before Git Data bridge)

The local release workspace was an overlay, not a driver-repository Git clone.
A local clone attempt failed because the execution environment could not
resolve `github.com` (captured stderr: `CHUWI-PRODUCTION-GIT-CLONE.stderr`).
The first generated GitHub payload was stale and predates the final dynamic
fail-closed harness. It was rejected and never committed.

## Recovery path

The current release file set has been exported into a temporary, checksummed
transfer manifest. Each file is represented as base64 chunks with its local
Git blob SHA and file mode. The connected GitHub Git Data API is used to create
an overlay tree over the audited `touchpad-standalone` base tree; all changed
blobs are re-read from the created tree and compared against the local Git
blob SHA before a commit or ref update is allowed. Generated bootstrap
extraction output and compiled host binaries are excluded.

## Fixed release invariants

- Branch scope: `touchpad-standalone` only.
- Base HEAD: `b0b4b673e76bea832f2835e31624ec3af85a780`.
- Base tree: `4b984daa3a89ec5d7368d4aee421cec35cc7a29e`.
- PATCH 0025 SHA-256:
  `5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345`.
- Canonical manifest SHA-256:
  `7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c`.
- Pinned illumos target commit/tree remain immutable:
  `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` /
  `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.

No force push, ref rewrite, manual workflow dispatch, or second production run
is permitted. Build #40 must be triggered exactly once by the verified branch
push. If the branch HEAD changes before the ref update, abandon the stale
candidate and re-audit; do not overwrite another writer's commit.
