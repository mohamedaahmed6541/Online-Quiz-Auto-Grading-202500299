from unittest.mock import MagicMock, patch

from mysql.connector import IntegrityError
from models.user import User
from repositories.account_repository import AccountRepository
from repositories.repository_factory import RepositoryFactory


def account(user_id=3, role="student"):
    return User(user_id, "Ali", "ali@example.org", "private-hash", role, None)


def prepare_admin(client, factory):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "admin"
        session["account_token"] = "test-token"

    repo = MagicMock(spec=AccountRepository)
    repo.get_by_id.return_value = account()
    repo.get_all.return_value = [account(1, "admin"), account()]
    repo.has_related_data.return_value = False
    factory.get_repository.return_value = repo
    return repo


@patch("repositories.base_repository.DatabaseConnection")
def test_account_factory_and_queries(mock_db):
    repo = RepositoryFactory.get_repository("account")
    assert isinstance(repo, AccountRepository)
    cursor = repo.db.cursor.return_value
    cursor.fetchall.return_value = [vars(account())]
    assert repo.get_all()[0].email == "ali@example.org"
    assert repo.search("ali")[0].name == "Ali"
    sql, params = cursor.execute.call_args.args
    assert "name" in sql and "email" in sql
    assert params == ("ali", "ali")
    cursor.fetchone.return_value = vars(account())
    assert repo.get_by_id(3).id == 3
    cursor.fetchone.return_value = None
    assert repo.get_by_id(404) is None


@patch("repositories.base_repository.DatabaseConnection")
def test_account_writes_and_dependencies(mock_db):
    repo = AccountRepository()
    cursor = repo.db.cursor.return_value
    repo.update(3, "Ali A", "instructor")
    assert cursor.execute.call_args.args[1] == ("Ali A", "instructor", 3)
    repo.set_active(3, False)
    assert cursor.execute.call_args.args[1] == (False, 3)
    cursor.fetchone.return_value = {"linked": 1}
    assert repo.has_related_data(3)
    sql, params = cursor.execute.call_args.args
    for table in ("courses", "enrollments", "attempts", "notifications",
                  "accommodations", "audit_log"):
        assert table in sql
    assert params == (3,) * 6
    cursor.fetchone.return_value = {"linked": 0}
    assert not repo.has_related_data(3)
    repo.delete(3)
    assert cursor.execute.call_args.args[1] == (3,)


@patch("controllers.admin_controller.RepositoryFactory")
def test_only_admins_can_manage_accounts(factory, client):
    for role in (None, "student", "instructor"):
        with client.session_transaction() as session:
            if role:
                session["role"] = role
                session["user_id"] = 5
        assert client.get("/admin/accounts").headers["Location"] == "/login"
        assert client.get("/admin/accounts/3/edit").headers["Location"] == "/login"
        for action in ("edit", "suspend", "reactivate", "delete"):
            result = client.post("/admin/accounts/3/" + action)
            assert result.status_code == 302
            assert result.headers["Location"] == "/login"
    factory.get_repository.assert_not_called()


@patch("controllers.admin_controller.RepositoryFactory")
def test_list_accounts_and_actions(factory, client):
    repo = prepare_admin(client, factory)
    repo.get_all.return_value[1].is_active = False
    with client.session_transaction() as session:
        session.pop("account_token")
    page = client.get("/admin/accounts")
    factory.get_repository.assert_called_once_with("account")
    assert b"Your account" in page.data
    assert b"/admin/accounts/1/delete" not in page.data
    assert b"/admin/accounts/3/reactivate" in page.data
    assert b"private-hash" not in page.data
    with client.session_transaction() as session:
        assert session["account_token"].encode() in page.data


@patch("controllers.admin_controller.RepositoryFactory")
def test_search_by_name_or_email(factory, client):
    repo = prepare_admin(client, factory)
    repo.search.return_value = [account()]
    result = client.get("/admin/accounts", query_string={"q": "  ali@  "})
    repo.search.assert_called_once_with("ali@")
    assert b"ali@example.org" in result.data
    repo.search.return_value = []
    assert b"No matching accounts" in client.get("/admin/accounts?q=unknown").data


@patch("controllers.admin_controller.RepositoryFactory")
def test_edit_account(factory, client):
    repo = prepare_admin(client, factory)
    with client.session_transaction() as session:
        session.pop("account_token")
    assert b"Edit Account" in client.get("/admin/accounts/3/edit").data
    with client.session_transaction() as session:
        token = session["account_token"]
    page = client.post("/admin/accounts/3/edit", data={
        "token": token, "name": "  Ali A ", "role": "instructor"
    })
    assert b"Account updated" in page.data
    repo.update.assert_called_once_with(3, "Ali A", "instructor")


