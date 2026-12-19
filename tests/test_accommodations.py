from unittest.mock import patch

import pytest

from models.quiz import Accommodation, Quiz
from models.user import User
from repositories.accommodation_repository import AccommodationRepository
from repositories.repository_factory import RepositoryFactory


URL = "/accommodations/"
QUIZ = dict(id=7, course_id=3, title="Midterm", duration_minutes=30,
            start_time=None, end_time=None, max_attempts=2, shuffle=False,
            show_answers=False, is_published=True)
STUDENT = dict(id=9, name="Sam", email="sam@example.com", password_hash=None,
               role="student", created_at=None, is_active=True)
SETTING = dict(id=1, quiz_id=7, student_id=9, extra_minutes=15, extra_attempts=1)


@pytest.fixture
def repo(client):
    with client.session_transaction() as session:
        session["user_id"] = 2
        session["role"] = "instructor"
        session["accommodation_token"] = "test-token"

    with patch("controllers.accommodation_controller.RepositoryFactory") as factory:
        repository = factory.get_repository.return_value
        repository.get_instructor_quizzes.return_value = [Quiz(**QUIZ)]
        repository.get_students.return_value = [User(**STUDENT)]
        repository.get_for_quiz.return_value = []
        yield repository


def save(client, **fields):
    data = dict(token="test-token", quiz_id=7, student_id=9,
                extra_minutes="15", extra_attempts="1")
    data.update(fields)
    return client.post(URL, data=data)


@pytest.mark.parametrize("role", [None, "student", "admin"])
@patch("controllers.accommodation_controller.RepositoryFactory")
def test_instructor_only(factory, client, role):
    with client.session_transaction() as session:
        if role:
            session["role"] = role

    for response in (client.get(URL), save(client)):
        assert response.status_code == 302
        assert response.location == "/login"
    factory.get_repository.assert_not_called()


def test_quiz_and_student_selection(client, repo):
    with client.session_transaction() as session:
        session.pop("accommodation_token")
    response = client.get(URL)
    assert b"Midterm" in response.data
    repo.get_instructor_quizzes.assert_called_once_with(2)
    repo.get_students.assert_not_called()

    response = client.get(URL + "?quiz_id=7")
    assert b"sam@example.com" in response.data
    repo.get_students.assert_called_once_with(3)
    repo.get_for_quiz.assert_called_once_with(7)
    with client.session_transaction() as session:
        assert session["accommodation_token"]


def test_empty_lists(client, repo):
    repo.get_students.return_value = []
    assert b"No students are enrolled" in client.get(URL + "?quiz_id=7").data
    repo.get_instructor_quizzes.return_value = []
    assert b"no quizzes yet" in client.get(URL).data


def test_other_instructor_quiz(client, repo):
    for response in (client.get(URL + "?quiz_id=8"), save(client, quiz_id=8)):
        assert b"select one of your quizzes" in response.data
        assert b"sam@example.com" not in response.data
    repo.get_students.assert_not_called()
    repo.get_for_quiz.assert_not_called()
    repo.upsert.assert_not_called()


def test_not_enrolled(client, repo):
    response = save(client, student_id=10, course_id=99)
    assert b"select an enrolled student" in response.data
    repo.get_students.assert_called_once_with(3)
    repo.upsert.assert_not_called()


def test_invalid_token(client, repo):
    assert save(client, token="wrong").status_code == 403
    repo.upsert.assert_not_called()


@pytest.mark.parametrize("minutes, attempts", [
    ("-1", "0"), ("1", "-2"), ("", "1"), ("0", "1.5"),
    ("ten", "0"), ("2147483648", "0"), ("5", "9" * 100)
])
def test_extra_values_must_be_nonnegative_integers(client, repo, minutes, attempts):
    response = save(client, extra_minutes=minutes, extra_attempts=attempts)
    assert b"Enter whole numbers" in response.data
    repo.upsert.assert_not_called()


def test_grant_and_edit(client, repo):
    repo.get_for_quiz.return_value = [Accommodation(**SETTING)]
    response = save(client)
    repo.upsert.assert_called_once_with(7, 9, 15, 1)
    assert b"Accommodation saved successfully." in response.data
    assert b"Extra minutes: 15" in response.data
    assert b"Extra attempts: 1" in response.data

    response = client.get(URL + "?quiz_id=7&student_id=9")
    assert b'value="15"' in response.data
    assert b"Save accommodation" in response.data
    assert repo.upsert.call_count == 1


def test_reset_to_standard_limits(client, repo):
    response = save(client, extra_minutes="0", extra_attempts="0")
    assert b"Accommodation saved" in response.data
    repo.upsert.assert_called_once_with(7, 9, 0, 0)


@patch("repositories.base_repository.DatabaseConnection")
def test_factory_and_lookup(connection):
    cursor = connection.return_value.get_connection.return_value.cursor.return_value
    cursor.fetchone.side_effect = [{"extra_minutes": 15, "extra_attempts": 1}, None]
    repo = RepositoryFactory.get_repository("accommodation")
    assert isinstance(repo, AccommodationRepository)
    item = repo.get_for(7, 9)
    assert item == {"extra_minutes": 15, "extra_attempts": 1}
    assert cursor.execute.call_args.args[1] == (7, 9)
    assert repo.get_for(7, 10) == {"extra_minutes": 0, "extra_attempts": 0}


@patch("repositories.base_repository.DatabaseConnection")
def test_filtered_lists(connection):
    cursor = connection.return_value.get_connection.return_value.cursor.return_value
    cursor.fetchall.side_effect = [[QUIZ], [STUDENT], [SETTING]]
    repo = AccommodationRepository()
    assert repo.get_instructor_quizzes(2)[0].id == 7
    assert cursor.execute.call_args.args[1] == (2,)
    assert repo.get_students(3)[0].id == 9
    assert cursor.execute.call_args.args[1] == (3,)
    assert repo.get_for_quiz(7)[0].student_id == 9
    assert cursor.execute.call_args.args[1] == (7,)


@patch("repositories.base_repository.DatabaseConnection")
def test_upsert_replaces_extras(connection):
    db = connection.return_value.get_connection.return_value
    repo = AccommodationRepository()
    repo.upsert(7, 9, 15, 1)
    sql, params = db.cursor.return_value.execute.call_args.args
    assert "ON DUPLICATE KEY UPDATE" in sql
    assert params == (7, 9, 15, 1, 15, 1)
    db.commit.assert_not_called()
