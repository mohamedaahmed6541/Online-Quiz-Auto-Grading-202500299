from unittest.mock import MagicMock, patch

from models.question import Question, Option
from repositories.question_repository import QuestionRepository
from repositories.repository_factory import RepositoryFactory


def test_question_creation():
    question = Question(
        1,
        1,
        "What does MVC stand for?",
        "mcq",
        "easy",
        "Software Design",
        2,
        "Model View Controller"
    )

    assert question.id == 1
    assert question.course_id == 1
    assert question.type == "mcq"
    assert question.points == 2


def test_option_creation():
    option = Option(
        1,
        1,
        "Model View Controller",
        True
    )

    assert option.id == 1
    assert option.question_id == 1
    assert option.is_correct is True


def test_option_hides_correct_answer():
    option = Option(1, 1, "MVC", True)

    assert "is_correct" not in option.to_dict()
    assert option.to_dict(True)["is_correct"] is True


@patch("repositories.question_repository.DatabaseConnection")
def test_factory_returns_question_repo(mock_db):
    repo = RepositoryFactory.get_repository("question")

    assert isinstance(repo, QuestionRepository)


@patch("repositories.question_repository.DatabaseConnection")
def test_get_question_by_id(mock_db):
    fake_connection = MagicMock()
    fake_cursor = MagicMock()

    fake_cursor.fetchone.return_value = {
        "id": 1,
        "course_id": 1,
        "text": "What is MVC?",
        "type": "mcq",
        "difficulty": "easy",
        "topic": "Software Design",
        "points": 2,
        "explanation": "Model View Controller"
    }

    fake_connection.cursor.return_value = fake_cursor

    mock_db.return_value.get_connection.return_value = (
        fake_connection
    )

    repo = QuestionRepository()
    question = repo.get_by_id(1)

    assert question.id == 1
    assert question.text == "What is MVC?"

    fake_cursor.close.assert_called_once()


def test_question_route_requires_login(client):
    response = client.get("/questions/course/1")

    assert response.status_code == 403


def test_invalid_question_type(client, monkeypatch):
    monkeypatch.setitem(
        client.application.config,
        "SECRET_KEY",
        "test-secret"
    )

    with client.session_transaction() as session:
        session["user_id"] = 2
        session["role"] = "instructor"

    response = client.post(
        "/questions/",
        json={
            "course_id": 1,
            "text": "Test question",
            "type": "invalid"
        }
    )

    assert response.status_code == 400