import csv
from io import StringIO
from core.results_exporter import ResultsExporter


def test_empty_results_export_contains_header():
    rows = list(csv.reader(StringIO(ResultsExporter().export([]))))
    assert rows == [["Student ID", "Name", "Email", "Attempt", "Score",
                     "Total points", "Percent", "Submitted at"]]


def test_export_quotes_and_formula_safeguard():
    data = [
        {"student_id": 1, "name": "Doe, Jane", "email": "j@example.com",
         "attempt_number": 2, "score": 9, "total_points": 10, "percent": 90,
         "submit_time": None},
        {"student_id": 2, "name": "=1+1", "email": "@example.com",
         "attempt_number": 1, "score": 1, "total_points": 3,
         "percent": 33.3333, "submit_time": None}
    ]
    rows = list(csv.DictReader(StringIO(ResultsExporter().export(data))))
    assert rows[0]["Name"] == "Doe, Jane"
    assert rows[0]["Attempt"] == "2"
    assert rows[0]["Percent"] == "90.00"
    assert rows[1]["Name"] == "'=1+1"
    assert rows[1]["Email"] == "'@example.com"
    assert rows[1]["Percent"] == "33.33"
