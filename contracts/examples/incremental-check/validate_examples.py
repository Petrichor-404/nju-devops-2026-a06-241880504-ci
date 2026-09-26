"""Validate the EChecker E2 examples without fetching remote schemas.

Schema checks cover single-document shape. The baseline compatibility rules in
ADR-0003, the delta partition and the MDFixer selection rule span several fields
and several files, so they are asserted separately here.
"""

import copy
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource


ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = Path(__file__).resolve().parent
SCHEMAS = ROOT / "contracts" / "schemas"

C0 = "1" * 40
C1 = "2" * 40
CONFIGURATION = "gcc-O0-linux-amd64"
BASELINE_JOB = "job-full-c0-001"
INCREMENTAL_JOB = "job-inc-c1-001"

# (file, expected mechanism, expected error code)
REQUEST_CASES = [
    ("request-valid.json", "VALID", None),
    ("request-invalid-missing-baseline.json", "SCHEMA_REJECT", None),
    ("request-invalid-base-commit.json", "SCHEMA_REJECT", None),
    ("request-invalid-job-type.json", "SCHEMA_REJECT", None),
    ("request-invalid-baseline-commit-mismatch.json", "BASELINE_REJECT", "BASELINE_2002"),
    ("request-invalid-baseline-report-commit.json", "BASELINE_REJECT", "BASELINE_2002"),
    ("request-invalid-baseline-configuration-mismatch.json", "BASELINE_REJECT", "BASELINE_2003"),
    ("request-invalid-baseline-split-producer.json", "BASELINE_REJECT", "BASELINE_2001"),
    ("request-invalid-same-commit.json", "BASELINE_REJECT", "REQUEST_1001"),
]

JOB_CASES = [
    ("job-queued.json", True),
    ("job-succeeded.json", True),
    ("job-failed-baseline-mismatch.json", True),
    ("job-invalid-success-no-delta.json", False),
    ("job-invalid-failed-no-error.json", False),
    ("job-invalid-baseline-rejection-with-output.json", False),
]

HANDOFF_CASES = [
    ("md-fixer-handoff.json", True),
    ("md-fixer-handoff-invalid-redundant.json", False),
    ("md-fixer-handoff-invalid-commit.json", False),
]

ARTIFACT_FIELDS = (
    "artifact_id",
    "type",
    "uri",
    "media_type",
    "producer_job_id",
    "repository_commit",
    "configuration_id",
)

GRAPH_FIELDS = (
    "schema_version",
    "graph_kind",
    "repository_commit",
    "configuration_id",
    "producer_job_id",
    "edges",
)

PASSED = 0


def ok(message: str) -> None:
    global PASSED
    PASSED += 1
    print(f"PASS {message}")


