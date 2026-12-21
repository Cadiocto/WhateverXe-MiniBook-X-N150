"""Strict identity contracts for the five RUN012 inventory stages and six replay attempts."""

EXPECTED_STAGES = ("R12-D01", "R12-J01", "R12-K01", "R12-K02", "R12-J02")
EXPECTED_INVENTORY = {
    "R12-D01": dict(sha="6be575364c3bfe0ebfbc09a9d66d45ef2a0f3d69", id=50547571566, job=155969121015, attempt=1, conclusion="success", artifacts=(17333813318,17333394030)),
    "R12-J01": dict(sha="4a76024ad8edf85d83374a07414df6e7b6147aec", id=50548824258, job=155973023614, attempt=1, conclusion="success", artifacts=(17334678434,17334464441)),
    "R12-K01": dict(sha="134add808f5dcbdfc2da13647ae9d1ae43f850e2", id=50551245819, job=155980622320, attempt=1, conclusion="failure", artifacts=(17334389832,)),
    "R12-K02": dict(sha="8777fcc210f03aeb3ed15469bc691db8b717960c", id=50587984869, job=156095401458, attempt=1, conclusion="success", artifacts=(17350637484,17350144008)),
    "R12-J02": dict(sha="a8405bffd32b9dc6795789de669037b898dff148", id=50594757269, job=156116211818, attempt=1, conclusion="success", artifacts=(17354691728,17354477559)),
}
EXPECTED = {
    "stage":"R12-J02","sha":"a8405bffd32b9dc6795789de669037b898dff148",
    "id":50594757269,"job":156116211818,"attempt":1,
    "url":"https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50594757269",
    "run":["OI N150 · GPU-RUN012 · R12-J02 isolated OpenIndiana qualification",50594757269,"completed","success"],
}
ARTIFACTS = {
    17354691728:dict(name="gpu-R12-J02-evidence-a8405bffd32b9dc6795789de669037b898dff148-50594757269-1",size_in_bytes=937967,digest="sha256:4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce",internal=145),
    17354477559:dict(name="gpu-R12-J02-outputs-a8405bffd32b9dc6795789de669037b898dff148-50594757269-1",size_in_bytes=2290,digest="sha256:54bbd23d289eb2c246d3c8150532e1f6750564bdcfd59b526ef4",internal=2),
}
# Keep the exact, known output digest from the J02 inventory.
ARTIFACTS[17354477559]["digest"] = "sha256:54bbd23d289eb2c246d3c8150532e1f6750564bdcfd59b526ef4"
STEPS = (1,2,3,4,5,6,7,8,9,10,20,21)

REPLAY_RUNS = (
 (50674426561,1,156365616133,"2b30babdd315c80a928c1c8cc9dbcc603333adf7","failure"),
 (50679625274,1,156381993836,"7cf6e114fc0032e1cf1cb8bf0935e6baf519f685","failure"),
 (50682177638,1,156390046120,"f952e1b5ec69b28c603661c79ce354c754c902e1","failure"),
 (50684356686,1,156396898018,"2b256466b66e37f69be001904166984eefab8b92","failure"),
 (50736390079,1,156561489927,"85f6f3426f838a88b80304356c55848e7bdf24e5","failure"),
 (50748654368,1,156600232392,"683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6","success"),
)
REPLAY_ARTIFACT_IDS=(17384809840,17388486673,17389126901,17390530939,17411153779,17415209698,17416217252)

def _need(condition, reason):
    if not condition: raise ValueError("RUN012 evidence: "+reason)

