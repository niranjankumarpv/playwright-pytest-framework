"""JSON schema validation for API responses.

A schema checks the SHAPE of a response (required fields, types, ranges) in one line,
instead of writing ten separate asserts for every field.
"""
import json
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "api" / "schemas"


def load_schema(name: str) -> dict:
    with open(SCHEMA_DIR / f"{name}.json", encoding="utf-8") as f:
        return json.load(f)


def assert_matches_schema(body: dict, schema_name: str) -> None:
    """Fails with EVERY schema problem listed, not just the first one."""
    validator = Draft202012Validator(load_schema(schema_name))
    errors = sorted(validator.iter_errors(body), key=lambda e: list(e.path))
    if errors:
        lines = [f"- {'/'.join(map(str, e.path)) or '(root)'}: {e.message}" for e in errors]
        raise AssertionError(f"Response does not match schema '{schema_name}':\n" + "\n".join(lines))