def read_json(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def artifact_ref(job: dict, key: str) -> dict:
    return job["output"][key]


def check_artifact_ref(label: str, ref: dict, artifact_type: str, job: str, commit: str) -> None:
    missing = [field for field in ARTIFACT_FIELDS if field not in ref]
    if missing:
        raise AssertionError(f"{label}: missing Artifact fields {missing}")
    if ref["type"] != artifact_type:
        raise AssertionError(f"{label}: expected type {artifact_type}, got {ref['type']}")
    context = (ref["producer_job_id"], ref["repository_commit"], ref["configuration_id"])
    if context != (job, commit, CONFIGURATION):
        raise AssertionError(f"{label}: Artifact reference does not match {job} at {commit}")


def graph_edges(graph: dict) -> set:
    return {(edge["target"], edge["dependency"]) for edge in graph["edges"]}


def finding_key(finding: dict) -> tuple:
    return (
        finding["finding_id"],
        finding["type"],
        finding["target"],
        finding["dependency"],
    )


def baseline_error(request: dict):
    """Return the error code a service must answer with, or None when the task may run."""
    inp = request["input"]
    baseline = inp.get("baseline")
    if not baseline:
        return "BASELINE_2001"
    if inp["base_commit"] == inp["repository"]["commit"]:
        return "REQUEST_1001"
    if (
        baseline["commit"] != inp["base_commit"]
        or baseline["actual_graph"]["repository_commit"] != inp["base_commit"]
        or baseline["error_report"]["repository_commit"] != inp["base_commit"]
    ):
        return "BASELINE_2002"
    configuration = inp["runtime_environment"]["configuration_id"]
    if (
        baseline["configuration_id"] != configuration
        or baseline["actual_graph"]["configuration_id"] != configuration
        or baseline["error_report"]["configuration_id"] != configuration
    ):
        return "BASELINE_2003"
    if baseline["actual_graph"]["producer_job_id"] != baseline["error_report"]["producer_job_id"]:
        return "BASELINE_2001"
    return None


def check_graphs() -> dict:
    """Check both commits' graphs and that the update summary matches their difference."""
    graphs = {}
    for name, kind, commit, job, expected_edges in (
        ("baseline-actual-graph.json", "ACTUAL", C0, BASELINE_JOB,
         {("main.o", "main.c"), ("main.o", "config.h"), ("main.o", "old.h")}),
        ("baseline-declared-graph.json", "DECLARED", C0, BASELINE_JOB,
         {("main.o", "main.c"), ("main.o", "unused.h")}),
        ("current-actual-graph.json", "ACTUAL", C1, INCREMENTAL_JOB,
         {("main.o", "main.c"), ("main.o", "config.h"), ("util.o", "util.c"), ("util.o", "util.h")}),
        ("current-declared-graph.json", "DECLARED", C1, INCREMENTAL_JOB,
         {("main.o", "main.c"), ("main.o", "unused.h"), ("util.o", "util.c"), ("util.o", "legacy.h")}),
    ):
        graph = read_json(name)
        for field in GRAPH_FIELDS:
            if field not in graph:
                raise AssertionError(f"{name}: missing {field}")
        if graph["schema_version"] != "1.0.0" or graph["graph_kind"] != kind:
            raise AssertionError(f"{name}: wrong version or graph kind")
        if graph["repository_commit"] != commit or graph["configuration_id"] != CONFIGURATION:
            raise AssertionError(f"{name}: graph does not match its commit and configuration")
        if graph["producer_job_id"] != job:
            raise AssertionError(f"{name}: wrong producer Job")
        if graph_edges(graph) != expected_edges:
            raise AssertionError(f"{name}: unexpected edges")
        graphs[name] = graph
    ok("4 graph files: metadata and edges")

    baseline, current = graphs["baseline-actual-graph.json"], graphs["current-actual-graph.json"]
    update = read_json("delta-report.json")["graph_update"]
    check_artifact_ref("graph_update.current_graph", update["current_graph"],
                       "ACTUAL_GRAPH", INCREMENTAL_JOB, C1)
    added = {(edge["target"], edge["dependency"]) for edge in update["added_edges"]}
    removed = {(edge["target"], edge["dependency"]) for edge in update["removed_edges"]}
    if added != graph_edges(current) - graph_edges(baseline):
        raise AssertionError("graph_update.added_edges does not match the graph difference")
    if removed != graph_edges(baseline) - graph_edges(current):
        raise AssertionError("graph_update.removed_edges does not match the graph difference")
    retained = len(graph_edges(baseline) & graph_edges(current))
    counts = (update["baseline_edges"], update["current_edges"], update["retained_edges"])
    if counts != (len(graph_edges(baseline)), len(graph_edges(current)), retained):
        raise AssertionError("graph_update edge counts are inconsistent")
    if update["baseline_edges"] - len(removed) != retained or update["current_edges"] - len(added) != retained:
        raise AssertionError("retained_edges does not follow from baseline/current and added/removed")
    ok("graph_update: edge diff, counts and retained_edges")


def expected_findings(actual: dict, declared: dict) -> set:
    actual_edges, declared_edges = graph_edges(actual), graph_edges(declared)
    missing = {("MISSING",) + edge for edge in actual_edges - declared_edges}
    redundant = {("REDUNDANT",) + edge for edge in declared_edges - actual_edges}
    return missing | redundant


def check_report(name: str, commit: str, job: str, expected: set) -> dict:
    report = read_json(name)
    if (report["producer_job_id"], report["repository_commit"], report["configuration_id"]) != (
        job, commit, CONFIGURATION
    ):
        raise AssertionError(f"{name}: report is not bound to {job} at {commit}")
    found = set()
    for finding in report["findings"]:
        if finding["commit"] != commit or finding["configuration_id"] != CONFIGURATION:
            raise AssertionError(f"{name}: finding {finding['finding_id']} does not match its report")
        if not finding["evidence"]:
            raise AssertionError(f"{name}: finding {finding['finding_id']} has no evidence")
        found.add((finding["type"], finding["target"], finding["dependency"]))
    if found != expected:
        raise AssertionError(f"{name}: findings do not match the actual/declared graph difference")
    return report


def check_reports_and_delta() -> dict:
    baseline_report = check_report("baseline-error-report.json", C0, BASELINE_JOB,
                                   expected_findings(read_json("baseline-actual-graph.json"),
                                                     read_json("baseline-declared-graph.json")))
    current_report = check_report("current-error-report.json", C1, INCREMENTAL_JOB,
                                  expected_findings(read_json("current-actual-graph.json"),
                                                    read_json("current-declared-graph.json")))
    ok("2 error reports: findings recomputed from the actual/declared graphs")

    report = read_json("delta-report.json")
    for field, value in (("base_commit", C0), ("repository_commit", C1),
                         ("configuration_id", CONFIGURATION), ("producer_job_id", INCREMENTAL_JOB)):
        if report[field] != value:
            raise AssertionError(f"delta report: {field} is not {value}")
    if report["baseline"] != read_json("request-valid.json")["input"]["baseline"]:
        raise AssertionError("delta report baseline is not the baseline the request consumed")
    check_artifact_ref("delta report baseline.actual_graph", report["baseline"]["actual_graph"],
                       "ACTUAL_GRAPH", BASELINE_JOB, C0)
    check_artifact_ref("delta report baseline.error_report", report["baseline"]["error_report"],
                       "ERROR_REPORT", BASELINE_JOB, C0)
    ok("delta report: context and baseline repeated from the request")

    baseline_keys = {finding_key(finding) for finding in baseline_report["findings"]}
    current_keys = {finding_key(finding) for finding in current_report["findings"]}
    delta = report["delta"]
    added = {finding_key(entry["finding"]) for entry in delta["added"]}
    removed = {finding_key(entry["finding"]) for entry in delta["removed"]}
    unchanged = {finding_key(entry["finding"]) for entry in delta["unchanged"]}
    if added != current_keys - baseline_keys:
        raise AssertionError("delta.added is not (current findings minus baseline findings)")
    if removed != baseline_keys - current_keys:
        raise AssertionError("delta.removed is not (baseline findings minus current findings)")
    if unchanged != baseline_keys & current_keys:
        raise AssertionError("delta.unchanged is not the intersection of both reports")
    if added & unchanged or removed & unchanged or added & removed:
        raise AssertionError("the three delta categories overlap")
    ok("delta: added, removed and unchanged partition both reports")

    for entry in delta["removed"]:
        finding = entry["finding"]
        if finding["commit"] != C0:
            raise AssertionError(f"removed finding {finding['finding_id']} must keep the baseline commit")
        if finding["detector"] != "BUILDCHECKER":
            raise AssertionError(f"removed finding {finding['finding_id']} must keep the baseline detector")
    for kind in ("added", "unchanged"):
        for entry in delta[kind]:
            finding = entry["finding"]
            if finding["commit"] != C1:
                raise AssertionError(f"{kind} finding {finding['finding_id']} must carry the current commit")
    ok("delta: removed findings keep C0, added/unchanged carry C1")

    counted = {
        "current": {
            "missing": sum(f["type"] == "MISSING" for f in current_report["findings"]),
            "redundant": sum(f["type"] == "REDUNDANT" for f in current_report["findings"]),
        },
        "delta": {"added": len(delta["added"]), "removed": len(delta["removed"]),
                  "unchanged": len(delta["unchanged"])},
    }
    if report["finding_counts"] != counted:
        raise AssertionError("finding_counts does not match the report contents")
    ok("delta: finding_counts matches the reported findings")
    return {"baseline": baseline_report, "current": current_report, "delta": report}


def check_job_context(job: dict, documents: dict) -> None:
    commit = job["input"]["repository"]["commit"]
    if commit != C1:
        raise AssertionError("the successful Job is not bound to the current commit")
    for key, artifact_type in (("actual_graph", "ACTUAL_GRAPH"), ("error_report", "ERROR_REPORT"),
                               ("delta_report", "DELTA_REPORT"), ("build_log", "BUILD_LOG")):
        check_artifact_ref(f"output.{key}", artifact_ref(job, key), artifact_type,
                           job["job_id"], commit)
    for name, document in (("current-actual-graph.json", read_json("current-actual-graph.json")),
                           ("current-error-report.json", documents["current"]),
                           ("delta-report.json", documents["delta"])):
        if (document["producer_job_id"], document["repository_commit"], document["configuration_id"]) != (
            job["job_id"], commit, CONFIGURATION
        ):
            raise AssertionError(f"{name}: document does not match the producing Job")
    ok("Job output: every Artifact is bound to this Job, commit and configuration")

    rejected = read_json("job-failed-baseline-mismatch.json")
    if rejected["error"]["code"] != "BASELINE_2003" or rejected["output"] is not None:
        raise AssertionError("rejected baseline Job must fail with a BASELINE code and no output")
    if rejected["input"]["baseline"] != read_json(
        "request-invalid-baseline-configuration-mismatch.json"
    )["input"]["baseline"]:
        raise AssertionError("the rejected Job does not answer the rejected request")
    ok("baseline rejection: FAILED with BASELINE_2003, output null, request traceable")

    tampered = copy.deepcopy(job)
    tampered["output"]["actual_graph"]["configuration_id"] = "gcc-O2-linux-amd64"
    try:
        check_job_context(tampered, documents)
    except AssertionError:
        ok("tampered Artifact configuration: rejected")
    else:
        raise AssertionError("a changed Artifact configuration was accepted")


def check_handoff(documents: dict) -> None:
    current_findings = {finding_key(finding): finding for finding in documents["current"]["findings"]}
    current_missing = {
        key for key, finding in current_findings.items() if finding["type"] == "MISSING"
    }
    for name, expected in HANDOFF_CASES:
        handoff = read_json(name)
        for field in ("schema_version", "handoff_type", "producer_job_id", "repository_commit",
                      "configuration_id", "delta_report", "current_error_report", "findings"):
            if field not in handoff:
                raise AssertionError(f"{name}: missing {field}")
        if (handoff["producer_job_id"], handoff["repository_commit"], handoff["configuration_id"]) != (
            INCREMENTAL_JOB, C1, CONFIGURATION
        ):
            raise AssertionError(f"{name}: handoff is not bound to the incremental Job and commit")
        check_artifact_ref(f"{name} delta_report", handoff["delta_report"], "DELTA_REPORT",
                           INCREMENTAL_JOB, C1)
        check_artifact_ref(f"{name} current_error_report", handoff["current_error_report"],
                           "ERROR_REPORT", INCREMENTAL_JOB, C1)
        keys = {finding_key(finding) for finding in handoff["findings"]}
        outside = [f for f in handoff["findings"] if f["type"] != "MISSING" or f["commit"] != C1]
        valid_selection = bool(handoff["findings"]) and keys <= current_missing and not outside
        if valid_selection != expected:
            raise AssertionError(
                f"{name}: expected {'a valid MISSING selection' if expected else 'rejection'}"
            )
        if expected:
            ok(f"{name}: only current MISSING findings")
        elif any(finding["type"] != "MISSING" for finding in outside):
            ok(f"{name}: rejected, contains a non-MISSING finding")
        else:
            ok(f"{name}: rejected, contains a finding from the baseline commit")
    if {finding_key(f) for f in read_json("md-fixer-handoff.json")["findings"]} != current_missing:
        raise AssertionError("the valid handoff does not carry every current MISSING finding")
    ok("handoff: carries exactly the current commit's MISSING findings")


def check_partition_tamper(documents: dict) -> None:
    report = copy.deepcopy(documents["delta"])
    report["delta"]["unchanged"].append(report["delta"]["added"].pop())
    baseline_keys = {finding_key(f) for f in documents["baseline"]["findings"]}
    current_keys = {finding_key(f) for f in documents["current"]["findings"]}
    unchanged = {finding_key(entry["finding"]) for entry in report["delta"]["unchanged"]}
    if unchanged == baseline_keys & current_keys:
        raise AssertionError("a moved delta entry was accepted as unchanged")
    ok("tampered delta partition: rejected")


def main() -> None:
    common = read_json_schema("common.schema.json")
    incremental = read_json_schema("incremental-check.schema.json")
    delta = read_json_schema("delta-report.schema.json")
    for schema in (common, incremental, delta):
        Draft202012Validator.check_schema(schema)
    registry = Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema)) for schema in (common, incremental, delta)
    )
    request_validator = Draft202012Validator(
        {"$ref": f"{incremental['$id']}#/$defs/request"}, registry=registry, format_checker=FormatChecker()
    )
    job_validator = Draft202012Validator(
        {"$ref": f"{incremental['$id']}#/$defs/job"}, registry=registry, format_checker=FormatChecker()
    )
    report_validator = Draft202012Validator(
        {"$ref": delta["$id"]}, registry=registry, format_checker=FormatChecker()
    )

    for name, mechanism, expected_code in REQUEST_CASES:
        request = read_json(name)
        errors = list(request_validator.iter_errors(request))
        if mechanism == "SCHEMA_REJECT":
            if not errors:
                raise AssertionError(f"{name}: expected the Schema to reject the request")
            ok(f"{name}: rejected by Schema ({errors[0].message})")
            continue
        if errors:
            raise AssertionError(f"{name}: unexpected Schema error {errors[0].message}")
        code = baseline_error(request)
        if mechanism == "VALID":
            if code is not None:
                raise AssertionError(f"{name}: expected acceptance, got {code}")
            ok(f"{name}: Schema valid and baseline consistent")
        else:
            if code != expected_code:
                raise AssertionError(f"{name}: expected {expected_code}, got {code}")
            ok(f"{name}: baseline rule returns {code}")

    for name, expected in JOB_CASES:
        errors = list(job_validator.iter_errors(read_json(name)))
        if bool(not errors) != expected:
            detail = errors[0].message if errors else "unexpectedly valid"
            raise AssertionError(f"{name}: {detail}")
        ok(f"{name}: {'valid' if expected else 'rejected'}")

    for name in ("delta-report.json",):
        errors = list(report_validator.iter_errors(read_json(name)))
        if errors:
            raise AssertionError(f"{name}: {errors[0].message}")
        ok(f"{name}: valid DELTA_REPORT")

    documents = check_reports_and_delta()
    check_graphs()
    success = read_json("job-succeeded.json")
    if success["output"]["finding_counts"] != documents["delta"]["finding_counts"]:
        raise AssertionError("Job finding_counts does not match the delta report")
    if success["output"]["delta_report"] != {
        "artifact_id": "delta-report-c1-01",
        "type": "DELTA_REPORT",
        "uri": "artifact://a06/c1/delta-report.json",
        "media_type": "application/json",
        "producer_job_id": INCREMENTAL_JOB,
        "repository_commit": C1,
        "configuration_id": CONFIGURATION,
    }:
        raise AssertionError("Job does not reference the validated delta report")
    ok("Job: finding_counts and delta_report reference match the delta report")
    check_job_context(success, documents)
    check_handoff(documents)
    check_partition_tamper(documents)
    print(f"\n{PASSED} checks passed")


def read_json_schema(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