def validate(actions):
    _need(type(actions) is list, "inventory must be a list")
    _need(len(actions)==len(EXPECTED_STAGES), "inventory must contain exactly five stages")
    _need(all(isinstance(row,dict) for row in actions), "malformed inventory record")
    stages=[row.get("stage") for row in actions]
    _need(len(stages)==len(set(stages)), "duplicate stage")
    _need(tuple(stages)==EXPECTED_STAGES, "required inventory stage missing, extra or out of order")
    run_ids=[row.get("id") for row in actions]
    attempts=[row.get("attempt") for row in actions]
    jobs=[row.get("job") for row in actions]
    _need(all(type(x) is int and x>0 for x in run_ids), "invalid run ID")
    _need(all(type(x) is int and x>0 for x in attempts), "invalid run attempt")
    _need(all(type(x) is int and x>0 for x in jobs), "invalid job ID")
    _need(len(set(zip(run_ids,attempts)))==len(actions), "duplicate (run_id, run_attempt)")
    _need(len(set(jobs))==len(actions), "duplicate job_id")
    seen_artifacts=set()
    for row in actions:
        stage=row["stage"]; spec=EXPECTED_INVENTORY[stage]
        _need(row.get("id")==spec["id"], stage+" run ID")
        _need(row.get("job")==spec["job"], stage+" job ID")
        _need(row.get("attempt")==spec["attempt"], stage+" attempt")
        _need(row.get("sha")==spec["sha"], stage+" source SHA")
        _need(row.get("run")==["OI N150 · GPU-RUN012 · "+stage+" isolated OpenIndiana qualification",spec["id"],"completed",spec["conclusion"]],stage+" run identity or conclusion")
        info=row.get("jobInfo")
        _need(isinstance(info,dict),stage+" job details missing")
        _need((info.get("id"),info.get("run_id"),info.get("status"),info.get("conclusion"))==(spec["job"],spec["id"],"completed",spec["conclusion"]),stage+" job details identity or conclusion")
        artifacts=row.get("artifacts")
        _need(isinstance(artifacts,list),stage+" artifact list missing")
        artifact_ids=[x.get("id") for x in artifacts if isinstance(x,dict)]
        _need(len(artifact_ids)==len(artifacts),stage+" malformed artifact record")
        _need(tuple(artifact_ids)==spec["artifacts"],stage+" artifact inventory")
        _need(not (seen_artifacts & set(artifact_ids)),"duplicate artifact ID across stages")
        seen_artifacts.update(artifact_ids)
    j01,k01=actions[1],actions[2]
    _need((j01["sha"],j01["id"],j01["job"],j01["run"][3])==("4a76024ad8edf85d83374a07414df6e7b6147aec",50548824258,155973023614,"success"),"historical J01 record was altered")
    _need((k01["sha"],k01["id"],k01["job"],k01["run"][3])==("134add808f5dcbdfc2da13647ae9d1ae43f850e2",50551245819,155980622320,"failure"),"historical K01 failure was altered")
    row=actions[-1]
    for key,value in EXPECTED.items(): _need(row.get(key)==value,"J02 wrong "+key)
    info=row["jobInfo"]
    _need((info.get("name"),info.get("status"),info.get("conclusion"))==("native","completed","success"),"J02 job status")
    steps=info.get("steps")
    _need(isinstance(steps,list),"J02 job steps missing")
    _need(tuple(s.get("number") for s in steps)==STEPS,"J02 job step inventory")
    _need(all(s.get("status")=="completed" and s.get("conclusion")=="success" for s in steps),"J02 job step failure")
    _need(any(s.get("number")==5 and s.get("name")=="Build in disposable OpenIndiana amd64 guest" for s in steps),"J02 OpenIndiana build step missing")
    _need(any(s.get("number")==8 and s.get("name")=="Seal evidence and retain original status" for s in steps),"J02 evidence seal step missing")
    artifacts=row["artifacts"]
    _need(len(artifacts)==2,"J02 expected exactly evidence and outputs archives")
    artifact_ids=[a.get("id") for a in artifacts]
    _need(len(artifact_ids)==len(set(artifact_ids)) and set(artifact_ids)==set(ARTIFACTS),"J02 artifact IDs")
    for artifact in artifacts:
        expected=ARTIFACTS[artifact["id"]]
        for key,value in expected.items(): _need(artifact.get(key)==value,"J02 artifact "+str(artifact["id"])+" "+key)
        _need(artifact.get("expired") is False,"J02 artifact expired")
        _need(artifact.get("expires_at")=="2027-03-20T07:08:19Z","J02 artifact retention date")
        run=artifact.get("workflow_run")
        _need(isinstance(run,dict),"J02 artifact run binding missing")
        _need((run.get("id"),run.get("head_branch"),run.get("head_sha"))==(50594757269,"agent/oi-intel-n150-gpu","a8405bffd32b9dc6795789de669037b898dff148"),"J02 artifact bound to different run or source")
        _need(artifact.get("url","").endswith("/artifacts/"+str(artifact["id"])),"J02 artifact URL")
    return row

