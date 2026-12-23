#!/usr/bin/env python3
"""Fail-closed pairing checks for native C object and compiler dep-info files."""
from __future__ import annotations

from pathlib import Path
import os
from typing import Iterable


def _names(paths: Iterable[str | Path], suffix: str) -> tuple[set[str], list[str]]:
    seen: set[str] = set()
    bad: list[str] = []
    duplicates: list[str] = []
    for value in paths:
        name = Path(value).as_posix()
        if not name.endswith(suffix):
            bad.append(name)
        if name in seen:
            duplicates.append(name)
        seen.add(name)
    return seen, sorted(set(bad + duplicates))


def check_pair_names(object_paths: Iterable[str | Path], depfile_paths: Iterable[str | Path]) -> dict:
    """Require exact one-to-one sibling pairs: foo.o <-> foo.d."""
    objects, bad_objects = _names(object_paths, ".o")
    depfiles, bad_depfiles = _names(depfile_paths, ".d")
    expected_depfiles = {Path(name).with_suffix(".d").as_posix() for name in objects}
    expected_objects = {Path(name).with_suffix(".o").as_posix() for name in depfiles}
    missing_depfiles = sorted(expected_depfiles - depfiles)
    orphan_depfiles = sorted(depfiles - expected_depfiles)
    orphan_objects = sorted(objects - expected_objects)
    errors = []
    if not objects:
        errors.append("no object files found")
    if not depfiles:
        errors.append("no dependency files found")
    if bad_objects:
        errors.append("invalid or duplicate object paths")
    if bad_depfiles:
        errors.append("invalid or duplicate dependency paths")
    if missing_depfiles:
        errors.append("object files missing dependency partners")
    if orphan_depfiles:
        errors.append("orphan dependency files")
    if orphan_objects:
        errors.append("orphan object files")
    return {
        "result": "PASS" if not errors else "FAIL",
        "object_count": len(objects),
        "depfile_count": len(depfiles),
        "pair_count": len(objects & expected_objects),
        "missing_depfiles": missing_depfiles,
        "orphan_depfiles": orphan_depfiles,
        "orphan_objects": orphan_objects,
        "invalid_or_duplicate_objects": bad_objects,
        "invalid_or_duplicate_depfiles": bad_depfiles,
        "errors": errors,
    }


def scan_tree(root: Path) -> dict:
    """Pair all .o/.d beneath root and reject symlinks and empty artifacts."""
    if not root.is_dir():
        return {
            "result": "FAIL", "object_count": 0, "depfile_count": 0, "pair_count": 0,
            "missing_depfiles": [], "orphan_depfiles": [], "orphan_objects": [],
            "invalid_or_duplicate_objects": [], "invalid_or_duplicate_depfiles": [],
            "symlink_objects": [], "symlink_depfiles": [],
            "empty_objects": [], "empty_depfiles": [],
            "errors": ["object output root is missing"],
        }
    objects = sorted(root.rglob("*.o"))
    depfiles = sorted(root.rglob("*.d"))
    base = check_pair_names((p.relative_to(root) for p in objects),
                            (p.relative_to(root) for p in depfiles))
    symlink_objects = sorted(p.relative_to(root).as_posix() for p in objects if p.is_symlink())
    symlink_depfiles = sorted(p.relative_to(root).as_posix() for p in depfiles if p.is_symlink())
    empty_objects = sorted(p.relative_to(root).as_posix() for p in objects
                           if not p.is_symlink() and (not p.is_file() or p.stat().st_size == 0))
    empty_depfiles = sorted(p.relative_to(root).as_posix() for p in depfiles
                            if not p.is_symlink() and (not p.is_file() or p.stat().st_size == 0))
    extra_errors = []
    if symlink_objects:
        extra_errors.append("symlink object files are forbidden")
    if symlink_depfiles:
        extra_errors.append("symlink dependency files are forbidden")
    if empty_objects:
        extra_errors.append("empty or non-regular object files")
    if empty_depfiles:
        extra_errors.append("empty or non-regular dependency files")
    errors = list(base["errors"]) + extra_errors
    base.update({
        "result": "PASS" if not errors else "FAIL",
        "symlink_objects": symlink_objects,
        "symlink_depfiles": symlink_depfiles,
        "empty_objects": empty_objects,
        "empty_depfiles": empty_depfiles,
        "errors": errors,
    })
    return base


def check_link_object_inputs(argv: Iterable[str], cwd: str | Path,
                            inventory_paths: Iterable[str | Path], module_prefix: str) -> dict:
    """Require the linker's .o arguments to equal this module's complete fresh object set."""
    cwd_path = Path(cwd)
    linked: list[str] = []
    unresolved: list[str] = []
    for value in argv:
        if not str(value).endswith(".o"):
            continue
        candidate = Path(value)
        if not candidate.is_absolute():
            candidate = cwd_path / candidate
        normalized = Path(os.path.normpath(candidate.as_posix())).as_posix()
        marker = "/usr/src/uts/intel/"
        if marker not in normalized:
            unresolved.append(str(value))
            continue
        linked.append(normalized.split(marker, 1)[1])
    expected_all = {Path(value).as_posix() for value in inventory_paths}
    expected = {value for value in expected_all
                if value.startswith(module_prefix) and value.endswith(".o")}
    linked_set = set(linked)
    duplicates = sorted(value for value in linked_set if linked.count(value) > 1)
    untracked = sorted(linked_set - expected_all)
    wrong_module = sorted((linked_set & expected_all) - expected)
    missing = sorted(expected - linked_set)
    extra = sorted(linked_set - expected)
    errors = []
    if not expected:
        errors.append("no expected object inputs for module")
    if unresolved:
        errors.append("linker object arguments cannot be mapped to the pinned source tree")
    if duplicates:
        errors.append("duplicate object arguments")
    if untracked:
        errors.append("linker references objects outside the collected inventory")
    if wrong_module:
        errors.append("linker references objects belonging to another module")
    if missing:
        errors.append("one or more collected objects were not linked")
    if extra:
        errors.append("one or more unexpected objects were linked")
    return {
        "result": "PASS" if not errors else "FAIL",
        "module_prefix": module_prefix,
        "expected_count": len(expected),
        "linked_count": len(linked),
        "missing": missing,
        "extra": extra,
        "untracked": untracked,
        "wrong_module": wrong_module,
        "duplicates": duplicates,
        "unresolved": unresolved,
        "errors": errors,
    }
