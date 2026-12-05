"""Read test data files and turn them into pytest parameters.

Used with @pytest.mark.parametrize so each row in a CSV/JSON file becomes its own test,
with a readable test id (the row's case_id) in the report:

    test_invalid_login[locked_out_user]  PASSED
    test_invalid_login[wrong_password]   PASSED
"""
import csv
import json
from pathlib import Path

import pytest

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_csv(file_name: str) -> list[dict]:
    with open(DATA_DIR / file_name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_json(file_name: str):
    with open(DATA_DIR / file_name, encoding="utf-8") as f:
        return json.load(f)


def as_params(rows: list[dict], *fields: str) -> list:
    """Rows -> pytest.param(...) objects, each with id = row['case_id']."""
    return [pytest.param(*(row[f] for f in fields), id=row["case_id"]) for row in rows]
