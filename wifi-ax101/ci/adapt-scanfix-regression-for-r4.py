#!/usr/bin/env python3
"""Adapt the recovered RUN107 textual RX checks to the verified RUN153 R4 contract."""
from __future__ import annotations
import hashlib
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scanfix_r4_contract import adapt_scan_regression_text  # noqa: E402


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit("usage: adapt-scanfix-regression-for-r4.py TEST_SCRIPT CONTRACT_MODULE")
    test_path = Path(sys.argv[1])
    module_path = Path(sys.argv[2])
    if not test_path.is_file() or not module_path.is_file():
        raise SystemExit("scan regression script or R4 contract module is missing")
    original = test_path.read_text(encoding="utf-8")
    adapted = adapt_scan_regression_text(original)
    module_dest = test_path.parent / "scanfix_r4_contract.py"
    test_path.write_text(adapted, encoding="utf-8")
    shutil.copyfile(module_path, module_dest)
    digest = hashlib.sha256(adapted.encode("utf-8")).hexdigest()
    module_digest = hashlib.sha256(module_dest.read_bytes()).hexdigest()
    print("SCANFIX_R4_TEST_ADAPTATION=PASS")
    print("SCANFIX_R4_TEST_SHA256=" + digest)
    print("SCANFIX_R4_CONTRACT_MODULE_SHA256=" + module_digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
