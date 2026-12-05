from datetime import datetime
from unittest.mock import MagicMock, patch

from models.quiz import Quiz, QuizQuestion, Accommodation
from repositories.quiz_repository import QuizRepository
from repositories.repository_factory import RepositoryFactory


def test_quiz_creation():
    quiz = Quiz(
        1,
        1,
        "Week 1 Quiz",
        30,
        datetime(2026, 12, 1),
        datetime(2026, 12, 30),
        2,
        True,
        True,
        False
    )

    assert quiz.id == 1
    assert quiz.title == "Week 1 Quiz"
    assert quiz.duration_minutes == 30
    assert quiz.max_attempts == 2
    assert quiz.is_published is False


def test_quiz_question_creation():
    question = QuizQuestion(1, 2, 1)

    assert question.quiz_id == 1
    assert question.question_id == 2
    assert question.position == 1


def test_accommodation_creation():
    accommodation = Accommodation(1, 1, 3, 15, 1)

    assert accommodation.extra_minutes == 15
    assert accommodation.extra_attempts == 1


@patch("repositories.quiz_repository.DatabaseConnection")
def test_factory_returns_quiz_repo(mock_db):
    repo = RepositoryFactory.get_repository("quiz")

    assert isinstance(repo, QuizRepository)


@patch("repositories.quiz_repository.DatabaseConnection")
def test_get_quiz_by_id(mock_db):
    fake_connection = MagicMock()
    fake_cursor = MagicMock()

    fake_cursor.fetchone.return_value = {
        "id": 1,
        "course_id": 1,
        "title": "Week 1 Quiz",
        "duration_minutes": 30,
        "start_time": datetime(2026, 12, 1),
        "end_time": datetime(2026, 12, 30),
        "max_attempts": 2,
        "shuffle": True,
        "show_answers": True,
        "is_published": False
    }

    fake_connection.cursor.return_value = fake_cursor

    mock_db.return_value.get_connection.return_value = (
        fake_connection
    )

    repo = QuizRepository()
    quiz = repo.get_by_id(1)

    assert quiz.id == 1
    assert quiz.duration_minutes == 30


def test_quiz_route_requires_login(client):
    response = client.get("/quizzes/course/1")

    assert response.status_code == 403


def test_invalid_quiz_duration(client, monkeypatch):
    monkeypatch.setitem(
        client.application.config,
        "SECRET_KEY",
        "test-secret"
    )

    with client.session_transaction() as session:
        session["user_id"] = 2
        session["role"] = "instructor"

    response = client.post(
        "/quizzes/",
        json={
            "course_id": 1,
            "title": "Test Quiz",
            "duration_minutes": -10
        }
    )

    assert response.status_code == 400