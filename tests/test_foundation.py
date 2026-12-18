from unittest.mock import MagicMock, patch
from core.db_singleton import DatabaseConnection
from models.user import User
from repositories.repository_factory import RepositoryFactory
from repositories.user_repository import UserRepository


def test_user_creation():
    u = User(1, "Alice", "a@x.com", "hash", "student", None)
    assert u.id == 1
    assert u.name == "Alice"
    assert u.email == "a@x.com"
    assert u.role == "student"


@patch("repositories.user_repository.DatabaseConnection")
def test_factory_returns_user_repo(mock_db):
    repo = RepositoryFactory.get_repository("user")
    assert isinstance(repo, UserRepository)


def test_factory_invalid_type():
    try:
        RepositoryFactory.get_repository("unknown")
        assert False
    except ValueError:
        assert True


@patch("core.db_singleton.mysql.connector.connect")
def test_singleton_instance(mock_connect):
    db1 = DatabaseConnection()
    db2 = DatabaseConnection()
    assert db1 is db2


@patch("repositories.user_repository.DatabaseConnection")
def test_get_by_id_user(mock_db):
    fake_conn = MagicMock()
    fake_cursor = MagicMock()
    fake_cursor.fetchone.return_value = {
        "id": 1, "name": "Ali", "email": "a@a.com",
        "password_hash": "hash", "role": "student", "created_at": None
    }
    fake_conn.cursor.return_value = fake_cursor
    mock_db.return_value.get_connection.return_value = fake_conn

    repo = UserRepository()
    user = repo.get_by_id(1)

    assert user.name == "Ali"
    assert user.role == "student"


def test_home_route(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Online Quiz" in response.data
    


@patch("core.db_singleton.mysql.connector.connect")
def test_singleton_reads_db_settings_from_environment(mock_connect, monkeypatch):
    monkeypatch.setenv("DB_HOST", "db-server")
    monkeypatch.setenv("DB_PORT", "3307")
    monkeypatch.setenv("DB_NAME", "quiz_test_db")
    DatabaseConnection._instance = None
    DatabaseConnection.settings = None

    DatabaseConnection()

    settings = mock_connect.call_args.kwargs
    assert settings["host"] == "db-server"
    assert settings["port"] == 3307
    assert settings["database"] == "quiz_test_db"
    DatabaseConnection._instance = None


def test_create_app_uses_testing_config():
    from app import create_app
    app = create_app("testing")
    assert app.config["TESTING"] is True
    assert app.config["DB_NAME"] == "quiz_test_db"


def test_create_app_development_and_production_configs():
    from app import create_app
    assert create_app("development").config["DEBUG"] is True
    assert create_app("production").config["DEBUG"] is False


@patch("core.db_singleton.mysql.connector.connect")
def test_create_app_passes_database_settings_to_singleton(mock_connect):
    from app import create_app
    DatabaseConnection._instance = None

    create_app("testing")
    DatabaseConnection()

    assert mock_connect.call_args.kwargs["database"] == "quiz_test_db"
    DatabaseConnection._instance = None
