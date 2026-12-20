"""Regression tests for the mandatory, immutable R12-J02 evidence contract."""
import copy
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "run012"))
import actions12


def fixture():
    step_names = [
        "Set up job", "Initialise evidence",
        "Run actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
        "Check request, source, SDK inputs and VM image",
        "Build in disposable OpenIndiana amd64 guest",
        "Test hosted Rust logic on the Linux host",
        "Inspect static outputs even after partial failure",
        "Seal evidence and retain original status", "Archive evidence only",
        "Archive qualified output inventories separately",
        "Post Run actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
        "Complete job"
    ]
    nums = (1,2,3,4,5,6,7,8,9,10,20,21)
    artifacts = []
    for aid, spec in actions12.ARTIFACTS.items():
        artifacts.append(dict(spec, id=aid, expired=False,
            expires_at="2027-03-20T07:08:19Z",
            url="https://api.github.com/repos/Cadiocto/WhateverXe-MiniBook-X-N150/actions/artifacts/"+str(aid),
            workflow_run=dict(id=50594757269,head_branch="agent/oi-intel-n150-gpu",
                head_sha="a8405bffd32b9dc6795789de669037b898dff148")))
    j02 = dict(copy.deepcopy(actions12.EXPECTED), jobInfo=dict(id=156116211818,run_id=50594757269,
        name="native",status="completed",conclusion="success",
        steps=[dict(number=n,name=nm,status="completed",conclusion="success")
               for n,nm in zip(nums,step_names)]), artifacts=artifacts)
    j01 = dict(stage="R12-J01",sha="4a76024ad8edf85d83374a07414df6e7b6147aec",
        id=50548824258,run=["J01",50548824258,"completed","success"])
    k01 = dict(stage="R12-K01",sha="134add808f5dcbdfc2da13647ae9d1ae43f850e2",
        id=50551245819,run=["K01",50551245819,"completed","failure"])
    d01 = dict(stage="R12-D01",id=50547571566)
    k02 = dict(stage="R12-K02",id=50587984869)
    return [d01,j01,k01,k02,j02]


class Actions12(unittest.TestCase):
    def test_exact_record_passes(self):
        self.assertEqual(actions12.validate(fixture())["id"], 50594757269)

    def test_missing_j02_is_rejected(self):
        rows = fixture()[:-1]
        with self.assertRaisesRegex(ValueError, "J02 missing"):
            actions12.validate(rows)

    def test_duplicate_stage_and_run_are_rejected(self):
        rows = fixture()
        rows.append(copy.deepcopy(rows[-1]))
        with self.assertRaisesRegex(ValueError, "duplicate stage"):
            actions12.validate(rows)

    def test_wrong_source_sha_is_rejected(self):
        rows = fixture()
        rows[-1]["sha"] = "0"*40
        with self.assertRaisesRegex(ValueError, "wrong sha"):
            actions12.validate(rows)

    def test_wrong_job_or_attempt_is_rejected(self):
        for key, value in (("job",1),("attempt",2)):
            rows = fixture()
            rows[-1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                actions12.validate(rows)

    def test_incomplete_or_failed_build_is_rejected(self):
        rows = fixture()
        rows[-1]["jobInfo"]["steps"][4]["conclusion"] = "failure"
        with self.assertRaisesRegex(ValueError, "job step failure"):
            actions12.validate(rows)

    def test_artifact_missing_or_changed_is_rejected(self):
        for mutate in ("remove", "digest", "size", "expired", "head_sha"):
            rows = fixture()
            if mutate == "remove":
                rows[-1]["artifacts"].pop()
            elif mutate == "digest":
                rows[-1]["artifacts"][0]["digest"] = "sha256:" + "0"*64
            elif mutate == "size":
                rows[-1]["artifacts"][0]["size_in_bytes"] += 1
            elif mutate == "expired":
                rows[-1]["artifacts"][0]["expired"] = True
            else:
                rows[-1]["artifacts"][0]["workflow_run"]["head_sha"] = "0"*40
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                actions12.validate(rows)

    def test_historical_j01_and_k01_are_retained(self):
        for stage in ("R12-J01", "R12-K01"):
            rows = fixture()
            rows[:] = [r for r in rows if r["stage"] != stage]
            with self.subTest(stage=stage), self.assertRaisesRegex(ValueError, "historical J01/K01"):
                actions12.validate(rows)

    def test_j02_must_be_completed_success(self):
        rows = fixture()
        rows[-1]["run"][3] = "failure"
        with self.assertRaisesRegex(ValueError, "wrong run"):
            actions12.validate(rows)

    def test_wrong_artifact_expiry_date_is_rejected(self):
        rows = fixture()
        rows[-1]["artifacts"][0]["expires_at"] = "2099-01-01T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "retention date"):
            actions12.validate(rows)
