#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Inspect a serialized n150_video_trace. Never infer physical presentation."""
import csv
import io
import json
from pathlib import Path
import runpy
import sys

metrics = runpy.run_path(str(Path(__file__).resolve().parents[2] / "tl12/desktop/frames.py"))["metrics"]


def analyze(data):
    summary = metrics(io.StringIO(data))
    rows = list(csv.DictReader(io.StringIO(data), strict=True))
    if len(rows) > 512 or len({row["pixmap"] for row in rows}) != 1 or summary["modes"]["Flip"]:
        raise ValueError("not a single-buffer video copy trace")
    current = longest = bursts = same_ust = same_msc = early_idle = 0
    prev = None
    for row in rows:
        if row["target_msc"] != "0":
            raise ValueError("unexpected scheduling")
        early_idle += int(row["idle_us"]) < int(row["complete_us"])
        if row["mode"] == "Skip":
            bursts += not current
            current += 1
            longest = max(longest, current)
            continue
        current = 0
        if prev is not None:
            same_ust += row["ust_us"] == prev["ust_us"]
            same_msc += row["msc"] == prev["msc"]
        prev = row
    summary.update(longest_skip=longest, skip_runs=bursts, early_idle=early_idle,
                   same_non_skip_ust=same_ust, same_non_skip_msc=same_msc)
    summary["scope"] = "Present events only. Audio sampled before submit. Equal stamps do not imply equal pixels."
    return summary


if __name__ == "__main__":
    result = analyze(Path(sys.argv[1]).read_text(encoding="ascii"))
    if sys.argv[2:] == ["--test"]:
        assert result["submitted"] == 300 and result["completed_non_skip"] == 297
        assert result["longest_skip"] == result["skip_runs"] == 2 and result["early_idle"] == 150
        assert result["same_non_skip_ust"] == result["same_non_skip_msc"] == 1
        gaps = result["non_skip_interval_ust_us"]
        assert (gaps["p95"], gaps["p99"], gaps["maximum"]) == (40000, 80000, 120000)
        assert result["absolute_av_us"]["maximum"] == 2400
        print("Virtual timestamps. 300 frames, 150 early Idle, 2 Skip runs, max 2, one repeated UST/MSC.")
    else:
        print(json.dumps(result, indent=2))
