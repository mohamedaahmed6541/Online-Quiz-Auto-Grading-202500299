from datetime import datetime
from unittest.mock import MagicMock, patch

from models.course import Course
from models.quiz import Quiz
from models.question import Question
from repositories.quiz_repository import QuizRepository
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
    quiz_repo = MagicMock()
    question_repo = MagicMock()

    course = Course(
        1, "Software Engineering", "XYZ-123", 2
    )

    quiz = Quiz(
        1, 1, "Test Quiz", 10,
        datetime(2026, 12, 5, 9),
        datetime(2026, 12, 10, 12),
        1, True, True, False
    )

    question = Question(
        1, 1, "What is MVC?", "mcq",
        "easy", "Design", 2, "Design pattern"
    )

    course_repo.get_all.return_value = [course]
    course_repo.get_by_id.return_value = course

    quiz_repo.get_by_id.return_value = quiz
    quiz_repo.list_for_course.return_value = [quiz]
    quiz_repo.list_linked_questions.return_value = []
    quiz_repo.create_draft.return_value = 1
    quiz_repo.publish_draft.return_value = True

    question_repo.get_by_id.return_value = question
    question_repo.get_by_course.return_value = [question]

    repositories = {
        "course": course_repo,
        "quiz": quiz_repo,
        "question": question_repo,
        "notification": MagicMock()
    }

    mock_factory.get_repository.side_effect = repositories.get

    return course_repo, quiz_repo, question_repo


def quiz_data():
    return {
        "course_id": "1",
        "title": "Software Quiz",
        "duration_minutes": "10",
        "start_time": "2026-12-05T09:00",
        "end_time": "2026-12-10T12:00",
        "max_attempts": "1",
        "shuffle": "on",
        "show_answers": "on"
    }


def test_quiz_creation():
    quiz = Quiz(
        1, 1, "Test Quiz", 10,
        datetime(2026, 12, 5, 9),
        datetime(2026, 12, 10, 12),
        1, True, True, False
    )

    assert quiz.id == 1
    assert quiz.title == "Test Quiz"
    assert quiz.duration_minutes == 10
    assert not quiz.is_published


@patch("repositories.base_repository.DatabaseConnection")
def test_factory_returns_quiz_repository(mock_db):
    repo = RepositoryFactory.get_repository("quiz")

    assert isinstance(repo, QuizRepository)


def test_quiz_route_requires_login(client):
    response = client.get("/quizzes/dashboard")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


