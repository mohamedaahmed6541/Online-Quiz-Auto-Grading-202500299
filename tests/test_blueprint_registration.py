from app import create_app


def test_blueprints_are_registered_on_each_app():
    first = create_app("testing")
    second = create_app("testing")
    expected = {"auth", "admin", "enrollment", "attempts", "grading", "quizzes", "questions"}
    assert first is not second
    assert expected <= set(first.blueprints)
    assert set(first.blueprints) == set(second.blueprints)
    for app in (first, second):
        client = app.test_client()
        assert client.get("/").status_code == 200
        for path in ("/admin/dashboard", "/questions/", "/quizzes/dashboard", "/enrollment/"):
            assert client.get(path).status_code == 302
