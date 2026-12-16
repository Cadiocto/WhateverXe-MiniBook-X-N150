#!/usr/bin/env python3
"""Prove the source-blocker baseline passes and one omitted assertion is detected."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit("usage: test-source-blocker-omission-negative.py PRODUCTION_ROOT")
root = Path(sys.argv[1]).resolve()
source = root / "tests/check-source-blockers.py"
text = source.read_text(encoding="utf-8")

required = 'need("#include <sys/null.h>" in field_source, "kernel NULL header in HID field source")'
omitted_label = "kernel NULL header in HID field source"
if text.count(required) != 1:
    raise SystemExit("NEGATIVE_CONTROL_FIXTURE_MISMATCH")

# The unmodified checker must prove the current source and fixed registry pass
# before the omission mutant is created.
baseline = subprocess.run(
    [sys.executable, str(source), str(root)],
    text=True, capture_output=True, check=False,
)
baseline_output = baseline.stdout + baseline.stderr
if (baseline.returncode != 0 or
        "SOURCE_BLOCKER_ASSERTION_REGISTRY=PASS" not in baseline_output or
        "SOURCE_BLOCKER_REGRESSIONS=PASS" not in baseline_output or
        "SOURCE_BLOCKER_ASSERTION_REGISTRY=FAIL" in baseline_output):
    print("SOURCE_BLOCKER_BASELINE_EXIT=" + str(baseline.returncode), file=sys.stderr)
    print(baseline_output, file=sys.stderr)
    raise SystemExit("SOURCE_BLOCKER_NEGATIVE_CONTROL=FAIL baseline did not pass")
print("SOURCE_BLOCKER_BASELINE_EXIT=0")
print("SOURCE_BLOCKER_BASELINE=PASS")

# Exactly one mandatory assertion is removed in a temporary file outside the
# repository. The real source-blocker file is never edited.
mutant = text.replace(required, "# mandatory assertion intentionally omitted", 1)
with tempfile.TemporaryDirectory(prefix="source-blocker-omission-") as temp:
    path = Path(temp) / "check-source-blockers-mutant.py"
    path.write_text(mutant, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(path), str(root)],
        text=True, capture_output=True, check=False,
    )
    output = result.stdout + result.stderr
    registry_fail = [
        line for line in output.splitlines()
        if line == "SOURCE_BLOCKER_ASSERTION_REGISTRY=FAIL"
    ]
    missing = [
        line for line in output.splitlines()
        if line.startswith("SOURCE_BLOCKER_ASSERTION_MISSING=")
    ]
    unexpected = [
        line for line in output.splitlines()
        if line.startswith("SOURCE_BLOCKER_ASSERTION_UNEXPECTED=")
    ]
    unrelated_failure = any(
        line.startswith("FAIL ") or line.startswith("Traceback") or
        "patch manifest" in line.lower() and "mismatch" in line.lower()
        for line in output.splitlines()
    )
    expected_missing = "SOURCE_BLOCKER_ASSERTION_MISSING=" + omitted_label
    if (result.returncode == 0 or
            registry_fail != ["SOURCE_BLOCKER_ASSERTION_REGISTRY=FAIL"] or
            missing != [expected_missing] or unexpected or unrelated_failure):
        print("SOURCE_BLOCKER_MUTANT_EXIT=" + str(result.returncode), file=sys.stderr)
        print(output, file=sys.stderr)
        raise SystemExit("SOURCE_BLOCKER_NEGATIVE_CONTROL=FAIL mutant did not isolate the intended omission")
    print("SOURCE_BLOCKER_ASSERTION_OMITTED=" + omitted_label)
    print("SOURCE_BLOCKER_MUTANT_EXIT=" + str(result.returncode))
    print("SOURCE_BLOCKER_ASSERTION_REGISTRY=FAIL")
print("SOURCE_BLOCKER_NEGATIVE_CONTROL=PASS")
