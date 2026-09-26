"""Validate the BuildChecker E2 examples without fetching remote schemas."""

import copy
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource


ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = Path(__file__).resolve().parent
SCHEMAS = ROOT / "contracts" / "schemas"
CASES = [
    ("request", "request-valid.json", True),
    ("request", "request-invalid-job-type.json", False),
    ("request", "request-invalid-commit.json", False),
    ("request", "request-invalid-image.json", False),
    ("request", "../interop/a06-b06/full-check-from-draft-v3.json", True),
    ("job", "job-queued.json", True),
    ("job", "job-succeeded.json", True),
    ("job", "job-failed.json", True),
    ("job", "job-invalid-success-output.json", False),
    ("job", "job-invalid-failed-no-error.json", False),
    ("report", "error-report.json", True),
    ("report", "error-report-invalid-detector.json", False),
]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def check_graphs() -> None:
    job = read_json(EXAMPLES / "job-succeeded.json")
    commit = job["input"]["repository"]["commit"]
    configuration = job["input"]["runtime_environment"]["configuration_id"]
    for kind, name, output_key, artifact_type, expected_edge in (
        ("ACTUAL", "actual-graph.json", "actual_graph", "ACTUAL_GRAPH", "config.h"),
        ("DECLARED", "declared-graph.json", "declared_graph", "DECLARED_GRAPH", "unused.h"),
    ):
        graph = read_json(EXAMPLES / name)
        reference = job["output"][output_key]
        for field in (
            "schema_version", "graph_kind", "repository_commit",
            "configuration_id", "producer_job_id", "edges",
        ):
            if field not in graph:
                raise AssertionError(f"{name}: missing {field}")
        if graph["schema_version"] != "1.0.0" or graph["graph_kind"] != kind:
            raise AssertionError(f"{name}: wrong version or graph kind")
        if graph["repository_commit"] != commit or graph["configuration_id"] != configuration:
            raise AssertionError(f"{name}: graph does not match Job input")
        if graph["producer_job_id"] != job["job_id"]:
            raise AssertionError(f"{name}: wrong producer Job")
        if reference["type"] != artifact_type or reference["producer_job_id"] != job["job_id"]:
            raise AssertionError(f"{name}: wrong Artifact reference")
        if reference["repository_commit"] != commit or reference["configuration_id"] != configuration:
            raise AssertionError(f"{name}: Artifact reference does not match Job input")
        if not any(edge.get("target") == "main.o" and edge.get("dependency") == expected_edge
                   for edge in graph["edges"]):
            raise AssertionError(f"{name}: expected edge missing")
        print(f"PASS {name}: metadata and expected edge")


def check_context(job: dict, documents: list[dict]) -> None:
    producer = job["job_id"]
    commit = job["input"]["repository"]["commit"]
    configuration = job["input"]["runtime_environment"]["configuration_id"]
    for name, reference in job["output"].items():
        if name == "finding_counts":
            continue
        if (reference["producer_job_id"], reference["repository_commit"], reference["configuration_id"]) != (
            producer, commit, configuration
        ):
            raise AssertionError(f"{name}: Artifact reference does not match Job")
    for document in documents:
        if (document["producer_job_id"], document["repository_commit"], document["configuration_id"]) != (
            producer, commit, configuration
        ):
            raise AssertionError("graph or report does not match Job")


def check_report_and_context() -> None:
    job = read_json(EXAMPLES / "job-succeeded.json")
    report = read_json(EXAMPLES / "error-report.json")
    actual = read_json(EXAMPLES / "actual-graph.json")
    declared = read_json(EXAMPLES / "declared-graph.json")
    check_context(job, [report, actual, declared])
    counts = job["output"]["finding_counts"]
    if counts != {
        "missing": sum(f["type"] == "MISSING" for f in report["findings"]),
        "redundant": sum(f["type"] == "REDUNDANT" for f in report["findings"]),
    }:
        raise AssertionError("finding counts do not match report")
    for finding in report["findings"]:
        if finding["commit"] != report["repository_commit"] or finding["configuration_id"] != report["configuration_id"]:
            raise AssertionError("finding does not match report")
    tampered = copy.deepcopy(job)
    tampered["output"]["actual_graph"]["repository_commit"] = "2" * 40
    try:
        check_context(tampered, [report, actual, declared])
    except AssertionError:
        print("PASS changed Artifact commit: rejected")
    else:
        raise AssertionError("changed Artifact commit was accepted")
    print("PASS report and Artifact context: consistent")


def main() -> None:
    common = read_json(SCHEMAS / "common.schema.json")
    full = read_json(SCHEMAS / "full-check.schema.json")
    report_schema = read_json(SCHEMAS / "error-report.schema.json")
    for schema in (common, full, report_schema):
        Draft202012Validator.check_schema(schema)

    registry = Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema))
        for schema in (common, full, report_schema)
    )
    for definition, name, expected in CASES:
        wrapper = {"$ref": report_schema["$id"] if definition == "report" else f"{full['$id']}#/$defs/{definition}"}
        validator = Draft202012Validator(
            wrapper, registry=registry, format_checker=FormatChecker()
        )
        errors = list(validator.iter_errors(read_json(EXAMPLES / name)))
        actual = not errors
        if actual != expected:
            detail = errors[0].message if errors else "unexpectedly valid"
            raise AssertionError(f"{name}: {detail}")
        print(f"PASS {name}: {'valid' if actual else 'rejected'}")
    job_validator = Draft202012Validator(
        {"$ref": f"{full['$id']}#/$defs/job"},
        registry=registry,
        format_checker=FormatChecker(),
    )
    timed_out = read_json(EXAMPLES / "job-failed.json")
    timed_out["status"] = "TIMED_OUT"
    if job_validator.is_valid(timed_out):
        raise AssertionError("TIMED_OUT Job accepted EXEC_4001 instead of EXEC_4002")
    timed_out["error"]["code"] = "EXEC_4002"
    if not job_validator.is_valid(timed_out):
        raise AssertionError("TIMED_OUT Job rejected EXEC_4002")
    print("PASS TIMED_OUT error code: EXEC_4002 required")
    check_graphs()
    check_report_and_context()


if __name__ == "__main__":
    main()
