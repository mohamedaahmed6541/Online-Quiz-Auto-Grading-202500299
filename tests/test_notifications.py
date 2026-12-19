from unittest.mock import patch

from models.user import Notification
from repositories.notification_repository import NotificationRepository
from repositories.repository_factory import RepositoryFactory


def login(client, role, user_id):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["name"] = "Test User"
        session["role"] = role


@patch("repositories.base_repository.DatabaseConnection")
def test_notification_factory_and_create(mock_db):
    repo = RepositoryFactory.get_repository("notification")
    assert isinstance(repo, NotificationRepository)

    cursor = repo.db.cursor.return_value
    cursor.lastrowid = 12
    alert_id = repo.create(3, "Score updated", "regrade_resolved")

    assert alert_id == 12
    assert cursor.execute.call_args.args[1] == (
        3, "Score updated", "regrade_resolved"
    )
    cursor.close.assert_called_once()


@patch("repositories.base_repository.DatabaseConnection")
def test_get_notifications_and_count(mock_db):
    repo = NotificationRepository()
    cursor = repo.db.cursor.return_value
    cursor.fetchall.return_value = [
        {"id": 8, "user_id": 3, "message": "Quiz A",
         "type": "quiz_published", "is_read": False, "created_at": None}
    ]
    alerts = repo.get_for_user(3)
    assert isinstance(alerts[0], Notification)
    assert alerts[0].message == "Quiz A"
    assert cursor.execute.call_args.args[1] == (3,)

    cursor.fetchone.return_value = {"unread_count": 1}
    assert repo.count_unread(3) == 1
    assert cursor.execute.call_args.args[1] == (3,)


@patch("repositories.base_repository.DatabaseConnection")
def test_mark_read_is_user_specific(mock_db):
    repo = NotificationRepository()
    cursor = repo.db.cursor.return_value
    repo.mark_all_read(3)
    sql, params = cursor.execute.call_args.args
    assert "WHERE user_id = %s" in sql
    assert params == (3,)

    repo.mark_read(8, 3)
    sql, params = cursor.execute.call_args.args
    assert "WHERE id = %s AND user_id = %s" in sql
    assert params == (8, 3)


@patch("repositories.base_repository.DatabaseConnection")
def test_course_recipients(mock_db):
    repo = NotificationRepository()
    cursor = repo.db.cursor.return_value
    repo.create_for_course(9, "Quiz A", "quiz_published")
    sql, params = cursor.execute.call_args.args
    assert "FROM enrollments" in sql
    assert "WHERE course_id = %s" in sql
    assert params == ("Quiz A", "quiz_published", 9)


@patch("controllers.notification_controller.RepositoryFactory")
def test_notifications_require_login(factory, client):
    response = client.get("/notifications/")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"
    factory.get_repository.assert_not_called()


@patch("controllers.notification_controller.RepositoryFactory")
def test_only_current_user_notifications(factory, client):
    login(client, "student", 3)
    repo = factory.get_repository.return_value
    repo.get_for_user.return_value = [
        Notification(8, 3, "Quiz A", "quiz_published", True, None)
    ]
    response = client.get("/notifications/?user_id=99")
    assert response.status_code == 200
    assert b"Quiz A" in response.data
    factory.get_repository.assert_called_once_with("notification")
    repo.get_for_user.assert_called_once_with(3)
    repo.mark_all_read.assert_called_once_with(3)


@patch("controllers.notification_controller.RepositoryFactory")
def test_empty_inbox_for_every_role(factory, client):
    repo = factory.get_repository.return_value
    repo.get_for_user.return_value = []
    for role in ("admin", "instructor", "student"):
        login(client, role, 5)
        response = client.get("/notifications/")
        assert response.status_code == 200
        assert b"No notifications yet." in response.data


@patch("controllers.notification_controller.RepositoryFactory")
def test_head_does_not_mark_notifications_read(factory, client):
    login(client, "student", 3)
    response = client.head("/notifications/")
    assert response.status_code == 200
    factory.get_repository.return_value.mark_all_read.assert_not_called()


@patch("repositories.base_repository.DatabaseConnection")
def test_publish_draft_checks_for_a_state_change(mock_db):
    repo = RepositoryFactory.get_repository("quiz")
    cursor = repo.db.cursor.return_value

    cursor.fetchone.return_value = {"affected": 1}
    assert repo.publish_draft(7) is True
    update_sql, update_params = cursor.execute.call_args_list[0].args
    assert "UPDATE quizzes" in update_sql
    assert "WHERE id = %s AND is_published = FALSE" in update_sql
    assert update_params == (7,)
    assert "ROW_COUNT()" in cursor.execute.call_args_list[1].args[0]

    cursor.fetchone.return_value = {"affected": 0}
    assert repo.publish_draft(7) is False
