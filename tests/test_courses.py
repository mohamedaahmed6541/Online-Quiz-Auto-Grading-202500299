from unittest.mock import MagicMock, patch

from models.course import Course
from models.user import User
from repositories.course_repository import CourseRepository
from repositories.repository_factory import RepositoryFactory


def login_as_admin(client, monkeypatch):
    monkeypatch.setitem(
        client.application.config,
        "SECRET_KEY",
        "test-secret"
    )

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["name"] = "Admin User"
        session["role"] = "admin"


def prepare_repository(mock_factory):
    repo = MagicMock()

    repo.get_all.return_value = [
        Course(
            1,
            "Introduction to Software Engineering",
            "XYZ-123",
            2
        )
    ]

    repo.get_instructors.return_value = [
        User(
            2,
            "Dr. Smith",
            "instructor@quiz.com",
            "hash",
            "instructor",
            None
        )
    ]

    repo.code_exists.return_value = False
    repo.create.return_value = 2

    mock_factory.get_repository.return_value = repo

    return repo


def test_course_creation():
    course = Course(
        1,
        "Software Engineering",
        "SWE-201",
        2
    )

    assert course.id == 1
    assert course.title == "Software Engineering"
    assert course.code == "SWE-201"
    assert course.instructor_id == 2


@patch("repositories.base_repository.DatabaseConnection")
def test_factory_returns_course_repo(mock_db):
    repo = RepositoryFactory.get_repository("course")

    assert isinstance(repo, CourseRepository)


@patch("repositories.base_repository.DatabaseConnection")
def test_get_instructors(mock_db):
    fake_conn = MagicMock()
    fake_cursor = MagicMock()

    fake_cursor.fetchall.return_value = [
        {
            "id": 2,
            "name": "Dr. Smith",
            "email": "instructor@quiz.com",
            "password_hash": "hash",
            "role": "instructor",
            "created_at": None
        }
    ]

    fake_conn.cursor.return_value = fake_cursor

    mock_db.return_value.get_connection.return_value = (
        fake_conn
    )

    repo = CourseRepository()
    instructors = repo.get_instructors()

    assert len(instructors) == 1
    assert instructors[0].name == "Dr. Smith"
    assert instructors[0].role == "instructor"


@patch("repositories.base_repository.DatabaseConnection")
def test_create_course_repository(mock_db):
    fake_conn = MagicMock()
    fake_cursor = MagicMock()

    fake_cursor.lastrowid = 2

    fake_conn.cursor.return_value = fake_cursor

    mock_db.return_value.get_connection.return_value = (
        fake_conn
    )

    repo = CourseRepository()

    course_id = repo.create(
        "Software Engineering",
        "SWE-201",
        2
    )

    assert course_id == 2

    fake_cursor.execute.assert_called_once()

    fake_conn.commit.assert_not_called()


def test_admin_dashboard_requires_login(client):
    response = client.get("/admin/dashboard")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


def test_student_cannot_access_admin(client, monkeypatch):
    monkeypatch.setitem(
        client.application.config,
        "SECRET_KEY",
        "test-secret"
    )

    with client.session_transaction() as session:
        session["user_id"] = 3
        session["role"] = "student"

    response = client.get("/admin/dashboard")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


@patch("controllers.admin_controller.RepositoryFactory")
def test_admin_dashboard(mock_factory, client, monkeypatch):
    login_as_admin(client, monkeypatch)

    prepare_repository(mock_factory)

    response = client.get("/admin/dashboard")

    assert response.status_code == 200
    assert b"Admin Dashboard" in response.data
    assert b"XYZ-123" in response.data
    assert b"Dr. Smith" in response.data


@patch("controllers.admin_controller.RepositoryFactory")
def test_create_course_success(mock_factory, client, monkeypatch):
    login_as_admin(client, monkeypatch)

    repo = prepare_repository(mock_factory)

    response = client.post(
        "/admin/courses/create",
        data={
            "title": "Software Engineering",
            "code": "swe-201",
            "instructor_id": "2"
        }
    )

    assert response.status_code == 200

    assert b"Course created successfully." in response.data

    repo.create.assert_called_once_with(
        "Software Engineering",
        "SWE-201",
        2
    )


@patch("controllers.admin_controller.RepositoryFactory")
def test_duplicate_course_code(mock_factory, client, monkeypatch):
    login_as_admin(client, monkeypatch)

    repo = prepare_repository(mock_factory)
    repo.code_exists.return_value = True

    response = client.post(
        "/admin/courses/create",
        data={
            "title": "Another Course",
            "code": "xyz-123",
            "instructor_id": "2"
        }
    )

    assert response.status_code == 200
    assert b"Course code already exists." in response.data

    repo.create.assert_not_called()


@patch("controllers.admin_controller.RepositoryFactory")
def test_empty_course_title(mock_factory, client, monkeypatch):
    login_as_admin(client, monkeypatch)

    repo = prepare_repository(mock_factory)

    response = client.post(
        "/admin/courses/create",
        data={
            "title": "",
            "code": "SWE-201",
            "instructor_id": "2"
        }
    )

    assert b"Course title is required." in response.data

    repo.create.assert_not_called()


@patch("controllers.admin_controller.RepositoryFactory")
def test_empty_course_code(mock_factory, client, monkeypatch):
    login_as_admin(client, monkeypatch)

    repo = prepare_repository(mock_factory)

    response = client.post(
        "/admin/courses/create",
        data={
            "title": "Software Engineering",
            "code": "",
            "instructor_id": "2"
        }
    )

    assert b"Course code is required." in response.data

    repo.create.assert_not_called()


@patch("controllers.admin_controller.RepositoryFactory")
def test_invalid_instructor(mock_factory, client, monkeypatch):
    login_as_admin(client, monkeypatch)

    repo = prepare_repository(mock_factory)

    response = client.post(
        "/admin/courses/create",
        data={
            "title": "Software Engineering",
            "code": "SWE-201",
            "instructor_id": "999"
        }
    )

    assert b"Invalid instructor." in response.data

    repo.create.assert_not_called()