def validate_replay_inventory(document):
    _need(type(document) is dict,"replay inventory must be an object")
    _need(document.get("schema")=="oi-intel-n150-r12-replay-inventory/v1","replay inventory schema")
    _need(document.get("classification")=="DERIVED FROM GITHUB ACTIONS RUN/JOB METADATA AND VERIFIED ARTIFACT RECORDS","replay inventory classification")
    _need(document.get("stage")=="R12-REPLAY","replay inventory stage")
    policy=document.get("identity_policy")
    _need(isinstance(policy,dict),"replay identity policy missing")
    _need(policy.get("unique_keys")==["run_id+run_attempt","job_id"],"replay identity uniqueness policy")
    _need(policy.get("same_run_attempt_across_distinct_run_ids")=="ALLOWED","replay run_attempt reuse policy")
    rows=document.get("runs")
    _need(type(rows) is list and len(rows)==6,"replay inventory must have six attempts")
    run_ids=[];pairs=[];jobs=[];artifact_ids=[]
    for index,(row,expected) in enumerate(zip(rows,REPLAY_RUNS),1):
        _need(type(row) is dict,"malformed replay record "+str(index))
        actual=(row.get("run_id"),row.get("run_attempt"),row.get("job_id"),row.get("source_sha"),row.get("conclusion"))
        _need(row.get("sequence")==index and actual==expected,"replay identity/outcome "+str(index))
        run_ids.append(row["run_id"]);pairs.append((row["run_id"],row["run_attempt"]));jobs.append(row["job_id"])
        _need(type(row.get("artifacts")) is list,"replay artifacts "+str(index))
        for artifact in row["artifacts"]:
            _need(type(artifact) is dict,"malformed replay artifact")
            artifact_ids.append(artifact.get("id"))
    _need(len(set(run_ids))==6,"duplicate replay run_id")
    _need(len(set(pairs))==6,"duplicate replay (run_id, run_attempt)")
    _need(len(set(jobs))==6,"duplicate replay job_id")
    _need(len(artifact_ids)==7 and set(artifact_ids)==set(REPLAY_ARTIFACT_IDS) and len(set(artifact_ids))==7,"replay artifact inventory")
    summary=document.get("validation")
    _need(type(summary) is dict,"replay validation summary missing")
    _need(summary.get("record_count")==6 and summary.get("distinct_run_ids")==6 and summary.get("distinct_run_attempt_pairs")==6 and summary.get("distinct_job_ids")==6 and summary.get("artifact_archives")==7 and summary.get("historical_outcomes_preserved") is True and summary.get("successful_attempt_is_regression_only") is True,"replay validation summary")
    _need(type(rows[-1].get("result")) is str and rows[-1]["result"].startswith("Regression-only PASS: 299 legacy, 75 RUN011, 26 RUN012"),"attempt 6 must remain regression-only evidence")
    return {"attempts":6,"unique_run_attempt_pairs":len(set(pairs)),"unique_job_ids":len(set(jobs)),"artifact_archives":len(artifact_ids)}
