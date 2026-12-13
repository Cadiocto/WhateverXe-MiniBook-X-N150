#!/usr/bin/env python3
"""Static lock-discipline regression for the production LPSS source.

This inspects the actual kernel C source.  It intentionally does not emulate
Solaris mutexes or claim to be a concurrent runtime test.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

DEFAULT_SOURCE = Path(
    "usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c"
)


def function_body(source: str, function_name: str) -> str:
    match = re.search(
        r"(?m)^\s*(?:static\s+)?(?:[A-Za-z_][\w\s\*]*?)\b"
        + re.escape(function_name)
        + r"\s*\([^;]*?\)\s*\{",
        source,
        re.S,
    )
    if not match:
        raise ValueError(f"function not found: {function_name}")
    start = source.find("{", match.start())
    depth = 0
    i = start
    state = "code"
    while i < len(source):
        c = source[i]
        n = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if c == "'":
                state = "char"
            elif c == '"':
                state = "string"
            elif c == "/" and n == "*":
                state = "block_comment"
                i += 1
            elif c == "/" and n == "/":
                state = "line_comment"
                i += 1
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return source[start + 1:i]
        elif state in ("string", "char"):
            if c == "\\":
                i += 1
            elif (state == "string" and c == '"') or (state == "char" and c == "'"):
                state = "code"
        elif state == "block_comment":
            if c == "*" and n == "/":
                state = "code"
                i += 1
        elif state == "line_comment":
            if c == "\n":
                state = "code"
        i += 1
    raise ValueError(f"unterminated function: {function_name}")


def strip_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)


def block_after(text: str, needle: str) -> str:
    pos = text.find(needle)
    if pos < 0:
        raise ValueError(f"block anchor not found: {needle}")
    start = text.find("{", pos)
    depth = 0
    i = start
    state = "code"
    while i < len(text):
        c = text[i]
        n = text[i + 1] if i + 1 < len(text) else ""
        if state == "code":
            if c == '"': state = "string"
            elif c == "'": state = "char"
            elif c == "/" and n == "*": state = "block"; i += 1
            elif c == "/" and n == "/": state = "line"; i += 1
            elif c == "{": depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return text[start + 1:i]
        elif state in ("string", "char"):
            if c == "\\": i += 1
            elif (state == "string" and c == '"') or (state == "char" and c == "'"): state = "code"
        elif state == "block":
            if c == "*" and n == "/": state = "code"; i += 1
        elif state == "line":
            if c == "\n": state = "code"
        i += 1
    raise ValueError(f"unterminated block after: {needle}")


def checks(source: str) -> list[tuple[str, bool, str]]:
    clean = strip_comments(source)
    try:
        snapshot_type = re.search(
            r"typedef\s+struct\s+lpss_api_diag_snapshot\s*\{(.*?)\}\s*lpss_api_diag_snapshot_t\s*;",
            clean,
            re.S,
        )
        logger = function_body(clean, "lpss_log_api_reject")
        transfer = function_body(clean, "lpss_i2c_transfer")
        recovery = function_body(clean, "lpss_reinitialize_locked")
    except ValueError as exc:
        return [("source-structure", False, str(exc))]

    try:
        locked = function_body(clean, "lpss_capture_api_diag_snapshot_locked")
        capture = function_body(clean, "lpss_capture_api_diag_snapshot")
        not_ready = block_after(transfer, "if (!sc->sc_ready || sc->sc_suspended)")
    except ValueError:
        # Preserve precise negative-control diagnostics against the previous
        # implementation instead of treating absent snapshot helpers as the
        # only reason the known race is detected.
        try:
            old_not_ready = block_after(transfer, "if (!sc->sc_ready || sc->sc_suspended)")
            old_unlock = old_not_ready.find("mutex_exit(&sc->sc_mutex)")
            old_after_unlock = old_not_ready[old_unlock:] if old_unlock >= 0 else old_not_ready
        except ValueError:
            old_after_unlock = transfer
        return [
            ("snapshot-helper-missing", False, "locked snapshot/wrapper are absent"),
            ("legacy-logger-reads-shared-state", not ("sc->sc_exec_cfg" in logger or "sc->sc_ready" in logger or "sc->sc_suspended" in logger),
             "previous logger dereferences sc_exec_cfg/readiness without taking sc_mutex"),
            ("legacy-transfer-rereads-suspended-after-unlock", "sc->sc_suspended" not in old_after_unlock,
             "previous not-ready branch reads sc_suspended after mutex_exit"),
        ]

    lines: list[tuple[str, bool, str]] = []
    fields = ["instance", "ready", "suspended", "max_write", "max_read",
              "tx_fifo_depth", "rx_fifo_depth", "poll_budget"]
    fields_ok = snapshot_type is not None and all(
        re.search(r"\b" + name + r"\s*;", snapshot_type.group(1))
        for name in fields
    )
    lines.append(("snapshot-has-all-diagnostic-fields", fields_ok,
                  "instance/ready/suspended/max/fifo/poll"))

    lock_assert = "ASSERT(MUTEX_HELD(&sc->sc_mutex));" in locked
    copy_ok = all(
        f"snapshot->{name} = sc->" in locked
        for name in ("instance", "ready", "suspended")
    ) and all(
        f"snapshot->{name} = sc->sc_exec_cfg." in locked
        for name in ("max_write", "max_read", "tx_fifo_depth", "rx_fifo_depth", "poll_budget")
    )
    lines.append(("shared-state-copied-in-locked-snapshot", lock_assert and copy_ok,
                  "ASSERT(MUTEX_HELD) plus all required field copies"))

    wrapper_ok = (
        "ASSERT(!MUTEX_HELD(&sc->sc_mutex));" in capture
        and capture.find("mutex_enter(&sc->sc_mutex)") < capture.find("lpss_capture_api_diag_snapshot_locked")
        and capture.find("lpss_capture_api_diag_snapshot_locked") < capture.find("mutex_exit(&sc->sc_mutex)")
    )
    lines.append(("unlocked-capture-wrapper-locks-exactly-once", wrapper_ok,
                  "assert-not-held -> enter -> locked-copy -> exit"))

    logger_ok = (
        "lpss_api_diag_snapshot_t *sc" not in clean
        and "sc->" not in logger
        and "mutex_enter" not in logger
        and "mutex_exit" not in logger
        and "snapshot->" in logger
    )
    lines.append(("api-reject-logger-uses-only-local-snapshot", logger_ok,
                  "no sc dereference and no mutex operation in logger"))

    logger_calls = re.findall(r"lpss_log_api_reject\s*\(\s*&diag\s*,", transfer)
    lines.append(("all-rejection-call-sites-pass-local-snapshot", len(logger_calls) == 9,
                  f"found {len(logger_calls)} snapshot-based calls; expected 9"))

    captures = re.findall(r"lpss_capture_api_diag_snapshot\s*\(\s*sc\s*,\s*&diag\s*\)", transfer)
    lines.append(("pre-lock-validation-calls-capture-under-mutex", len(captures) == 8,
                  f"found {len(captures)} unlocked-wrapper snapshots; expected 8"))

    locked_capture_pos = not_ready.find("lpss_capture_api_diag_snapshot_locked(sc, &diag)")
    reason_pos = not_ready.find("reject_reason = diag.suspended ?")
    unlock_pos = not_ready.find("mutex_exit(&sc->sc_mutex)")
    log_pos = not_ready.find("lpss_log_api_reject(&diag")
    not_ready_ok = 0 <= locked_capture_pos < reason_pos < unlock_pos < log_pos
    lines.append(("not-ready-snapshot-and-reason-before-unlock", not_ready_ok,
                  "snapshot -> reason selection -> mutex_exit -> log"))

    post_unlock = not_ready[unlock_pos:] if unlock_pos >= 0 else not_ready
    post_unlock_ok = "sc->sc_suspended" not in post_unlock and "sc->sc_ready" not in post_unlock
    lines.append(("no-shared-state-reread-after-unlock", post_unlock_ok,
                  "not-ready branch uses saved snapshot/reason only"))

    reason_stable = (
        "reject_reason = diag.suspended ? \"controller-suspended\" :" in not_ready
        and "lpss_log_api_reject(&diag, reqid, api, reject_reason" in not_ready
        and not_ready.find("reject_reason = diag.suspended ?") < unlock_pos
    )
    lines.append(("rejection-reason-is-stable-across-transition", reason_stable,
                  "reason copied from snapshot before lock release"))

    # The only other diagnostic logger intentionally reads sc fields. Verify its
    # transfer call stays inside the same sc_mutex critical section.
    transfer_no_comments = strip_comments(transfer)
    lock_pos = transfer_no_comments.find("mutex_enter(&sc->sc_mutex)",
                                        transfer_no_comments.find("dw_i2c_exec_validate_lengths"))
    exec_log_pos = transfer_no_comments.find("lpss_log_exec_failure(sc")
    first_exit_after_log = transfer_no_comments.find("mutex_exit(&sc->sc_mutex)", exec_log_pos)
    other_logger_ok = 0 <= lock_pos < exec_log_pos < first_exit_after_log
    lines.append(("executor-failure-logger-remains-under-state-lock", other_logger_ok,
                  "shared-state executor snapshot is logged before mutex_exit"))

    recovery_pos = transfer_no_comments.find("lpss_reinitialize_locked(sc")
    recovery_lock_ok = (
        0 <= lock_pos < recovery_pos < first_exit_after_log
        and "ASSERT(MUTEX_HELD(&sc->sc_mutex));" in recovery
    )
    lines.append(("recovery-transition-serialized-with-transfer", recovery_lock_ok,
                  "reinitialize_locked asserts ownership and runs before mutex release"))

    # Every public API rejection call in this file must route through the
    # snapshot interface; no direct old signature may survive.
    all_source_calls = re.findall(r"lpss_log_api_reject\s*\(", clean)
    calls_pass_snapshot = len(logger_calls) == 9 and all_source_calls.count("lpss_log_api_reject(") == 10
    lines.append(("no-legacy-shared-pointer-logger-callers", calls_pass_snapshot,
                  f"function declaration plus {len(logger_calls)} call sites"))
    return lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--expect-race", action="store_true",
                        help="negative-control mode: pass only when old race is detected")
    args = parser.parse_args()
    source = args.source.read_text(encoding="utf-8")
    results = checks(source)
    failures = [r for r in results if not r[1]]
    if args.expect_race:
        if failures:
            for name, _ok, detail in failures:
                print(f"DETECTED {name}: {detail}")
            print("NEGATIVE_CONTROL_LPSS_UNLOCKED_SHARED_READ=DETECTED")
            return 0
        print("NEGATIVE_CONTROL_LPSS_UNLOCKED_SHARED_READ=NOT_DETECTED")
        return 1
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    print(f"LPSS_LOCKING_CHECKS={len(results)}")
    print(f"LPSS_LOCKING_FAILURES={len(failures)}")
    print("LPSS_LOCKING_REGRESSION=PASS" if not failures else "LPSS_LOCKING_REGRESSION=FAIL")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
