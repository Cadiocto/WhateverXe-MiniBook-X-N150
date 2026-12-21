#!/usr/bin/env python3
"""Verify the committed source-level C/Rust FFI matrix; no target build is run."""
from __future__ import annotations
import json
from pathlib import Path
import sys

SCHEMA = "oi-intel-n150-c15-rust-ffi-source-contract/v1"
PINNED_COMMIT = "f65a9df3079f57a8479cd1d966bcd400e5def710"
EXPECTED_SYMBOLS = 143
EXPECTED_FUNCTIONS = 142

def verify(path: Path) -> dict:
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["schema"] == SCHEMA, "unexpected matrix schema"
    assert document["source_identity"]["commit"] == PINNED_COMMIT, "wrong upstream pin"
    entries = document["entries"]
    summary = document["summary"]
    names = [entry["name"] for entry in entries]
    assert len(entries) == EXPECTED_FUNCTIONS, "function row count"
    assert len(set(names)) == EXPECTED_FUNCTIONS, "duplicate function names"
    assert summary["c_function_prototypes"] == EXPECTED_FUNCTIONS
    assert summary["rust_binding_functions"] == EXPECTED_FUNCTIONS
    assert summary["rust_no_mangle_definitions"] == EXPECTED_FUNCTIONS
    assert summary["total_facade_symbols"] == EXPECTED_SYMBOLS
    assert summary["missing_c_names"] == []
    assert summary["missing_rust_binding_names"] == []
    assert summary["missing_rust_definition_names"] == []
    assert summary["argument_count_matches"] == EXPECTED_FUNCTIONS
    assert summary["argument_count_mismatches"] == []
    for entry in entries:
        c = entry["c"]
        binding = entry["rust_binding"]
        definition = entry["rust_definition"]
        count = entry["argument_count"]
        assert count["c"] == len(c["parameters"]), entry["name"]
        assert count["binding"] == len(binding["parameters"]), entry["name"]
        assert count["definition"] == len(definition["parameters"]), entry["name"]
        assert count["match"] is True, entry["name"]
        assert count["c"] == count["binding"] == count["definition"], entry["name"]
    global_symbol = document["globals"]
    assert global_symbol["c"]["declaration"] == "extern volatile uint32_t drm_debug;"
    assert global_symbol["rust_binding"]["declaration"] == "pub static mut drm_debug: u32;"
    assert "AtomicU32" in global_symbol["rust_definition"]["declaration"]
    assert document["gates"]["runtime_abi"] == "UNVERIFIED"
    assert document["gates"]["private_type_layout"] == "UNVERIFIED"
    assert document["gates"]["object_relocation_coverage"] == "BLOCKED"
    return {"functions": len(entries),
            "argument_count_matches": summary["argument_count_matches"],
            "facade_symbols_including_global": summary["total_facade_symbols"],
            "runtime_abi": document["gates"]["runtime_abi"],
            "private_type_layout": document["gates"]["private_type_layout"]}

def main() -> int:
    default = Path(__file__).resolve().parents[1] / "evidence/run012/c15-source-contract-matrix.json"
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    result = verify(path)
    print(json.dumps({"status": "PASS", **result}, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
