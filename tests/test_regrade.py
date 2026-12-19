from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
from models.attempt import Attempt, Answer, RegradeRequest
from models.quiz import Quiz
from models.question import Question, Option


def make_quiz(closed=True, show_answers=True):
    now = datetime.now()
    end = now - timedelta(days=1) if closed else now + timedelta(days=1)
    return Quiz(1, 1, "Week 1 Quiz", 30, now - timedelta(days=2), end, 2, True, show_answers, True)


def make_graded_attempt(student_id=3):
    return Attempt(10, 1, student_id, 1, datetime.now(), datetime.now(), 0, "graded")


def login(client, user_id, role):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["name"] = "User"
        session["role"] = role


def result_repo(objects_by_get_by_id):
    mock_repo = MagicMock()
    mock_repo.get_by_id.side_effect = objects_by_get_by_id
    mock_repo.get_answers.return_value = [Answer(100, 10, 5, [51], False, 0)]
    mock_repo.get_for_attempt.return_value = {}
    mock_repo.get_questions.return_value = [Question(5, 1, "What is MVC?", "mcq", "easy", None, 2, "Model View Controller")]
    mock_repo.get_options.return_value = [Option(50, 5, "Model View Controller", True), Option(51, 5, "Wrong", False)]
    return mock_repo


def test_feedback_only_after_close_when_allowed():
    now = datetime.now()
    assert Attempt.can_show_feedback(make_quiz(closed=True), now) is True
    assert Attempt.can_show_feedback(make_quiz(closed=False), now) is False
    assert Attempt.can_show_feedback(make_quiz(closed=True, show_answers=False), now) is False


def test_check_new_points():
    assert RegradeRequest.check_new_points(1.5, 2) is None
    assert RegradeRequest.check_new_points(3, 2) is not None
    assert RegradeRequest.check_new_points(-1, 2) is not None
    assert RegradeRequest.check_new_points(None, 2) is not None


@patch("controllers.grading_controller.RepositoryFactory")
def test_result_shows_explanation_when_feedback_allowed(mock_factory, client):
    mock_factory.get_repository.return_value = result_repo([make_graded_attempt(), make_quiz(closed=True)])
    login(client, 3, "student")

    response = client.get("/grading/result/10")

    assert b"Explanation: Model View Controller" in response.data
    assert b"(correct)" in response.data


@patch("controllers.grading_controller.RepositoryFactory")
def test_result_hides_correct_answers_before_quiz_closes(mock_factory, client):
    mock_factory.get_repository.return_value = result_repo([make_graded_attempt(), make_quiz(closed=False)])
    login(client, 3, "student")

    response = client.get("/grading/result/10")

    assert b"Explanation:" not in response.data
    assert b"(correct)" not in response.data
    assert b"Points: 0 / 2" in response.data


@patch("controllers.grading_controller.RepositoryFactory")
def test_student_can_request_regrade(mock_factory, client):
    answer = Answer(100, 10, 5, [51], False, 0)
    mock_repo = result_repo([answer, make_graded_attempt(), make_quiz()])
    mock_repo.has_pending.return_value = False
    mock_factory.get_repository.return_value = mock_repo
    login(client, 3, "student")

    response = client.post("/grading/regrade/100", data={"reason": "My answer is also correct"})

    assert b"Regrade request sent" in response.data
    mock_repo.create.assert_called_once_with(100, "My answer is also correct")


@patch("controllers.grading_controller.RepositoryFactory")
def test_regrade_refused_when_already_pending(mock_factory, client):
    answer = Answer(100, 10, 5, [51], False, 0)
    mock_repo = result_repo([answer, make_graded_attempt(), make_quiz()])
    mock_repo.has_pending.return_value = True
    mock_factory.get_repository.return_value = mock_repo
    login(client, 3, "student")

    response = client.post("/grading/regrade/100", data={"reason": "Again"})

    assert b"already have a pending request" in response.data
    mock_repo.create.assert_not_called()


@patch("controllers.grading_controller.RepositoryFactory")
def test_regrade_refused_for_another_students_answer(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_id.side_effect = [Answer(100, 10, 5, [51], False, 0), make_graded_attempt(student_id=4)]
    mock_factory.get_repository.return_value = mock_repo
    login(client, 3, "student")

    response = client.post("/grading/regrade/100", data={"reason": "Mine"})

    assert response.status_code == 404
    mock_repo.create.assert_not_called()


def pending_details(instructor_id=2):
    return {"id": 7, "status": "pending", "answer_id": 100, "attempt_id": 10,
            "points_earned": 0, "max_points": 2, "instructor_id": instructor_id,
            "student_id": 3, "quiz_title": "Week 1 Quiz"}


@patch("controllers.grading_controller.RepositoryFactory")
def test_instructor_accepts_regrade_and_score_is_updated(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_details.return_value = pending_details()
    mock_repo.get_pending_for_instructor.return_value = []
    mock_factory.get_repository.return_value = mock_repo
    login(client, 2, "instructor")

    response = client.post("/grading/regrades/7", data={"decision": "accept", "new_points": "2", "response": "Fair point"})

    assert b"score was updated" in response.data
    mock_repo.update_points.assert_called_once_with(100, 2.0, True)
    mock_repo.recalculate_score.assert_called_once_with(10)
    mock_repo.add_audit_log.assert_called_once_with(100, 2, 0, 2.0)
    mock_repo.resolve.assert_called_once_with(7, "accepted", "Fair point")
    user_id, message, type = mock_repo.create.call_args.args
    assert user_id == 3
    assert "accepted" in message
    assert type == "regrade_resolved"


@patch("controllers.grading_controller.RepositoryFactory")
def test_instructor_accept_with_invalid_points_changes_nothing(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_details.return_value = pending_details()
    mock_repo.get_pending_for_instructor.return_value = []
    mock_factory.get_repository.return_value = mock_repo
    login(client, 2, "instructor")

    response = client.post("/grading/regrades/7", data={"decision": "accept", "new_points": "5"})

    assert b"Points must be between 0 and" in response.data
    mock_repo.update_points.assert_not_called()
    mock_repo.resolve.assert_not_called()


@patch("controllers.grading_controller.RepositoryFactory")
def test_instructor_rejects_regrade(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_details.return_value = pending_details()
    mock_repo.get_pending_for_instructor.return_value = []
    mock_factory.get_repository.return_value = mock_repo
    login(client, 2, "instructor")

    client.post("/grading/regrades/7", data={"decision": "reject", "response": "The answer is wrong"})

    mock_repo.resolve.assert_called_once_with(7, "rejected", "The answer is wrong")
    mock_repo.update_points.assert_not_called()
    assert "rejected" in mock_repo.create.call_args.args[1]


@patch("controllers.grading_controller.RepositoryFactory")
def test_other_instructor_cannot_resolve(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_details.return_value = pending_details(instructor_id=99)
    mock_factory.get_repository.return_value = mock_repo
    login(client, 2, "instructor")

    response = client.post("/grading/regrades/7", data={"decision": "reject"})

    assert response.status_code == 404
    mock_repo.resolve.assert_not_called()