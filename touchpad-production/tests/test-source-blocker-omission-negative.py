#!/usr/bin/env python3
"""Prove the source-blocker registry fails when a required assertion is omitted."""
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
if text.count(required) != 1:
    raise SystemExit("NEGATIVE_CONTROL_FIXTURE_MISMATCH")
mutant = text.replace(required, "# mandatory assertion intentionally omitted", 1)
with tempfile.TemporaryDirectory(prefix="source-blocker-omission-") as temp:
    path = Path(temp) / "check-source-blockers-mutant.py"
    path.write_text(mutant, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(path), str(root)],
        text=True, capture_output=True, check=False,
    )
    output = result.stdout + result.stderr
    if result.returncode == 0 or "SOURCE_BLOCKER_ASSERTION_REGISTRY=FAIL" not in output:
        print(output, file=sys.stderr)
        raise SystemExit("SOURCE_BLOCKER_NEGATIVE_CONTROL=FAIL")
print("SOURCE_BLOCKER_NEGATIVE_CONTROL=PASS")
