#!/usr/bin/env python3
"""Read-only extraction of a compact diagnostic slice from the failed Build67 Actions artifact."""
from __future__ import annotations

import hashlib
import io
import os
import re
import urllib.request
import zipfile
from collections import deque
from pathlib import Path

REPO = "Cadiocto/WhateverXe-MiniBook-X-N150"
ARTIFACT_ID = 16851219496
RUN_ID = 49475641396
EXPECTED_SHA256 = "0405db0d902069e9a443efa2b3420791deab60621e179d175142c003a5338d3a"

def main() -> int:
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GH_TOKEN_MISSING")
    root = Path(os.environ.get("RUNNER_TEMP", "."))
    archive = root / f"build67-{RUN_ID}-artifact.zip"
    out = Path(os.environ.get("BUILD67_DIAGNOSTIC_OUT", str(root / f"build67-diagnostic-slice-{RUN_ID}")))
    out.mkdir(parents=True, exist_ok=True)

    url = f"https://api.github.com/repos/{REPO}/actions/artifacts/{ARTIFACT_ID}/zip"
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "CHUWI-Build67-diagnostic-extractor",
        },
    )
    digest = hashlib.sha256()
    # GitHub's artifact endpoint returns a short-lived signed blob URL.
    # Do NOT forward the GitHub bearer token to that different host.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    try:
        response = opener.open(request, timeout=600)
    except urllib.error.HTTPError as error:
        if error.code not in (301, 302, 303, 307, 308):
            raise
        location = error.headers.get("Location")
        if not location:
            raise SystemExit(f"ARTIFACT_REDIRECT_WITHOUT_LOCATION status={error.code}")
        response = urllib.request.urlopen(
            urllib.request.Request(location, headers={"User-Agent": "CHUWI-Build67-diagnostic-extractor"}),
            timeout=600,
        )

    with response:
        print(f"ARTIFACT_HTTP_STATUS={response.status}")
        print(f"ARTIFACT_FINAL_HOST={response.geturl().split('/')[2]}")
        with archive.open("wb") as target:
            while True:
                block = response.read(8 * 1024 * 1024)
                if not block:
                    break
                target.write(block)
                digest.update(block)
    actual = digest.hexdigest()
    print(f"ARTIFACT_SHA256={actual}")
    if actual != EXPECTED_SHA256:
        raise SystemExit("ARTIFACT_SHA256_MISMATCH")

    wanted = {
        "compiler-linker-errors.txt",
        "touchpad-build-context.txt",
        "nightly-console.log",
        "nightly-build-noise.log",
        "nightly-resource-watch.log",
        "available-build-logs.txt",
        "nightly-exit-code.txt",
        "nightly-status.txt",
        "build-summary.txt",
        "build-environment.txt",
        "guest-resource-before-nightly.txt",
        "module-verification-errors.txt",
        "module-verification-status.txt",
        "nightly-log-source.txt",
        "nightly-artifacts-path-map.csv",
        "guest-source-archive-status.txt",
        "source-identity-guest.txt",
        "patch-manifest-status.txt",
        "source-compatibility.stdout",
    }

    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        print(f"ARTIFACT_MEMBERS={len(infos)}")
        selected = {}
        related = []
        for info in infos:
            if info.is_dir():
                continue
            base = Path(info.filename).name
            if base in wanted:
                score = (
                    0 if "/nightly-artifacts/" not in info.filename else 1,
                    len(info.filename),
                )
                if base not in selected or score < selected[base][0]:
                    selected[base] = (score, info)
            if re.search(r"intel_lpss_i2c|i2cnex|tp_iichid", info.filename, re.I):
                if re.search(r"\.(log|out|err|txt|csv)$", info.filename, re.I):
                    related.append((info.filename, info.file_size))

        for base, (_, info) in selected.items():
            dest = out / base
            with z.open(info) as source, dest.open("wb") as target:
                while True:
                    block = source.read(1024 * 1024)
                    if not block:
                        break
                    target.write(block)
            print(f"EXTRACTED {base} bytes={info.file_size} crc={info.CRC:08x}")

        for info in infos:
            if info.is_dir() or "/guest-harvest/" not in info.filename:
                continue
            base = Path(info.filename).name
            if base in {"harvest-summary.txt", "partial-module-sha256.txt", "target-log-file-list.txt"}:
                dest = out / ("guest-" + base)
                with z.open(info) as source, dest.open("wb") as target:
                    while True:
                        block = source.read(1024 * 1024)
                        if not block:
                            break
                        target.write(block)
                print(f"EXTRACTED {dest.name} bytes={info.file_size}")

        (out / "lpss-related-log-members.txt").write_text(
            "\n".join(f"{size}\t{name}" for name, size in sorted(related)) + "\n",
            encoding="utf-8",
        )

        candidates = [
            info for info in infos
            if not info.is_dir()
            and Path(info.filename).name == "nightly.log"
            and "/nightly-artifacts/" not in info.filename
        ]
        if not candidates:
            candidates = [
                info for info in infos
                if not info.is_dir() and Path(info.filename).name == "nightly.log"
            ]
        if candidates:
            info = min(candidates, key=lambda x: len(x.filename))
            pattern = re.compile(
                r"intel_lpss_i2c|fatal error|error:|undefined (?:reference|symbol)|"
                r"cannot find|make: \*\*\*|dmake:|build failed|nightly.*(?:fail|error)|"
                r"compile.*failed|link.*failed",
                re.I,
            )
            previous = deque(maxlen=6)
            pending = 0
            lines_read = 0
            lines_written = 0
            with z.open(info) as raw, (out / "nightly-error-context.txt").open(
                "w", encoding="utf-8"
            ) as output:
                stream = io.TextIOWrapper(raw, encoding="utf-8", errors="replace")
                for line in stream:
                    lines_read += 1
                    if pattern.search(line):
                        for old_no, old_line in previous:
                            output.write(f"{old_no}: {old_line}")
                            lines_written += 1
                        output.write(f"{lines_read}: {line}")
                        lines_written += 1
                        pending = 10
                    elif pending:
                        output.write(f"{lines_read}: {line}")
                        lines_written += 1
                        pending -= 1
                    previous.append((lines_read, line))
                    if lines_written >= 12000:
                        output.write("\nTRUNCATED_AFTER_12000_CONTEXT_LINES\n")
                        break
            print(
                f"NIGHTLY_CONTEXT_SOURCE={info.filename} "
                f"lines_read={lines_read} context_lines_written={lines_written}"
            )
        else:
            print("NIGHTLY_LOG_NOT_FOUND=1")

    with (out / "SHA256SUMS.txt").open("w", encoding="utf-8") as manifest:
        for item in sorted(out.iterdir()):
            if item.is_file() and item.name != "SHA256SUMS.txt":
                manifest.write(
                    hashlib.sha256(item.read_bytes()).hexdigest() + "  " + item.name + "\n"
                )
    print("DIAGNOSTIC_FILES=" + ",".join(sorted(p.name for p in out.iterdir() if p.is_file())))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
