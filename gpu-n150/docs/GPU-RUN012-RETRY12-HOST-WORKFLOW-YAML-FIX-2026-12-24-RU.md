# GPU-RUN012 — host-only workflow run 8 failed before runner; YAML artifact path fixed

Timestamp UTC: 2026-12-24T10:26:16Z  
Branch: agent/oi-intel-n150-gpu  
Branch HEAD before this report: 4279c22d10dc3a075f2972717d952216d60dccb2  
Run: 51565000549  
Trigger commit: 03f0b4508d37d2a9c936af3d80b2f5295a7971f5  
Workflow: .github/workflows/oi-n150-stage-pair-discovery.yml

## Observed failure

Run 51565000549 completed with conclusion FAILURE, but the GitHub Actions jobs endpoint returned `total_count=0`, and the artifacts endpoint returned `total_count=0`. It was rejected before a runner/job was created. Therefore none of the 51+ host tests, CTF generator checks or source staging commands ran. This was not a compiler or source-pair test failure. No OpenIndiana guest was started.

## Exact workflow syntax defect

The workflow's `upload-artifact` step had a malformed block:

```yaml
          path: |
${{ runner.temp }}/stage-pair-discovery/INPUTS.json
            ${{ runner.temp }}/stage-pair-discovery/A0.sha256
```

The first entry had lost its indentation and was at column zero, invalidating the YAML workflow definition.

## Correction published

The first path line is now indented consistently with all following entries. The corrected artifact list retains:
- stage-pair INPUTS receipt;
- A0/A1 source manifests;
- `ctf-flags-validation.json`;
- full stage-pair log and all host test logs.

A preflight step was added before host qualification:

```sh
ruby -e 'require "yaml"; YAML.load_file(".github/workflows/oi-n150-stage-pair-discovery.yml")'
```

This makes the checked-in host workflow validate its own YAML syntax before tests start. GitHub itself must still parse the workflow to create this job.

Corrected workflow blob: `9c30023c83619f838983385f0f80a3c2832ba442`. The branch HEAD before this journal checkpoint was `4279c22d10dc3a075f2972717d952216d60dccb2`.

## Next gate

Publish one non-skip workflow-only update to trigger exactly one host-only no-VM run. Require a real job, the YAML parse step, all existing host unit tests, py_compile, bash syntax, exact source-pair A0/A1 exports, generated CTF flags/argv positive and negative checks, A1 final tree and full reverse proof. Do not create the immutable RETRY-12 native request until the host-only run is a complete PASS.

No native guest or physical GPU action was performed. PCI Bus Master ownership/teardown remains unresolved P0; physical attach/probe is not permitted.
