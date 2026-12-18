from unittest.mock import MagicMock, patch
from werkzeug.security import generate_password_hash
from models.user import User


def test_user_authenticate():
    u = User(1, "Ali", "a@a.com", generate_password_hash("secret1"), "student", None)
    assert u.authenticate("secret1") is True
    assert u.authenticate("wrong") is False


@patch("controllers.auth_controller.RepositoryFactory")
def test_login_wrong_password(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_email.return_value = User(1, "Ali", "a@a.com", generate_password_hash("secret1"), "student", None)
    mock_factory.get_repository.return_value = mock_repo

    response = client.post("/login", data={"email": "a@a.com", "password": "wrong"})

    assert response.status_code == 200
    assert b"Invalid email or password" in response.data


@patch("controllers.auth_controller.RepositoryFactory")
def test_login_student_goes_to_dashboard(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_email.return_value = User(1, "Ali", "a@a.com", generate_password_hash("secret1"), "student", None)
    mock_factory.get_repository.return_value = mock_repo

    response = client.post("/login", data={"email": "a@a.com", "password": "secret1"})
    assert response.headers["Location"] == "/dashboard"

    response = client.get("/dashboard")
    assert response.headers["Location"] == "/enrollment/"


@patch("controllers.auth_controller.RepositoryFactory")
def test_register_duplicate_email(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_email.return_value = User(1, "Ali", "a@a.com", "hash", "student", None)
    mock_factory.get_repository.return_value = mock_repo

    response = client.post("/register", data={
        "name": "Ali", "email": "a@a.com", "password": "secret1", "role": "student"
    })

    assert b"This email is already registered" in response.data
    mock_repo.create.assert_not_called()
    


@patch("controllers.auth_controller.RepositoryFactory")
def test_login_suspended_user_is_blocked(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_by_email.return_value = User(1, "Ali", "a@a.com", generate_password_hash("secret1"), "student", None, False)
    mock_factory.get_repository.return_value = mock_repo

    response = client.post("/login", data={"email": "a@a.com", "password": "secret1"})

    assert b"This account is suspended" in response.data
    with client.session_transaction() as session:
        assert "user_id" not in session