@patch("controllers.admin_controller.RepositoryFactory")
def test_invalid_account_edits(factory, client):
    repo = prepare_admin(client, factory)
    for name, role in ((" ", "student"), ("x" * 101, "student"), ("Ali", "admin")):
        page = client.post("/admin/accounts/3/edit", data={
            "name": name, "role": role, "token": "test-token"
        })
        assert b'role="alert"' in page.data
    repo.update.assert_not_called()


@patch("controllers.admin_controller.RepositoryFactory")
def test_suspend_and_reactivate(factory, client):
    repo = prepare_admin(client, factory)
    data = {"token": "test-token"}
    assert b"Account suspended" in client.post("/admin/accounts/3/suspend", data=data).data
    repo.set_active.assert_called_once_with(3, False)
    repo.get_by_id.return_value.is_active = False
    page = client.post("/admin/accounts/3/reactivate", data=data)
    assert b"Account reactivated" in page.data
    repo.set_active.assert_called_with(3, True)


@patch("controllers.admin_controller.RepositoryFactory")
def test_protect_self_and_other_admins(factory, client):
    repo = prepare_admin(client, factory)
    for user_id in (1, 2):
        repo.get_by_id.return_value = account(user_id, "admin")
        for action in ("edit", "suspend", "delete"):
            page = client.post(f"/admin/accounts/{user_id}/{action}", data={
                "token": "test-token", "name": "Ali", "role": "student"
            })
            assert b'role="alert"' in page.data
    repo.update.assert_not_called()
    repo.set_active.assert_not_called()
    repo.delete.assert_not_called()


@patch("controllers.admin_controller.RepositoryFactory")
def test_missing_user_or_unknown_action(factory, client):
    repo = prepare_admin(client, factory)
    data = {"token": "test-token"}
    assert b"Invalid account action" in client.post("/admin/accounts/3/other", data=data).data
    repo.get_by_id.return_value = None
    assert b"Account not found" in client.get("/admin/accounts/99/edit").data
    assert b"Account not found" in client.post("/admin/accounts/99/delete", data=data).data
    repo.delete.assert_not_called()


@patch("controllers.admin_controller.RepositoryFactory")
def test_delete_unlinked_account(factory, client):
    repo = prepare_admin(client, factory)
    page = client.post("/admin/accounts/3/delete", data={"token": "test-token"})
    repo.has_related_data.assert_called_once_with(3)
    repo.delete.assert_called_once_with(3)
    assert b"Account deleted" in page.data


@patch("controllers.admin_controller.RepositoryFactory")
def test_delete_refuses_linked_account(factory, client):
    repo = prepare_admin(client, factory)
    repo.has_related_data.return_value = True
    page = client.post("/admin/accounts/3/delete", data={"token": "test-token"})
    assert b"Suspend the account instead" in page.data
    repo.delete.assert_not_called()


@patch("controllers.admin_controller.RepositoryFactory")
def test_foreign_key_added_during_delete(factory, client):
    repo = prepare_admin(client, factory)
    repo.delete.return_value = False
    page = client.post("/admin/accounts/3/delete", data={"token": "test-token"})
    assert b"Suspend the account instead" in page.data


@patch("controllers.admin_controller.RepositoryFactory")
def test_writes_need_valid_form_token(factory, client):
    repo = prepare_admin(client, factory)
    for action in ("edit", "suspend", "reactivate", "delete"):
        response = client.post("/admin/accounts/3/" + action, data={"token": "invalid"})
        assert response.status_code == 400
    assert client.get("/admin/accounts/3/delete").status_code == 405
    repo.update.assert_not_called()
    repo.set_active.assert_not_called()
    repo.delete.assert_not_called()


@patch("repositories.base_repository.DatabaseConnection")
def test_account_delete_returns_true_when_deleted(mock_db):
    from repositories.account_repository import AccountRepository
    cursor = mock_db.return_value.get_connection.return_value.cursor.return_value
    assert AccountRepository().delete(3) is True
    sql, params = cursor.execute.call_args.args
    assert "DELETE FROM users WHERE id = %s AND role IN" in sql
    assert params == (3,)


@patch("repositories.base_repository.DatabaseConnection")
def test_account_delete_returns_false_for_linked_records(mock_db):
    from repositories.account_repository import AccountRepository
    cursor = mock_db.return_value.get_connection.return_value.cursor.return_value
    cursor.execute.side_effect = IntegrityError(errno=1451)
    assert AccountRepository().delete(3) is False


@patch("repositories.base_repository.DatabaseConnection")
def test_account_delete_does_not_swallow_other_errors(mock_db):
    import pytest
    from repositories.account_repository import AccountRepository
    cursor = mock_db.return_value.get_connection.return_value.cursor.return_value
    cursor.execute.side_effect = IntegrityError(errno=1062)
    with pytest.raises(IntegrityError):
        AccountRepository().delete(3)
