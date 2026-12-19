import csv
from datetime import datetime, timedelta
from io import StringIO
from unittest.mock import patch

import pytest

from controllers.analytics_controller import best_results, summarize, analyze_questions
from models.quiz import Quiz
from repositories.analytics_repository import AnalyticsRepository
from repositories.repository_factory import RepositoryFactory


def result(student, score, attempt=1, total=100, name=None):
    return dict(attempt_id=student * 10 + attempt, student_id=student,
                name=name or f"Student {student}", email=f"s{student}@example.com",
                attempt_number=attempt, score=score, total_points=total,
                submit_time=datetime(2025, 12, 10))


def quiz(**changes):
    fields = dict(id=7, course_id=1, title="Midterm", duration_minutes=30,
                  start_time=datetime(2025, 12, 1), end_time=datetime(2025, 12, 10),
                  max_attempts=2, shuffle=False,
                  show_answers=False, is_published=True)
    fields.update(changes)
    return Quiz(**fields)


@pytest.fixture
def repo(client):
    with client.session_transaction() as session:
        session["user_id"] = 2
        session["role"] = "instructor"
    with patch("controllers.analytics_controller.RepositoryFactory") as factory:
        repository = factory.get_repository.return_value
        repository.get_quiz.return_value = quiz()
        repository.get_results.return_value = [result(3, 80), result(4, 30),
                                                result(3, 95, attempt=2)]
        repository.get_question_results.return_value = []
        yield repository


def test_percentage_uses_actual_total_and_best_attempt():
    best = best_results([
        result(1, 9, total=10), result(1, 14, attempt=2, total=20),
        result(1, 18, attempt=3, total=20), result(2, 0, total=0)
    ])
    assert len(best) == 1
    assert best[0]["percent"] == 90
    assert best[0]["attempt_number"] == 3


def test_distribution_and_statistics():
    rows = best_results([result(i + 1, score) for i, score in enumerate(
        (0, 49.99, 50, 59.99, 60, 70, 80, 89.99, 90, 100)
    )])
    stats, bands = summarize(rows)
    assert [b["count"] for b in bands] == [2, 2, 1, 1, 2, 2]
    assert sum(b["width"] for b in bands) == 100
    assert stats["pass_rate"] == 80
    assert stats["median"] == 65
    assert stats["lowest"] == 0
    assert stats["highest"] == 100
    assert stats["average"] == pytest.approx(64.997)


def test_empty_statistics():
    stats, bands = summarize([])
    assert stats is None
    assert all(b["count"] == 0 and b["width"] == 0 for b in bands)


def test_question_analysis_filters_attempts_and_flags():
    ranked = best_results([result(i, i * 10) for i in range(1, 7)])
    rows = []
    for r in ranked:
        for q, correct in [(1, r["percent"] >= 40), (2, True), (3, False)]:
            rows.append(dict(attempt_id=r["attempt_id"], question_id=q,
                             text=f"Q{q}", is_correct=correct))
    rows.append(dict(attempt_id=999, question_id=4, text="ignored", is_correct=True))
    items = analyze_questions(ranked, rows)
    assert len(items) == 3
    assert items[0]["difficulty"] == .5
    assert items[0]["discrimination"] == 1
    assert items[1]["flags"] == "Very easy, Low discrimination"
    assert items[2]["flags"] == "Very hard, Low discrimination"
    assert analyze_questions(ranked[:1], rows)[0]["discrimination"] is None


@pytest.mark.parametrize("role", [None, "student", "admin"])
@patch("controllers.analytics_controller.RepositoryFactory")
def test_instructor_only(factory, client, role):
    with client.session_transaction() as session:
        if role:
            session["role"] = role
    for path in ("/analytics/7", "/analytics/7/csv"):
        response = client.get(path)
        assert response.status_code == 302
        assert response.location == "/login"
    factory.get_repository.assert_not_called()


def test_quiz_ownership(client, repo):
    repo.get_quiz.return_value = None
    for path in ("/analytics/8", "/analytics/8/csv"):
        assert client.get(path).status_code == 404
    repo.get_quiz.assert_called_with(8, 2)
    repo.get_results.assert_not_called()


@pytest.mark.parametrize("changes", [
    {"is_published": False},
    {"end_time": datetime.now() + timedelta(days=1)}
])
def test_results_only_after_published_quiz_closes(client, repo, changes):
    repo.get_quiz.return_value = quiz(**changes)
    assert b"after a published quiz closes" in client.get("/analytics/7").data
    assert client.get("/analytics/7/csv").status_code == 403
    repo.get_results.assert_not_called()
    repo.get_question_results.assert_not_called()


def test_results_page_and_print_controls(client, repo):
    repo.get_question_results.return_value = [
        dict(attempt_id=32, question_id=5, text="Question 5", is_correct=True)
    ]
    response = client.get("/analytics/7")
    assert response.status_code == 200
    for expected in (b"62.50%", b"95.00%", b"30.00%", b"50.00%",
                     b"Grade distribution", b"Best graded attempt",
                     b"Question 5", b"Print Results", b"window.print()",
                     b"css/print.css", b"Export CSV"):
        assert expected in response.data
    repo.get_results.assert_called_once_with(7)
    repo.get_question_results.assert_called_once_with(7)
    assert b"@media print" in client.get("/static/css/print.css").data


def test_no_graded_results(client, repo):
    repo.get_results.return_value = []
    assert b"No graded results yet" in client.get("/analytics/7").data
    assert len(list(csv.reader(StringIO(client.get("/analytics/7/csv").text)))) == 1


def test_csv_matches_display_and_escapes_formula(client, repo):
    repo.get_results.return_value = [
        result(3, 80, name="=1+1"), result(3, 95, attempt=2, name="=1+1"),
        result(4, 30, name="Doe, Jane")
    ]
    response = client.get("/analytics/7/csv")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert response.headers["Content-Disposition"] == "attachment; filename=quiz-7-results.csv"
    assert response.headers["Cache-Control"] == "no-store"
    records = list(csv.DictReader(StringIO(response.text)))
    assert len(records) == 2
    assert records[0]["Name"] == "'=1+1"
    assert records[0]["Attempt"] == "2"
    assert records[0]["Percent"] == "95.00"
    assert records[1]["Name"] == "Doe, Jane"


@patch("repositories.base_repository.DatabaseConnection")
def test_repository_filters_ownership_and_graded_attempts(connection):
    repo = RepositoryFactory.get_repository("analytics")
    assert isinstance(repo, AnalyticsRepository)
    cursor = repo.db.cursor.return_value
    cursor.fetchone.side_effect = [vars(quiz()), None]
    assert repo.get_quiz(7, 2).id == 7
    sql, args = cursor.execute.call_args.args
    assert "c.instructor_id = %s" in sql
    assert args == (7, 2)
    assert repo.get_quiz(8, 2) is None
    cursor.fetchall.return_value = [result(3, 95)]
    assert repo.get_results(7)[0]["score"] == 95
    sql, args = cursor.execute.call_args.args
    assert "a.status = 'graded'" in sql
    assert "attempt_question_order" in sql
    assert args == (7,)
    cursor.fetchall.return_value = [
        dict(attempt_id=31, question_id=5, text="Question 5", is_correct=True)
    ]
    assert repo.get_question_results(7)[0]["question_id"] == 5
    sql, args = cursor.execute.call_args.args
    assert "a.status = 'graded'" in sql and "LEFT JOIN answers" in sql
    assert args == (7,)
