from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
from models.attempt import Attempt, AttemptQuestionOrder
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
    mock_repo.get_quiz_question_ids.return_value = [5, 6]
    mock_repo.get_options.return_value = [MagicMock(id=1), MagicMock(id=2)]
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/attempts/quiz/1/start")

    assert response.headers["Location"] == "/attempts/10"
    mock_repo.create.assert_called_once_with(1, 3, 1)
    attempt_id, order = mock_repo.save_question_order.call_args.args
    assert attempt_id == 10
    assert sorted(row[0] for row in order) == [5, 6]


@patch("controllers.attempt_controller.RepositoryFactory")
def test_start_denied_when_limit_reached(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = make_quiz(max_attempts=2)
    mock_repo.is_enrolled.return_value = True
    mock_repo.get_in_progress.return_value = None
    mock_repo.count_attempts.return_value = 2
    mock_repo.get_for.return_value = {"extra_minutes": 0, "extra_attempts": 0}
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

    with patch("controllers.attempt_controller.auto_grade") as mock_grade:
        response = client.post("/attempts/10/save", data={"question_id": "5", "option_ids": ["2"]})

    assert response.status_code == 403
    mock_repo.upsert_answer.assert_not_called()
    mock_repo.submit.assert_called_once_with(10)
    mock_grade.assert_called_once_with(10)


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
    


def test_question_order_without_shuffle_keeps_quiz_order():
    order = AttemptQuestionOrder.build([5, 6, 7], {5: [1, 2], 6: [3, 4], 7: [5, 6]}, False)
    assert order == [(5, 1, [1, 2]), (6, 2, [3, 4]), (7, 3, [5, 6])]


def test_question_order_with_shuffle_keeps_same_questions_and_options():
    order = AttemptQuestionOrder.build([5, 6, 7], {5: [1, 2], 6: [3, 4], 7: [5, 6]}, True)
    assert sorted(row[0] for row in order) == [5, 6, 7]
    assert [row[1] for row in order] == [1, 2, 3]
    for question_id, position, options in order:
        assert sorted(options) == sorted({5: [1, 2], 6: [3, 4], 7: [5, 6]}[question_id])


def test_sort_options_follows_saved_order():
    options = [MagicMock(id=1), MagicMock(id=2), MagicMock(id=3)]
    sorted_options = AttemptQuestionOrder.sort_options(options, [3, 1, 2])
    assert [option.id for option in sorted_options] == [3, 1, 2]


@patch("controllers.attempt_controller.RepositoryFactory")
def test_tab_switch_left_and_returned_are_logged(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = make_attempt()
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    assert client.post("/attempts/10/tab", data={"event": "left"}).status_code == 200
    assert client.post("/attempts/10/tab", data={"event": "returned"}).status_code == 200
    mock_repo.log_tab_left.assert_called_once_with(10)
    mock_repo.log_tab_returned.assert_called_once_with(10)


@patch("controllers.attempt_controller.RepositoryFactory")
def test_tab_switch_not_logged_for_submitted_attempt(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = make_attempt(status="graded")
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/attempts/10/tab", data={"event": "left"})

    assert response.status_code == 403
    mock_repo.log_tab_left.assert_not_called()
    


@patch("controllers.attempt_controller.RepositoryFactory")
def test_opening_expired_attempt_submits_it_automatically(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.side_effect = [make_attempt(minutes_ago=31), make_quiz()]
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    with patch("controllers.attempt_controller.auto_grade") as mock_grade:
        response = client.get("/attempts/10")

    assert response.headers["Location"] == "/grading/result/10"
    mock_repo.submit.assert_called_once_with(10)
    mock_grade.assert_called_once_with(10)


@patch("controllers.attempt_controller.RepositoryFactory")
def test_start_page_closes_expired_open_attempt(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = make_quiz()
    mock_repo.is_enrolled.return_value = True
    mock_repo.get_in_progress.return_value = make_attempt(minutes_ago=31)
    mock_repo.count_attempts.return_value = 1
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    with patch("controllers.attempt_controller.auto_grade") as mock_grade:
        response = client.get("/attempts/quiz/1")

    assert response.status_code == 200
    assert b"Continue attempt" not in response.data
    mock_repo.submit.assert_called_once_with(10)
    mock_grade.assert_called_once_with(10)


def test_extra_attempts_raise_the_limit():
    quiz = make_quiz(max_attempts=2)
    assert Attempt.can_start(quiz, 2, datetime.now()) == "Attempt limit reached"
    assert Attempt.can_start(quiz, 2, datetime.now(), extra_attempts=1) is None


def test_extra_minutes_extend_the_deadline():
    attempt = make_attempt(minutes_ago=35)
    assert attempt.is_expired(30, datetime.now()) is True
    assert attempt.is_expired(30 + 15, datetime.now()) is False


@patch("controllers.attempt_controller.RepositoryFactory")
def test_start_allowed_with_extra_attempt(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = make_quiz(max_attempts=2)
    mock_repo.is_enrolled.return_value = True
    mock_repo.get_in_progress.return_value = None
    mock_repo.count_attempts.return_value = 2
    mock_repo.get_for.return_value = {"extra_minutes": 0, "extra_attempts": 1}
    mock_repo.create.return_value = 11
    mock_repo.get_quiz_question_ids.return_value = []
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/attempts/quiz/1/start")

    assert response.headers["Location"] == "/attempts/11"
    mock_repo.create.assert_called_once_with(1, 3, 3)
