"""Validate the BuildChecker E2 examples without fetching remote schemas."""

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
    ("job", "job-queued.json", True),
    ("job", "job-succeeded.json", True),
    ("job", "job-failed.json", True),
    ("job", "job-invalid-success-output.json", False),
    ("job", "job-invalid-failed-no-error.json", False),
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


def main() -> None:
    common = read_json(SCHEMAS / "common.schema.json")
    full = read_json(SCHEMAS / "full-check.schema.json")
    for schema in (common, full):
        Draft202012Validator.check_schema(schema)

    registry = Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema))
        for schema in (common, full)
    )
    for definition, name, expected in CASES:
        wrapper = {"$ref": f"{full['$id']}#/$defs/{definition}"}
        validator = Draft202012Validator(
            wrapper, registry=registry, format_checker=FormatChecker()
        )
        errors = list(validator.iter_errors(read_json(EXAMPLES / name)))
        actual = not errors
        if actual != expected:
            detail = errors[0].message if errors else "unexpectedly valid"
            raise AssertionError(f"{name}: {detail}")
        print(f"PASS {name}: {'valid' if actual else 'rejected'}")
    check_graphs()


if __name__ == "__main__":
    main()
