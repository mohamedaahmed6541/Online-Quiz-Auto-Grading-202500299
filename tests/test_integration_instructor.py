from datetime import datetime, timedelta
from io import StringIO
import csv

import pytest

from core.password_hasher import PasswordHasher
from repositories.base_repository import BaseRepository
from repositories.user_repository import UserRepository


def add_user(name, email, role):
    return UserRepository().create(
        name, email, PasswordHasher().hash_password("secret123"), role
    )


def login(client, email):
    assert client.post("/login", data={
        "email": email, "password": "secret123"
    }).status_code == 302


def instructor_course(client):
    instructor_id = add_user("Instructor", "teacher@integration.test", "instructor")
    course_id = BaseRepository().execute(
        "INSERT INTO courses (title, code, instructor_id) VALUES (%s, %s, %s)",
        ("Software Engineering", "SWE201", instructor_id)
    )
    login(client, "teacher@integration.test")
    return course_id


def add_question(client, course_id, text, question_type="mcq", correct=None):
    form = {"course_id": course_id, "text": text, "type": question_type,
            "difficulty": "easy", "topic": "MVC", "points": "2",
            "explanation": "Explanation", "option_text": ["A", "B", "C"],
            "correct_options": correct if correct is not None else ["1"],
            "true_false_correct": "True"}
    return client.post("/questions/", data=form)


