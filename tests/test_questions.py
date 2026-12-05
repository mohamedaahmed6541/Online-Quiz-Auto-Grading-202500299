from unittest.mock import MagicMock, patch

from models.course import Course
from models.question import Question, Option
from repositories.question_repository import QuestionRepository
from repositories.repository_factory import RepositoryFactory


def login_as_instructor(client, monkeypatch):
    monkeypatch.setitem(
        client.application.config,
        "SECRET_KEY",
        "test-secret"
    )

    with client.session_transaction() as session:
        session["user_id"] = 2
        session["name"] = "Dr. Smith"
        session["role"] = "instructor"


def prepare_repositories(mock_factory):
    course_repo = MagicMock()
    question_repo = MagicMock()

    course = Course(1, "Software Engineering", "XYZ-123", 2)

    course_repo.get_by_id.return_value = course
    course_repo.get_all.return_value = [course]

    question_repo.get_by_course.return_value = []
    question_repo.create.return_value = 1

    repositories = {
        "course": course_repo,
        "question": question_repo
    }

    mock_factory.get_repository.side_effect = repositories.get

    return course_repo, question_repo


def question_data(question_type="mcq"):
    return {
        "course_id": "1",
        "text": "What is MVC?",
        "type": question_type,
        "difficulty": "easy",
        "topic": "Design",
        "points": "2",
        "explanation": "MVC is a design pattern.",
        "option_text": ["MVC", "Factory", "Singleton", ""],
        "correct_options": ["1"]
    }


def test_question_creation():
    question = Question(
        1, 1, "What is MVC?", "mcq",
        "easy", "Design", 2, "MVC pattern"
    )

    assert question.id == 1
    assert question.type == "mcq"
    assert question.points == 2


def test_option_creation():
    option = Option(1, 1, "MVC", True)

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
    connection = MagicMock()
    cursor = MagicMock()

    cursor.fetchone.return_value = {
        "id": 1,
        "course_id": 1,
        "text": "What is MVC?",
        "type": "mcq",
        "difficulty": "easy",
        "topic": "Design",
        "points": 2,
        "explanation": "MVC pattern"
    }

    connection.cursor.return_value = cursor
    mock_db.return_value.get_connection.return_value = connection

    repo = QuestionRepository()
    question = repo.get_by_id(1)

    assert question.id == 1
    assert question.type == "mcq"

    cursor.close.assert_called_once()


def test_question_route_requires_login(client):
    response = client.get("/questions/course/1")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


@patch("controllers.question_controller.RepositoryFactory")
def test_invalid_question_type(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    course_repo, question_repo = prepare_repositories(mock_factory)

    response = client.post(
        "/questions/",
        data=question_data("invalid")
    )

    assert b"Invalid question type." in response.data
    question_repo.create.assert_not_called()


@patch("controllers.question_controller.RepositoryFactory")
def test_create_mcq(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    course_repo, question_repo = prepare_repositories(mock_factory)

    response = client.post("/questions/", data=question_data())

    assert response.status_code == 200
    assert b"Question added successfully." in response.data

    question_repo.create.assert_called_once()


@patch("controllers.question_controller.RepositoryFactory")
def test_create_true_false(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    course_repo, question_repo = prepare_repositories(mock_factory)

    data = question_data("true_false")
    data["true_false_correct"] = "True"

    response = client.post("/questions/", data=data)

    assert b"Question added successfully." in response.data

    options = question_repo.create.call_args.args[-1]

    assert options == [
        {"text": "True", "is_correct": True},
        {"text": "False", "is_correct": False}
    ]


@patch("controllers.question_controller.RepositoryFactory")
def test_create_multi_select(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    course_repo, question_repo = prepare_repositories(mock_factory)

    data = question_data("multi_select")
    data["correct_options"] = ["1", "2"]

    response = client.post("/questions/", data=data)

    assert b"Question added successfully." in response.data

    options = question_repo.create.call_args.args[-1]

    assert sum(option["is_correct"] for option in options) == 2


@patch("controllers.question_controller.RepositoryFactory")
def test_mcq_rejects_multiple_answers(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    course_repo, question_repo = prepare_repositories(mock_factory)

    data = question_data()
    data["correct_options"] = ["1", "2"]

    response = client.post("/questions/", data=data)

    assert b"Exactly one correct answer is required." in response.data
    question_repo.create.assert_not_called()


@patch("controllers.question_controller.RepositoryFactory")
def test_invalid_points(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    course_repo, question_repo = prepare_repositories(mock_factory)

    data = question_data()
    data["points"] = "-1"

    response = client.post("/questions/", data=data)

    assert b"Points must be greater than zero." in response.data
    question_repo.create.assert_not_called()


@patch("controllers.question_controller.RepositoryFactory")
def test_instructor_cannot_access_other_course(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    course_repo, question_repo = prepare_repositories(mock_factory)

    course_repo.get_by_id.return_value = Course(
        2, "Database", "DB-202", 99
    )

    response = client.get("/questions/course/2")

    assert response.status_code == 302
    question_repo.get_by_course.assert_not_called()


@patch("controllers.question_controller.RepositoryFactory")
def test_multi_select_requires_correct_answer(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    course_repo, question_repo = prepare_repositories(mock_factory)

    data = question_data("multi_select")
    data["correct_options"] = []

    response = client.post("/questions/", data=data)

    assert b"At least one correct answer is required." in response.data
    question_repo.create.assert_not_called()