@patch("controllers.quiz_controller.RepositoryFactory")
def test_instructor_dashboard(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    prepare_repositories(mock_factory)

    response = client.get("/quizzes/dashboard")

    assert response.status_code == 200
    assert b"Instructor Dashboard" in response.data


@patch("controllers.quiz_controller.RepositoryFactory")
def test_create_quiz(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    response = client.post(
        "/quizzes/create",
        data=quiz_data()
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/quizzes/1/builder"

    quiz_repo.create_draft.assert_called_once()


@patch("controllers.quiz_controller.RepositoryFactory")
def test_invalid_quiz_duration(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    data = quiz_data()
    data["duration_minutes"] = "0"

    response = client.post("/quizzes/create", data=data)

    assert b"Duration must be greater than zero." in response.data

    quiz_repo.create_draft.assert_not_called()


@patch("controllers.quiz_controller.RepositoryFactory")
def test_invalid_quiz_dates(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    data = quiz_data()
    data["end_time"] = "2026-12-04T09:00"

    response = client.post("/quizzes/create", data=data)

    assert b"End time must be later than start time." in response.data

    quiz_repo.create_draft.assert_not_called()


@patch("controllers.quiz_controller.RepositoryFactory")
def test_invalid_max_attempts(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    data = quiz_data()
    data["max_attempts"] = "0"

    response = client.post("/quizzes/create", data=data)

    assert b"Maximum attempts must be at least one." in response.data

    quiz_repo.create_draft.assert_not_called()


@patch("controllers.quiz_controller.RepositoryFactory")
def test_add_manual_question(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    response = client.post(
        "/quizzes/1/add",
        data={"question_id": "1"}
    )

    assert response.status_code == 200
    assert b"Question added successfully." in response.data

    quiz_repo.add_bank_question.assert_called_once_with(1, 1)


@patch("controllers.quiz_controller.RepositoryFactory")
def test_duplicate_question(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    quiz_repo.list_linked_questions.return_value = [
        question_repo.get_by_id.return_value
    ]

    response = client.post(
        "/quizzes/1/add",
        data={"question_id": "1"}
    )

    assert b"Question already added." in response.data

    quiz_repo.add_bank_question.assert_not_called()


@patch("controllers.quiz_controller.RepositoryFactory")
def test_question_from_another_course(
    mock_factory, client, monkeypatch
):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    question_repo.get_by_id.return_value.course_id = 2

    response = client.post(
        "/quizzes/1/add",
        data={"question_id": "1"}
    )

    assert b"Question must belong to the quiz course." in response.data

    quiz_repo.add_bank_question.assert_not_called()


@patch("controllers.quiz_controller.RepositoryFactory")
def test_add_random_questions(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    question = question_repo.get_by_id.return_value

    quiz_repo.random_bank_questions.return_value = [question]

    response = client.post(
        "/quizzes/1/random",
        data={"count": "1", "topic": "Design"}
    )

    assert b"1 random questions added successfully." in response.data

    quiz_repo.random_bank_questions.assert_called_once_with(
        1, 1, 1, "Design"
    )

    quiz_repo.add_bank_question.assert_called_once_with(1, 1)


@patch("controllers.quiz_controller.RepositoryFactory")
def test_not_enough_random_questions(
    mock_factory, client, monkeypatch
):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    quiz_repo.random_bank_questions.return_value = []

    response = client.post(
        "/quizzes/1/random",
        data={"count": "5"}
    )

    assert b"Not enough available questions." in response.data

    quiz_repo.add_bank_question.assert_not_called()


@patch("controllers.quiz_controller.RepositoryFactory")
def test_publish_empty_quiz(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    response = client.post("/quizzes/1/publish")

    assert b"Cannot publish an empty quiz." in response.data

    quiz_repo.publish_draft.assert_not_called()
    alerts = mock_factory.get_repository("notification")
    alerts.create_for_course.assert_not_called()


@patch("controllers.quiz_controller.RepositoryFactory")
def test_publish_quiz(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    quiz_repo.list_linked_questions.return_value = [
        question_repo.get_by_id.return_value
    ]

    response = client.post("/quizzes/1/publish")

    assert b"Quiz published successfully." in response.data

    quiz_repo.publish_draft.assert_called_once_with(1)


@patch("controllers.quiz_controller.RepositoryFactory")
def test_publish_notifies_course_once(mock_factory, client, monkeypatch):
    login_as_instructor(client, monkeypatch)
    course_repo, quiz_repo, question_repo = prepare_repositories(mock_factory)
    quiz_repo.get_by_id.return_value.course_id = 9
    course_repo.get_by_id.return_value.id = 9
    question = question_repo.get_by_id.return_value
    question.course_id = 9
    quiz_repo.list_linked_questions.return_value = [question]
    alerts = mock_factory.get_repository("notification")

    client.post("/quizzes/1/publish")
    client.post("/quizzes/1/publish")

    quiz_repo.publish_draft.assert_called_once_with(1)
    alerts.create_for_course.assert_called_once_with(
        9, "New quiz published: Test Quiz", "quiz_published"
    )


@patch("controllers.quiz_controller.RepositoryFactory")
def test_no_notification_if_another_request_published(
    mock_factory, client, monkeypatch
):
    login_as_instructor(client, monkeypatch)
    _, quiz_repo, question_repo = prepare_repositories(mock_factory)
    quiz_repo.list_linked_questions.return_value = [
        question_repo.get_by_id.return_value
    ]
    quiz_repo.publish_draft.return_value = False
    alerts = mock_factory.get_repository("notification")

    client.post("/quizzes/1/publish")

    quiz_repo.publish_draft.assert_called_once_with(1)
    alerts.create_for_course.assert_not_called()


@patch("controllers.quiz_controller.RepositoryFactory")
def test_instructor_cannot_access_other_quiz(
    mock_factory, client, monkeypatch
):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    course_repo.get_by_id.return_value.instructor_id = 99

    response = client.get("/quizzes/1/builder")

    assert response.status_code == 302
    assert response.headers["Location"] == "/quizzes/dashboard"


@patch("controllers.quiz_controller.RepositoryFactory")
def test_cannot_edit_published_quiz(
    mock_factory, client, monkeypatch
):
    login_as_instructor(client, monkeypatch)

    course_repo, quiz_repo, question_repo = prepare_repositories(
        mock_factory
    )

    quiz_repo.get_by_id.return_value.is_published = True

    response = client.post(
        "/quizzes/1/add",
        data={"question_id": "1"}
    )

    assert b"Published quizzes cannot be edited." in response.data

    quiz_repo.add_bank_question.assert_not_called()
