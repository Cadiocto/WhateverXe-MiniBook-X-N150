#!/usr/bin/env python3
"""Strict source-level validator for the pinned C/Rust FFI source matrix v2.

This checks the committed source evidence only. It does not claim object,
relocation, target-link, runtime ABI or private-layout qualification.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA = "oi-intel-n150-c15-rust-ffi-source-contract/v2"
PINNED_REPOSITORY = "isoriano1968/illumos-drm"
PINNED_COMMIT = "f65a9df3079f57a8479cd1d966bcd400e5def710"
PINNED_TREE = "5b76c9ffaa7515e765dc6e778c56b5c35d144f21"
DDI_REVISION = "e82e75d406275cb4a0bf5c23e294d87c37a9a96c"
EXPECTED_SYMBOLS = 143
EXPECTED_FUNCTIONS = 142
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def need(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def require_text(value: Any, label: str) -> str:
    need(type(value) is str and bool(value.strip()), label + " must be non-empty text")
    return value


def require_blob(value: Any, label: str) -> str:
    need(type(value) is str and HEX40.fullmatch(value) is not None,
         label + " must be a 40-character Git blob id")
    return value


def require_source_descriptor(value: Any, label: str) -> None:
    need(type(value) is dict, label + " must be an object")
    need(set(value) == {"path", "blob", "declaration"}, label + " field set")
    path = require_text(value["path"], label + ".path")
    need(path.startswith("usr/src/"), label + ".path must be source-bound")
    require_blob(value["blob"], label + ".blob")
    require_text(value["declaration"], label + ".declaration")


def pinned_record(filename: str, expected_id: str) -> dict:
    """Compare each input to its reviewed source record, including argument types."""
    evidence_dir = Path(__file__).resolve().parents[1] / "evidence/run012"
    data = (evidence_dir / filename).read_bytes()
    prefix = b"blob %d" % len(data) + bytes([0])
    actual = hashlib.sha1(prefix + data, usedforsecurity=False).hexdigest()
    need(actual == expected_id, filename + " Git blob mismatch")
    return json.loads(data)


def compare_records(document: dict) -> None:
    evidence = document["evidence_sources"]
    c_id = "03aea9eacda6e23c916a8cfa5234ac26d4c0b20b"
    rust_id = "b24736b37633d75ab2e70022f359456a10809e39"
    need(evidence["c_header_prototype_matrix_blob"] == c_id, "wrong C record")
    need(evidence["binding_source_matrix_blob"] == rust_id, "wrong Rust record")
    c = pinned_record("c15-c-prototypes.json", c_id)
    rust = pinned_record("c15-rust-bindings-definitions.json", rust_id)
    need(c["source_identity"] == rust["source_identity"] == document["source_identity"],
         "different source revisions")
    need(evidence["c_headers"] == c["source_file_blobs"], "C source list")
    need(evidence["rust_sources"] == rust["source_files"], "Rust source list")
    cs = {r["name"]: r for r in c["entries"]}
    rs = {r["name"]: r for r in rust["entries"]}
    need(cs.keys() == rs.keys() == {r["name"] for r in document["entries"]},
         "different function sets")
    for row in document["entries"]:
        name = row["name"]
        need(dict(name=name, **row["c"]) == cs[name], name + " C signature")
        for side in ("binding", "definition"):
            saved = rs[name][side]
            expected = dict(path=saved["path"], line=saved["line"],
                            parameters=saved["args"], return_type=saved["ret"])
            need(row["rust_" + side] == expected, name + " Rust " + side)
    g = document["globals"]
    need(dict(name="drm_debug", **g["c"]) == c["global"], "C global source")
    for side in ("binding", "definition"):
        source = rust["global"][side + "_path"]
        descriptor = g["rust_" + side]
        need(descriptor["path"] == source and
             descriptor["blob"] == rust["source_files"][source]["blob"],
             "Rust global source " + side)
    need(g["rust_definition"]["declaration"] == rust["global"]["definition"],
         "Rust global definition changed")


def verify(path: Path) -> dict:
    document = json.loads(path.read_text(encoding="utf-8"))
    need(type(document) is dict, "matrix root must be an object")
    need(set(document) == {
        "schema", "source_identity", "summary", "globals",
        "external_dependencies", "evidence_sources", "limitations",
        "gates", "entries"
    }, "matrix v2 top-level field set")
    need(document["schema"] == SCHEMA, "unexpected matrix schema; v2 is required")

    identity = document["source_identity"]
    need(type(identity) is dict and set(identity) == {"repository", "commit", "tree"},
         "source identity field set")
    need(identity["repository"] == PINNED_REPOSITORY, "wrong upstream repository")
    need(identity["commit"] == PINNED_COMMIT, "wrong upstream commit")
    need(identity["tree"] == PINNED_TREE, "wrong upstream tree")

    summary = document["summary"]
    expected_summary_keys = {
        "c_function_prototypes", "rust_binding_functions",
        "rust_no_mangle_definitions", "global_facade_symbol",
        "total_facade_symbols", "missing_c_names",
        "missing_rust_binding_names", "missing_rust_definition_names",
        "duplicate_names", "argument_count_matches",
        "argument_count_mismatches"
    }
    need(type(summary) is dict and set(summary) == expected_summary_keys,
         "summary field set")
    for key in ("c_function_prototypes", "rust_binding_functions",
                "rust_no_mangle_definitions", "total_facade_symbols",
                "argument_count_matches"):
        need(type(summary[key]) is int, "summary." + key + " must be integer")
    need(summary["c_function_prototypes"] == EXPECTED_FUNCTIONS, "C prototype count")
    need(summary["rust_binding_functions"] == EXPECTED_FUNCTIONS, "Rust binding count")
    need(summary["rust_no_mangle_definitions"] == EXPECTED_FUNCTIONS, "Rust definition count")
    need(summary["total_facade_symbols"] == EXPECTED_SYMBOLS, "facade symbol count")
    need(summary["global_facade_symbol"] == "drm_debug", "global facade symbol")
    for key in ("missing_c_names", "missing_rust_binding_names",
                "missing_rust_definition_names", "argument_count_mismatches"):
        need(type(summary[key]) is list and summary[key] == [], "summary." + key)
    duplicate_names = summary["duplicate_names"]
    need(type(duplicate_names) is dict and
         set(duplicate_names) == {"c", "rust_bindings", "rust_definitions"},
         "duplicate_names field set")
    need(all(type(v) is list and not v for v in duplicate_names.values()),
         "duplicate source names")
    need(summary["argument_count_matches"] == EXPECTED_FUNCTIONS,
         "argument-count match total")

    entries = document["entries"]
    need(type(entries) is list and len(entries) == EXPECTED_FUNCTIONS,
         "function row count")
    names = []
    for index, entry in enumerate(entries):
        label = "entries[" + str(index) + "]"
        need(type(entry) is dict and set(entry) == {
            "name", "c", "rust_binding", "rust_definition", "argument_count"
        }, label + " field set")
        name = require_text(entry["name"], label + ".name")
        names.append(name)
        for side in ("c", "rust_binding", "rust_definition"):
            descriptor = entry[side]
            fields = {"path", "line", "return_type", "parameters"}
            if side == "c":
                fields.add("prototype")
            need(type(descriptor) is dict and set(descriptor) == fields,
                 label + "." + side + " field set")
            require_text(descriptor["path"], label + "." + side + ".path")
            need(descriptor["path"].startswith("usr/src/"),
                 label + "." + side + " path is not source-bound")
            need(type(descriptor["line"]) is int and descriptor["line"] > 0,
                 label + "." + side + ".line")
            if side == "c":
                require_text(descriptor["prototype"], label + ".c.prototype")
            require_text(descriptor["return_type"], label + "." + side + ".return_type")
            parameters = descriptor["parameters"]
            need(type(parameters) is list and
                 all(type(parameter) is str and parameter.strip() for parameter in parameters),
                 label + "." + side + ".parameters")
        counts = entry["argument_count"]
        need(type(counts) is dict and set(counts) == {
            "c", "binding", "definition", "match"
        }, label + ".argument_count field set")
        for side in ("c", "binding", "definition"):
            need(type(counts[side]) is int and counts[side] >= 0,
                 label + ".argument_count." + side)
            descriptor_side = {
                "c": "c", "binding": "rust_binding", "definition": "rust_definition"
            }[side]
            need(counts[side] == len(entry[descriptor_side]["parameters"]),
                 label + " parameter count disagrees with " + descriptor_side)
        need(type(counts["match"]) is bool and counts["match"] is True,
             label + ".argument_count.match")
        need(counts["c"] == counts["binding"] == counts["definition"],
             label + " argument counts diverge")

    need(len(set(names)) == EXPECTED_FUNCTIONS, "duplicate function names")

    globals_doc = document["globals"]
    need(type(globals_doc) is dict and set(globals_doc) == {
        "c", "rust_binding", "rust_definition", "status"
    }, "global field set")
    require_source_descriptor(globals_doc["c"], "globals.c")
    require_source_descriptor(globals_doc["rust_binding"], "globals.rust_binding")
    require_source_descriptor(globals_doc["rust_definition"], "globals.rust_definition")
    need(globals_doc["c"]["declaration"] == "extern volatile uint32_t drm_debug;",
         "C drm_debug declaration changed")
    need(globals_doc["rust_binding"]["declaration"] == "pub static mut drm_debug: u32;",
         "Rust binding declaration changed")
    need("AtomicU32" in globals_doc["rust_definition"]["declaration"],
         "Rust drm_debug definition must retain AtomicU32 marker")
    require_text(globals_doc["status"], "globals.status")

    external = document["external_dependencies"]
    need(type(external) is dict and set(external) == {
        "ddi_repository", "pinned_revision", "status", "impact"
    }, "external dependency field set")
    need(external["ddi_repository"] == "https://code.aopc.cloud/illumos/illumos-ddi.git",
         "pinned DDI repository")
    need(external["pinned_revision"] == DDI_REVISION, "pinned DDI revision")
    need(external["status"] == "NOT_MATERIALIZED_IN_THIS_AUDIT",
         "DDI materialization status")
    require_text(external["impact"], "external_dependencies.impact")

    evidence = document["evidence_sources"]
    need(type(evidence) is dict and set(evidence) == {
        "c_headers", "rust_sources", "binding_source_matrix_blob",
        "c_header_prototype_matrix_blob"
    }, "evidence source field set")
    for group in ("c_headers", "rust_sources"):
        need(type(evidence[group]) is dict and bool(evidence[group]),
             "evidence_sources." + group)
        for source_path, blob in evidence[group].items():
            need(type(source_path) is str and source_path.startswith("usr/src/"),
                 "evidence source path")
            if group == "rust_sources":
                need(type(blob) is dict and set(blob) == {"blob"},
                     "Rust source record must have only a blob field")
                blob = blob["blob"]
            require_blob(blob, "evidence source blob")
    require_blob(evidence["binding_source_matrix_blob"], "binding source matrix blob")
    require_blob(evidence["c_header_prototype_matrix_blob"], "C header prototype matrix blob")

    compare_records(document)

    limitations = document["limitations"]
    need(type(limitations) is list and limitations and
         all(type(item) is str and item.strip() for item in limitations),
         "limitations must remain explicit")
    gates = document["gates"]
    need(type(gates) is dict and set(gates) == {
        "abi_review", "runtime_abi", "private_type_layout",
        "object_relocation_coverage", "final_link_identity"
    }, "gate field set")
    need(gates == {
        "abi_review": "REQUIRED",
        "runtime_abi": "UNVERIFIED",
        "private_type_layout": "UNVERIFIED",
        "object_relocation_coverage": "BLOCKED",
        "final_link_identity": "UNVERIFIED",
    }, "ABI gate states must not be self-promoted")

    return {
        "functions": len(entries),
        "argument_count_matches": summary["argument_count_matches"],
        "facade_symbols_including_global": summary["total_facade_symbols"],
        "runtime_abi": gates["runtime_abi"],
        "private_type_layout": gates["private_type_layout"],
    }


def main() -> int:
    default = Path(__file__).resolve().parents[1] / "evidence/run012/c15-source-contract-matrix.json"
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    result = verify(path)
    print(json.dumps({"status": "PASS", **result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
