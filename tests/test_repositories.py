from unittest.mock import MagicMock, patch
from repositories.base_repository import BaseRepository
from repositories.user_repository import UserRepository
from repositories.enrollment_repository import EnrollmentRepository
from repositories.attempt_repository import AttemptRepository
from repositories.answer_repository import AnswerRepository
from repositories.regrade_repository import RegradeRepository


def make_fake_connection(mock_db):
    fake_conn = MagicMock()
    fake_cursor = MagicMock()
    fake_conn.cursor.return_value = fake_cursor
    mock_db.return_value.get_connection.return_value = fake_conn
    return fake_cursor


@patch("repositories.base_repository.DatabaseConnection")
def test_base_fetch_one_returns_row_and_closes_cursor(mock_db):
    cursor = make_fake_connection(mock_db)
    cursor.fetchone.return_value = {"id": 1}

    row = BaseRepository().fetch_one("SELECT * FROM users WHERE id=%s", (1,))

    assert row == {"id": 1}
    cursor.execute.assert_called_once_with("SELECT * FROM users WHERE id=%s", (1,))
    cursor.close.assert_called_once()


@patch("repositories.base_repository.DatabaseConnection")
def test_base_execute_returns_new_id(mock_db):
    cursor = make_fake_connection(mock_db)
    cursor.lastrowid = 5

    assert BaseRepository().execute("INSERT INTO users (name) VALUES (%s)", ("Ali",)) == 5
    cursor.close.assert_called_once()


@patch("repositories.base_repository.DatabaseConnection")
def test_user_create_returns_new_id(mock_db):
    cursor = make_fake_connection(mock_db)
    cursor.lastrowid = 7

    assert UserRepository().create("Ali", "a@a.com", "hash", "student") == 7


@patch("repositories.base_repository.DatabaseConnection")
def test_is_enrolled_true_and_false(mock_db):
    cursor = make_fake_connection(mock_db)
    repo = EnrollmentRepository()

    cursor.fetchone.return_value = {"student_id": 1, "course_id": 2}
    assert repo.is_enrolled(1, 2) is True

    cursor.fetchone.return_value = None
    assert repo.is_enrolled(1, 2) is False


@patch("repositories.base_repository.DatabaseConnection")
def test_count_attempts_returns_total(mock_db):
    cursor = make_fake_connection(mock_db)
    cursor.fetchone.return_value = {"total": 2}

    assert AttemptRepository().count_attempts(3, 1) == 2


@patch("repositories.base_repository.DatabaseConnection")
def test_save_question_order_inserts_one_row_per_question(mock_db):
    cursor = make_fake_connection(mock_db)

    AttemptRepository().save_question_order(10, [(4, 1, [9, 8]), (5, 2, [])])

    assert cursor.execute.call_count == 2
    first_params = cursor.execute.call_args_list[0].args[1]
    assert first_params == (10, 4, 1, "[9, 8]")


@patch("repositories.base_repository.DatabaseConnection")
def test_get_option_orders_reads_json(mock_db):
    cursor = make_fake_connection(mock_db)
    cursor.fetchall.return_value = [
        {"question_id": 4, "option_order": "[9, 8]"},
        {"question_id": 5, "option_order": None}
    ]

    assert AttemptRepository().get_option_orders(10) == {4: [9, 8]}


@patch("repositories.base_repository.DatabaseConnection")
def test_get_answers_builds_answer_models(mock_db):
    cursor = make_fake_connection(mock_db)
    cursor.fetchall.return_value = [
        {"id": 1, "attempt_id": 10, "question_id": 4, "selected_option_ids": "[8]",
         "is_correct": None, "points_earned": None}
    ]

    answers = AnswerRepository().get_answers(10)

    assert len(answers) == 1
    assert answers[0].selected_option_ids == [8]


@patch("repositories.base_repository.DatabaseConnection")
def test_has_pending_regrade(mock_db):
    cursor = make_fake_connection(mock_db)
    repo = RegradeRepository()

    cursor.fetchone.return_value = {"id": 3}
    assert repo.has_pending(1) is True

    cursor.fetchone.return_value = None
    assert repo.has_pending(1) is False


@patch("repositories.base_repository.DatabaseConnection")
def test_get_for_attempt_keys_requests_by_answer(mock_db):
    cursor = make_fake_connection(mock_db)
    cursor.fetchall.return_value = [
        {"id": 3, "answer_id": 1, "reason": "check", "status": "pending",
         "instructor_response": None, "resolved_at": None}
    ]

    requests = RegradeRepository().get_for_attempt(10)

    assert requests[1].status == "pending"
