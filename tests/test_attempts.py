from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
from models.attempt import Attempt
from models.quiz import Quiz


def make_quiz(start_offset_days=-1, end_offset_days=30, max_attempts=2, published=True):
    now = datetime.now()
    return Quiz(1, 1, "Week 1 Quiz", 30, now + timedelta(days=start_offset_days),
                now + timedelta(days=end_offset_days), max_attempts, True, True, published)


def login_as_student(client):
    with client.session_transaction() as session:
        session["user_id"] = 3
        session["name"] = "Student One"
        session["role"] = "student"


def test_can_start_open_quiz():
    assert Attempt.can_start(make_quiz(), 0, datetime.now()) is None


def test_cannot_start_before_window():
    quiz = make_quiz(start_offset_days=1)
    assert Attempt.can_start(quiz, 0, datetime.now()) == "Not open yet"


def test_cannot_start_after_limit():
    quiz = make_quiz(max_attempts=2)
    assert Attempt.can_start(quiz, 2, datetime.now()) == "Attempt limit reached"


@patch("controllers.attempt_controller.RepositoryFactory")
def test_start_creates_attempt(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = make_quiz()
    mock_repo.is_enrolled.return_value = True
    mock_repo.get_in_progress.return_value = None
    mock_repo.count_attempts.return_value = 0
    mock_repo.create.return_value = 10
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/attempts/quiz/1/start")

    assert response.headers["Location"] == "/attempts/10"
    mock_repo.create.assert_called_once_with(1, 3, 1)
    mock_repo.save_question_order.assert_called_once_with(10, 1)


@patch("controllers.attempt_controller.RepositoryFactory")
def test_start_denied_when_limit_reached(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = make_quiz(max_attempts=2)
    mock_repo.is_enrolled.return_value = True
    mock_repo.get_in_progress.return_value = None
    mock_repo.count_attempts.return_value = 2
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/attempts/quiz/1/start")

    assert b"Attempt limit reached" in response.data
    mock_repo.create.assert_not_called()
    


def make_attempt(minutes_ago=5, status="in_progress"):
    start = datetime.now() - timedelta(minutes=minutes_ago)
    return Attempt(10, 1, 3, 1, start, None, None, status)


def test_attempt_not_expired():
    assert make_attempt(minutes_ago=5).is_expired(30, datetime.now()) is False


def test_attempt_expired():
    assert make_attempt(minutes_ago=31).is_expired(30, datetime.now()) is True


@patch("controllers.attempt_controller.RepositoryFactory")
def test_auto_save_stores_answer(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.side_effect = [make_attempt(), make_quiz()]
    mock_repo.has_question.return_value = True
    mock_repo.get_options.return_value = [MagicMock(id=1), MagicMock(id=2)]
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/attempts/10/save", data={"question_id": "5", "option_ids": ["2"]})

    assert response.status_code == 200
    mock_repo.upsert_answer.assert_called_once_with(10, 5, [2])


@patch("controllers.attempt_controller.RepositoryFactory")
def test_auto_save_rejected_after_deadline(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.side_effect = [make_attempt(minutes_ago=31), make_quiz()]
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/attempts/10/save", data={"question_id": "5", "option_ids": ["2"]})

    assert response.status_code == 403
    mock_repo.upsert_answer.assert_not_called()


@patch("controllers.attempt_controller.RepositoryFactory")
def test_submit_locks_attempt(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = make_attempt()
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    with patch("controllers.attempt_controller.auto_grade") as mock_grade:
        response = client.post("/attempts/10/submit")

    assert response.headers["Location"] == "/grading/result/10"
    mock_repo.submit.assert_called_once_with(10)
    mock_grade.assert_called_once_with(10)