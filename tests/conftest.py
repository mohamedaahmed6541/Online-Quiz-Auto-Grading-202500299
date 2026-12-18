import pytest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from app import create_app
from core.db_singleton import DatabaseConnection
from repositories.base_repository import BaseRepository

TABLES = ["audit_log", "notifications", "tab_switch_events", "accommodations",
          "regrade_requests", "answers", "attempt_question_order", "attempts",
          "quiz_questions", "quizzes", "options", "questions", "enrollments",
          "courses", "users"]


@pytest.fixture
def app():
    return create_app("testing")


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db_client():
    DatabaseConnection._instance = None
    app = create_app("testing")
    if DatabaseConnection().get_connection() is None:
        pytest.skip("Test database (quiz_test_db) is not available")

    repo = BaseRepository()
    repo.execute("SET FOREIGN_KEY_CHECKS = 0")
    for table in TABLES:
        repo.execute("TRUNCATE TABLE " + table)
    repo.execute("SET FOREIGN_KEY_CHECKS = 1")

    yield app.test_client()
    DatabaseConnection._instance = None