def draft_quiz(client, course_id):
    now = datetime.now()
    response = client.post("/quizzes/create", data={
        "course_id": course_id, "title": "Instructor quiz",
        "duration_minutes": 15, "max_attempts": 2,
        "start_time": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
        "end_time": (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
        "show_answers": "on"
    })
    assert response.status_code == 302
    return int(response.headers["Location"].split("/")[-2])


def linked_quiz(client, course_id):
    assert b"Question added successfully" in add_question(client, course_id, "MVC?").data
    repo = BaseRepository()
    question_id = repo.fetch_one("SELECT id FROM questions WHERE course_id=%s", (course_id,))["id"]
    quiz_id = draft_quiz(client, course_id)
    assert b"Question added successfully" in client.post(
        f"/quizzes/{quiz_id}/add", data={"question_id": question_id}
    ).data
    return quiz_id, question_id


def require_route(client, endpoint):
    if endpoint not in client.application.view_functions:
        pytest.skip(f"{endpoint} feature PR has not been merged into this branch")


def test_admin_creates_course(db_client):
    add_user("Admin", "admin@integration.test", "admin")
    instructor_id = add_user("Teacher", "teacher@integration.test", "instructor")
    login(db_client, "admin@integration.test")
    response = db_client.post("/admin/courses/create", data={
        "title": "New Course", "code": "new201", "instructor_id": instructor_id
    })
    assert b"Course created successfully" in response.data
    row = BaseRepository().fetch_one("SELECT * FROM courses WHERE code=%s", ("NEW201",))
    assert row["title"] == "New Course" and row["instructor_id"] == instructor_id


def test_duplicate_course_code_rejected(db_client):
    course_id = instructor_course(db_client)
    add_user("Admin", "admin@integration.test", "admin")
    login(db_client, "admin@integration.test")
    repo = BaseRepository()
    teacher_id = repo.fetch_one("SELECT instructor_id FROM courses WHERE id=%s", (course_id,))["instructor_id"]
    response = db_client.post("/admin/courses/create", data={
        "title": "Duplicate", "code": "swe201", "instructor_id": teacher_id
    })
    assert b"Course code already exists." in response.data
    assert repo.fetch_one("SELECT COUNT(*) AS n FROM courses")["n"] == 1


def test_student_cannot_manage_courses_or_questions(db_client):
    add_user("Student", "student@integration.test", "student")
    login(db_client, "student@integration.test")
    for path in ("/admin/dashboard", "/questions/", "/quizzes/dashboard"):
        response = db_client.get(path)
        assert response.status_code == 302 and response.location == "/login"
    assert BaseRepository().fetch_one("SELECT COUNT(*) AS n FROM courses")["n"] == 0


@pytest.mark.parametrize("question_type,correct,expected", [
    ("mcq", ["1"], 1), ("true_false", [], 1), ("multi_select", ["1", "3"], 2)
])
def test_instructor_creates_questions_with_options(db_client, question_type, correct, expected):
    course_id = instructor_course(db_client)
    response = add_question(db_client, course_id, "Test question", question_type, correct)
    assert b"Question added successfully." in response.data
    repo = BaseRepository()
    question = repo.fetch_one("SELECT * FROM questions WHERE course_id=%s", (course_id,))
    assert question["type"] == question_type
    options = repo.fetch_all("SELECT * FROM options WHERE question_id=%s", (question["id"],))
    assert len(options) == (2 if question_type == "true_false" else 3)
    assert sum(o["is_correct"] for o in options) == expected


def test_invalid_question_does_not_insert(db_client):
    course_id = instructor_course(db_client)
    assert b"Exactly one correct answer" in add_question(db_client, course_id, "Invalid", correct=[]).data
    assert b"Question text is required" in add_question(db_client, course_id, "").data
    assert BaseRepository().fetch_one("SELECT COUNT(*) AS n FROM questions")["n"] == 0


def test_create_add_random_and_publish(db_client):
    course_id = instructor_course(db_client)
    quiz_id, question_id = linked_quiz(db_client, course_id)
    repo = BaseRepository()
    assert not repo.fetch_one("SELECT is_published FROM quizzes WHERE id=%s", (quiz_id,))["is_published"]
    assert b"Question added successfully" in add_question(db_client, course_id, "Second question").data
    assert b"1 random questions added successfully" in db_client.post(
        f"/quizzes/{quiz_id}/random", data={"count": 1, "topic": "MVC"}
    ).data
    assert b"Quiz published successfully" in db_client.post(f"/quizzes/{quiz_id}/publish").data
    assert repo.fetch_one("SELECT is_published FROM quizzes WHERE id=%s", (quiz_id,))["is_published"]
    linked = repo.fetch_all("SELECT * FROM quiz_questions WHERE quiz_id=%s ORDER BY position", (quiz_id,))
    assert len(linked) == 2 and linked[0]["question_id"] == question_id
    assert [r["position"] for r in linked] == [1, 2]


def test_unpublished_quiz_not_available_to_student(db_client):
    course_id = instructor_course(db_client)
    quiz_id, _ = linked_quiz(db_client, course_id)
    student_id = add_user("Student", "student@integration.test", "student")
    repo = BaseRepository()
    repo.execute("INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s)", (student_id, course_id))
    login(db_client, "student@integration.test")
    assert b"Instructor quiz" not in db_client.get("/enrollment/").data
    response = db_client.post(f"/attempts/quiz/{quiz_id}/start")
    assert b"This quiz is not published" in response.data
    assert repo.fetch_one("SELECT COUNT(*) AS n FROM attempts")["n"] == 0


# These cases automatically run when the corresponding Phase 5 PRs enter main.
def test_account_lifecycle(db_client):
    require_route(db_client, "admin.accounts")
    add_user("Admin", "admin@integration.test", "admin")
    student_id = add_user("Student", "student@integration.test", "student")
    login(db_client, "admin@integration.test")
    assert b"student@integration.test" in db_client.get("/admin/accounts").data
    with db_client.session_transaction() as session:
        token = session["account_token"]
    repo = BaseRepository()
    for action, expected, message in [
        ("suspend", False, b"Account suspended"),
        ("reactivate", True, b"Account reactivated")
    ]:
        response = db_client.post(f"/admin/accounts/{student_id}/{action}", data={"token": token})
        assert message in response.data
        assert bool(repo.fetch_one("SELECT is_active FROM users WHERE id=%s", (student_id,))["is_active"]) == expected


def test_accommodation_insert_and_replace(db_client):
    require_route(db_client, "accommodations.manage")
    course_id = instructor_course(db_client)
    quiz_id = draft_quiz(db_client, course_id)
    student_id = add_user("Student", "student@integration.test", "student")
    repo = BaseRepository()
    repo.execute("INSERT INTO enrollments (student_id, course_id) VALUES (%s,%s)", (student_id, course_id))
    assert b"student@integration.test" in db_client.get(f"/accommodations/?quiz_id={quiz_id}&student_id={student_id}").data
    with db_client.session_transaction() as session:
        token = session["accommodation_token"]
    for minutes in (15, 20):
        response = db_client.post("/accommodations/", data={
            "token": token, "quiz_id": quiz_id, "student_id": student_id,
            "extra_minutes": minutes, "extra_attempts": 1
        })
        assert b"Accommodation saved successfully" in response.data
    rows = repo.fetch_all("SELECT * FROM accommodations WHERE quiz_id=%s", (quiz_id,))
    assert len(rows) == 1 and rows[0]["extra_minutes"] == 20 and rows[0]["extra_attempts"] == 1


def test_publish_notification_and_mark_read(db_client):
    require_route(db_client, "notifications.list_notifications")
    course_id = instructor_course(db_client)
    quiz_id, _ = linked_quiz(db_client, course_id)
    student_id = add_user("Student", "student@integration.test", "student")
    repo = BaseRepository()
    repo.execute("INSERT INTO enrollments (student_id,course_id) VALUES (%s,%s)", (student_id, course_id))
    for _ in range(2):
        assert b"Quiz published successfully" in db_client.post(f"/quizzes/{quiz_id}/publish").data
    rows = repo.fetch_all("SELECT * FROM notifications WHERE user_id=%s", (student_id,))
    assert len(rows) == 1 and rows[0]["type"] == "quiz_published" and not rows[0]["is_read"]
    login(db_client, "student@integration.test")
    assert b"Instructor quiz" in db_client.get("/notifications/").data
    assert repo.fetch_one("SELECT is_read FROM notifications WHERE id=%s", (rows[0]["id"],))["is_read"]


def test_results_csv_and_print_page(db_client):
    require_route(db_client, "analytics.results")
    course_id = instructor_course(db_client)
    quiz_id, question_id = linked_quiz(db_client, course_id)
    student_id = add_user("Student", "student@integration.test", "student")
    repo = BaseRepository()
    repo.execute("UPDATE quizzes SET is_published=TRUE, start_time=NOW()-INTERVAL 1 DAY, end_time=NOW()-INTERVAL 1 HOUR WHERE id=%s", (quiz_id,))
    attempt_id = repo.execute("INSERT INTO attempts (quiz_id,student_id,attempt_number,score,status) VALUES (%s,%s,1,2,'graded')", (quiz_id, student_id))
    repo.execute("INSERT INTO attempt_question_order (attempt_id,question_id,position,option_order) VALUES (%s,%s,1,'[]')", (attempt_id,question_id))
    response = db_client.get(f"/analytics/{quiz_id}")
    assert b"100.00%" in response.data and b"Print Results" in response.data
    records = list(csv.DictReader(StringIO(db_client.get(f"/analytics/{quiz_id}/csv").text)))
    assert len(records) == 1 and records[0]["Percent"] == "100.00"
    assert repo.fetch_one("SELECT score FROM attempts WHERE id=%s", (attempt_id,))["score"] == 2
