"""Strict identity contract for the mandatory R12-J02 evidence record."""

EXPECTED = {
    "stage": "R12-J02",
    "sha": "a8405bffd32b9dc6795789de669037b898dff148",
    "id": 50594757269,
    "job": 156116211818,
    "attempt": 1,
    "url": "https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50594757269",
    "run": [
        "OI N150 · GPU-RUN012 · R12-J02 isolated OpenIndiana qualification",
        50594757269, "completed", "success"
    ],
}
ARTIFACTS = {
    17354691728: {
        "name": "gpu-R12-J02-evidence-a8405bffd32b9dc6795789de669037b898dff148-50594757269-1",
        "size_in_bytes": 937967,
        "digest": "sha256:4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce",
        "internal": 145,
    },
    17354477559: {
        "name": "gpu-R12-J02-outputs-a8405bffd32b9dc6795789de669037b898dff148-50594757269-1",
        "size_in_bytes": 2290,
        "digest": "sha256:54bbd23d289eb2c246d3c8150532e1f6750564bdcfd59b52694cd128cabf96c2",
        "internal": 2,
    },
}
STEPS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 21)


def _need(condition, reason):
    if not condition:
        raise ValueError("R12-J02 evidence: " + reason)


def validate(actions):
    _need(type(actions) is list, "actions must be a list")
    stages = [row.get("stage") for row in actions if isinstance(row, dict)]
    _need(len(stages) == len(actions), "malformed action record")
    _need(len(stages) == len(set(stages)), "duplicate stage")
    ids = [row.get("id") for row in actions]
    _need(len(ids) == len(set(ids)), "duplicate run id")

    matches = [row for row in actions if row.get("stage") == EXPECTED["stage"]]
    _need(len(matches) == 1, "J02 missing or duplicated")
    row = matches[0]
    for key, value in EXPECTED.items():
        _need(row.get(key) == value, "wrong " + key)

    _need(row.get("job") == EXPECTED["job"], "wrong job")
    _need(row.get("attempt") == 1, "wrong attempt")
    info = row.get("jobInfo")
    _need(isinstance(info, dict), "job details missing")
    _need(
        (info.get("id"), info.get("run_id"), info.get("name"),
         info.get("status"), info.get("conclusion"))
        == (156116211818, 50594757269, "native", "completed", "success"),
        "job identity or result"
    )
    steps = info.get("steps")
    _need(isinstance(steps, list), "job steps missing")
    _need(tuple(step.get("number") for step in steps) == STEPS, "job step inventory")
    _need(all(step.get("status") == "completed" and
              step.get("conclusion") == "success" for step in steps),
          "job step failure")
    _need(any(step.get("number") == 5 and
              step.get("name") == "Build in disposable OpenIndiana amd64 guest"
              for step in steps), "OpenIndiana build step missing")
    _need(any(step.get("number") == 8 and
              step.get("name") == "Seal evidence and retain original status"
              for step in steps), "evidence seal step missing")

    artifacts = row.get("artifacts")
    _need(isinstance(artifacts, list), "artifact list missing")
    _need(len(artifacts) == 2, "expected exactly evidence and outputs archives")
    artifact_ids = [a.get("id") for a in artifacts]
    _need(len(artifact_ids) == len(set(artifact_ids)) and set(artifact_ids) == set(ARTIFACTS),
          "artifact IDs")
    for artifact in artifacts:
        expected = ARTIFACTS[artifact["id"]]
        for key, value in expected.items():
            _need(artifact.get(key) == value,
                  "artifact " + str(artifact["id"]) + " " + key)
        _need(artifact.get("expired") is False, "artifact expired")
        _need(artifact.get("expires_at") == "2027-03-20T07:08:19Z",
              "artifact retention date")
        run = artifact.get("workflow_run")
        _need(isinstance(run, dict), "artifact run binding missing")
        _need(
            (run.get("id"), run.get("head_branch"), run.get("head_sha"))
            == (50594757269, "agent/oi-intel-n150-gpu",
                "a8405bffd32b9dc6795789de669037b898dff148"),
            "artifact bound to different run or source"
        )
        _need(artifact.get("url", "").endswith("/artifacts/" + str(artifact["id"])),
              "artifact URL")

    historical = {stage: [row for row in actions if row.get("stage") == stage]
                  for stage in ("R12-J01", "R12-K01")}
    _need(all(len(rows) == 1 for rows in historical.values()),
          "historical J01/K01 record missing or duplicated")
    j01, k01 = historical["R12-J01"][0], historical["R12-K01"][0]
    _need((j01.get("sha"), j01.get("id"), j01.get("run", [None]*4)[3])
          == ("4a76024ad8edf85d83374a07414df6e7b6147aec", 50548824258, "success"),
          "historical J01 record was altered")
    _need((k01.get("sha"), k01.get("id"), k01.get("run", [None]*4)[3])
          == ("134add808f5dcbdfc2da13647ae9d1ae43f850e2", 50551245819, "failure"),
          "historical K01 failure was altered")
    return row
