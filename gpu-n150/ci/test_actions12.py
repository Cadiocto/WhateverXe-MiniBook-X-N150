"""Regression tests for the five-stage inventory and six separate replay identities."""
import copy
import json
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "run012"))
import actions12


def fixture():
    rows=[]
    for stage in actions12.EXPECTED_STAGES:
        spec=actions12.EXPECTED_INVENTORY[stage]
        rows.append(dict(stage=stage,sha=spec["sha"],id=spec["id"],job=spec["job"],
            attempt=spec["attempt"],url="https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/"+str(spec["id"]),
            run=["OI N150 · GPU-RUN012 · "+stage+" isolated OpenIndiana qualification",spec["id"],"completed",spec["conclusion"]],
            jobInfo=dict(id=spec["job"],run_id=spec["id"],name="native",status="completed",conclusion=spec["conclusion"],steps=[]),
            artifacts=[dict(id=aid) for aid in spec["artifacts"]]))
    j02=rows[-1]
    j02.update(copy.deepcopy(actions12.EXPECTED))
    step_names=["Set up job","Initialise evidence","Run actions/checkout@11d5960a326750d5838078e36cf38b85af677262","Check request, source, SDK inputs and VM image","Build in disposable OpenIndiana amd64 guest","Test hosted Rust logic on the Linux host","Inspect static outputs even after partial failure","Seal evidence and retain original status","Archive evidence only","Archive qualified output inventories separately","Post Run actions/checkout@11d5960a326750d5838078e36cf38b85af677262","Complete job"]
    nums=(1,2,3,4,5,6,7,8,9,10,20,21)
    arts=[]
    for aid,spec in actions12.ARTIFACTS.items():
        arts.append(dict(spec,id=aid,expired=False,expires_at="2027-03-20T07:08:19Z",
            url="https://api.github.com/repos/Cadiocto/WhateverXe-MiniBook-X-N150/actions/artifacts/"+str(aid),
            workflow_run=dict(id=50594757269,head_branch="agent/oi-intel-n150-gpu",head_sha="a8405bffd32b9dc6795789de669037b898dff148")))
    j02["artifacts"]=arts
    j02["jobInfo"]=dict(id=156116211818,run_id=50594757269,name="native",status="completed",conclusion="success",
        steps=[dict(number=n,name=nm,status="completed",conclusion="success") for n,nm in zip(nums,step_names)])
    return rows


class Actions12(unittest.TestCase):
    def replay_inventory(self):
        path=Path(__file__).resolve().parents[1]/"evidence/run012/R12-REPLAY-inventory.DERIVED.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_exact_record_passes(self):
        self.assertEqual(actions12.validate(fixture())["id"],50594757269)
        replay=actions12.validate_replay_inventory(self.replay_inventory())
        self.assertEqual(replay,dict(attempts=6,unique_run_attempt_pairs=6,unique_job_ids=6,artifact_archives=7))

    def test_missing_j02_is_rejected(self):
        for stage in actions12.EXPECTED_STAGES:
            rows=fixture()
            rows[:]=[row for row in rows if row["stage"]!=stage]
            with self.subTest(stage=stage),self.assertRaisesRegex(ValueError,"exactly five|missing|stage"):
                actions12.validate(rows)

    def test_duplicate_stage_and_run_are_rejected(self):
        rows=fixture(); rows.append(copy.deepcopy(rows[-1]))
        with self.assertRaisesRegex(ValueError,"five stages|duplicate stage"):
            actions12.validate(rows)
        for mutation in ("run_id_attempt","job_id"):
            rows=fixture()
            rows[1]["id"]=rows[0]["id"] if mutation=="run_id_attempt" else rows[1]["id"]
            rows[1]["job"]=rows[0]["job"] if mutation=="job_id" else rows[1]["job"]
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                actions12.validate(rows)

    def test_wrong_source_sha_is_rejected(self):
        rows=fixture(); rows[-1]["sha"]="0"*40
        with self.assertRaisesRegex(ValueError,"source SHA"):
            actions12.validate(rows)

    def test_wrong_job_or_attempt_is_rejected(self):
        for key,value in (("job",1),("attempt",2)):
            rows=fixture(); rows[-1][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                actions12.validate(rows)

    def test_incomplete_or_failed_build_is_rejected(self):
        rows=fixture(); rows[-1]["jobInfo"]["steps"][4]["conclusion"]="failure"
        with self.assertRaisesRegex(ValueError,"job step failure"):
            actions12.validate(rows)

    def test_artifact_missing_or_changed_is_rejected(self):
        for mutate in ("remove","digest","size","expired","head_sha"):
            rows=fixture()
            if mutate=="remove": rows[-1]["artifacts"].pop()
            elif mutate=="digest": rows[-1]["artifacts"][0]["digest"]="sha256:"+"0"*64
            elif mutate=="size": rows[-1]["artifacts"][0]["size_in_bytes"]+=1
            elif mutate=="expired": rows[-1]["artifacts"][0]["expired"]=True
            else: rows[-1]["artifacts"][0]["workflow_run"]["head_sha"]="0"*40
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                actions12.validate(rows)

    def test_historical_j01_and_k01_are_retained(self):
        for stage in ("R12-J01","R12-K01"):
            rows=fixture(); rows[:]=[r for r in rows if r["stage"]!=stage]
            with self.subTest(stage=stage),self.assertRaisesRegex(ValueError,"five stages|stage"):
                actions12.validate(rows)

    def test_j02_must_be_completed_success(self):
        rows=fixture(); rows[-1]["run"][3]="failure"
        with self.assertRaisesRegex(ValueError,"run identity or conclusion"):
            actions12.validate(rows)

    def test_wrong_artifact_expiry_date_is_rejected(self):
        rows=fixture(); rows[-1]["artifacts"][0]["expires_at"]="2099-01-01T00:00:00Z"
        with self.assertRaisesRegex(ValueError,"retention date"):
            actions12.validate(rows)
