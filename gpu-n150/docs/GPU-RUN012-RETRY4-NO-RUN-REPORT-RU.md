# GPU-RUN012 — RETRY-4 request publication did not trigger Actions

**Дата:** 23 декабря 2026 г., 22:15 UTC+5 (17:15 UTC)  
**Branch:** agent/oi-intel-n150-gpu  
**Request commit:** c05ea0961da13052d8a7239cbd576b630bebcd63  
**Request path:** gpu-n150/ci/requests/run012-a01-retry-4.json  
**Request ID:** RUN012-A01-OWNER-GO-RETRY-4  
**Logical attempt:** 5  
**Approved parent:** 2b9eb4bab6c715549b75998c36b2a1c11855bb3a

## Finding

The request commit added only the required new request file and used the exact approved parent. However, the commit message was created with [skip ci]. GitHub commit workflow-run lookup for the exact request SHA and push event returned an empty list. No A0/A1 workflow run was created.

RETRY-4 is preserved as an immutable published request. It is not edited, force-pushed, replayed or described as a started run.

## Recovery

A new RETRY-5 / logical attempt 6 is being prepared:
- advance request constants and ID/path;
- add a matching pending template;
- add the new dedicated workflow path;
- update live journals;
- create a new single-file request commit whose message does not contain [skip ci] or [ci skip];
- verify that GitHub Actions creates a run whose head SHA exactly matches the new request commit.

The host test correction remains unchanged. The full host suite still has NOT RUN for the corrected code. KVM, guest, native A0/A1 and all later runtime/hardware qualification remain NOT RUN.

## Published journal commits

- 5e2e97d438260135d079b28817128f8bfb606355 — root state records exact skip-marker cause and recovery.
- bc88246d848fde05a00f622f9de8751824bf9411 — current-state recovery record.

No native build, guest operation, driver load/attach or physical hardware operation occurred.
