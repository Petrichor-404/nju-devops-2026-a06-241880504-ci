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
]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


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


if __name__ == "__main__":
    main()
