from repositories.base_repository import BaseRepository
from repositories.user_repository import UserRepository
from core.password_hasher import PasswordHasher


def add_user(name, email, role, is_active=True):
    user_id = UserRepository().create(name, email, PasswordHasher().hash_password("secret123"), role)
    if not is_active:
        BaseRepository().execute("UPDATE users SET is_active=FALSE WHERE id=%s", (user_id,))
    return user_id


def login(client, email):
    return client.post("/login", data={"email": email, "password": "secret123"})


def add_quiz_data(max_attempts=1):
    repo = BaseRepository()
    instructor_id = add_user("Dr Sami", "sami@test.com", "instructor")
    student_id = add_user("Ali", "ali@test.com", "student")
    course_id = repo.execute(
        "INSERT INTO courses (title, code, instructor_id) VALUES (%s, %s, %s)",
        ("Software Engineering", "CSAI203", instructor_id)
    )

    mcq_id = repo.execute(
        "INSERT INTO questions (course_id, text, type, points) VALUES (%s, %s, 'mcq', 1)",
        (course_id, "What does MVC stand for?")
    )
    mcq_right = repo.execute("INSERT INTO options (question_id, text, is_correct) VALUES (%s, 'Model View Controller', TRUE)", (mcq_id,))
    mcq_wrong = repo.execute("INSERT INTO options (question_id, text, is_correct) VALUES (%s, 'Many Views Combined', FALSE)", (mcq_id,))

    multi_id = repo.execute(
        "INSERT INTO questions (course_id, text, type, points) VALUES (%s, %s, 'multi_select', 2)",
        (course_id, "Which are functional requirements?")
    )
    multi_a = repo.execute("INSERT INTO options (question_id, text, is_correct) VALUES (%s, 'User login', TRUE)", (multi_id,))
    multi_b = repo.execute("INSERT INTO options (question_id, text, is_correct) VALUES (%s, 'User registration', TRUE)", (multi_id,))
    repo.execute("INSERT INTO options (question_id, text, is_correct) VALUES (%s, 'Respond in 2 seconds', FALSE)", (multi_id,))

    quiz_id = repo.execute(
        "INSERT INTO quizzes (course_id, title, duration_minutes, start_time, end_time, "
        "max_attempts, shuffle, show_answers, is_published) "
        "VALUES (%s, 'Week 1 Quiz', 30, NOW() - INTERVAL 1 HOUR, NOW() + INTERVAL 1 DAY, %s, FALSE, TRUE, TRUE)",
        (course_id, max_attempts)
    )
    repo.execute("INSERT INTO quiz_questions (quiz_id, question_id, position) VALUES (%s, %s, 1)", (quiz_id, mcq_id))
    repo.execute("INSERT INTO quiz_questions (quiz_id, question_id, position) VALUES (%s, %s, 2)", (quiz_id, multi_id))

    return {"instructor_id": instructor_id, "student_id": student_id, "course_id": course_id,
            "quiz_id": quiz_id, "mcq_id": mcq_id, "mcq_right": mcq_right, "mcq_wrong": mcq_wrong,
            "multi_id": multi_id, "multi_a": multi_a, "multi_b": multi_b}


def enroll_and_start(client, data):
    login(client, "ali@test.com")
    client.post("/enrollment/enroll", data={"code": "CSAI203"})
    response = client.post("/attempts/quiz/" + str(data["quiz_id"]) + "/start")
    return int(response.headers["Location"].split("/")[-1])


def test_register_then_login_goes_to_student_dashboard(db_client):
    response = db_client.post("/register", data={"name": "Mona", "email": "mona@test.com",
                                                 "password": "secret123", "role": "student"})
    assert b"Account created" in response.data

    response = login(db_client, "mona@test.com")
    assert response.status_code == 302
    assert db_client.get("/dashboard").headers["Location"] == "/enrollment/"


def test_register_rejects_duplicate_email(db_client):
    add_user("Mona", "mona@test.com", "student")
    response = db_client.post("/register", data={"name": "Mona 2", "email": "mona@test.com",
                                                 "password": "secret123", "role": "student"})
    assert b"already registered" in response.data


def test_wrong_password_and_suspended_account_cannot_log_in(db_client):
    add_user("Ali", "ali@test.com", "student")
    add_user("Omar", "omar@test.com", "student", is_active=False)

    response = db_client.post("/login", data={"email": "ali@test.com", "password": "wrong1"})
    assert b"Invalid email or password" in response.data

    response = login(db_client, "omar@test.com")
    assert b"suspended" in response.data


def test_enroll_with_course_code(db_client):
    add_quiz_data()
    login(db_client, "ali@test.com")

    response = db_client.post("/enrollment/enroll", data={"code": "csai203"})
    assert b"Enrolled in Software Engineering" in response.data

    response = db_client.post("/enrollment/enroll", data={"code": "CSAI203"})
    assert b"already enrolled" in response.data

    response = db_client.post("/enrollment/enroll", data={"code": "NOPE1"})
    assert b"Invalid course code" in response.data


def test_full_quiz_flow_saves_submits_and_grades(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)
    url = "/attempts/" + str(attempt_id)

    page = db_client.get(url)
    assert b"What does MVC stand for?" in page.data

    response = db_client.post(url + "/save", data={"question_id": data["mcq_id"],
                                                   "option_ids": [data["mcq_right"]]})
    assert response.status_code == 200
    db_client.post(url + "/save", data={"question_id": data["multi_id"],
                                        "option_ids": [data["multi_a"]]})

    response = db_client.post(url + "/submit")
    assert response.headers["Location"] == "/grading/result/" + str(attempt_id)

    result = db_client.get("/grading/result/" + str(attempt_id))
    assert b"Your score: 2.00 / 3.00" in result.data

    row = BaseRepository().fetch_one("SELECT status, score FROM attempts WHERE id=%s", (attempt_id,))
    assert row["status"] == "graded"
    assert float(row["score"]) == 2.0


def test_save_rejects_question_not_in_attempt(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)

    response = db_client.post("/attempts/" + str(attempt_id) + "/save",
                              data={"question_id": 9999, "option_ids": [1]})
    assert response.status_code == 400


def test_max_attempts_blocks_second_attempt(db_client):
    data = add_quiz_data(max_attempts=1)
    attempt_id = enroll_and_start(db_client, data)
    db_client.post("/attempts/" + str(attempt_id) + "/submit")

    response = db_client.post("/attempts/quiz/" + str(data["quiz_id"]) + "/start")
    assert response.status_code == 200
    count = BaseRepository().fetch_one("SELECT COUNT(*) AS total FROM attempts")["total"]
    assert count == 1


def test_tab_switch_is_logged(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)
    url = "/attempts/" + str(attempt_id) + "/tab"

    assert db_client.post(url, data={"event": "left"}).status_code == 200
    assert db_client.post(url, data={"event": "returned"}).status_code == 200
    assert db_client.post(url, data={"event": "other"}).status_code == 400

    row = BaseRepository().fetch_one("SELECT * FROM tab_switch_events WHERE attempt_id=%s", (attempt_id,))
    assert row["left_at"] is not None
    assert row["returned_at"] is not None


def test_expired_attempt_is_submitted_automatically(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)
    BaseRepository().execute(
        "UPDATE attempts SET start_time = NOW() - INTERVAL 2 HOUR WHERE id=%s", (attempt_id,)
    )

    response = db_client.get("/attempts/" + str(attempt_id))
    assert response.headers["Location"] == "/grading/result/" + str(attempt_id)

    row = BaseRepository().fetch_one("SELECT status FROM attempts WHERE id=%s", (attempt_id,))
    assert row["status"] == "graded"


def test_student_cannot_open_another_students_attempt(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)
    add_user("Sara", "sara@test.com", "student")

    db_client.get("/logout")
    login(db_client, "sara@test.com")
    assert db_client.get("/attempts/" + str(attempt_id)).status_code == 404
    assert db_client.get("/grading/result/" + str(attempt_id)).status_code == 404


def test_regrade_request_accepted_updates_score_and_audit_log(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)
    db_client.post("/attempts/" + str(attempt_id) + "/save",
                   data={"question_id": data["mcq_id"], "option_ids": [data["mcq_wrong"]]})
    db_client.post("/attempts/" + str(attempt_id) + "/submit")

    answer = BaseRepository().fetch_one(
        "SELECT id FROM answers WHERE attempt_id=%s AND question_id=%s", (attempt_id, data["mcq_id"])
    )
    response = db_client.post("/grading/regrade/" + str(answer["id"]), data={"reason": "Please check"})
    assert b"Regrade request sent" in response.data

    db_client.get("/logout")
    login(db_client, "sami@test.com")
    page = db_client.get("/grading/regrades")
    assert b"Please check" in page.data

    request_id = BaseRepository().fetch_one("SELECT id FROM regrade_requests")["id"]
    response = db_client.post("/grading/regrades/" + str(request_id),
                              data={"decision": "accept", "new_points": "1", "response": "OK"})
    assert b"score was updated" in response.data

    score = BaseRepository().fetch_one("SELECT score FROM attempts WHERE id=%s", (attempt_id,))["score"]
    assert float(score) == 1.0
    log = BaseRepository().fetch_one("SELECT old_points, new_points FROM audit_log")
    assert float(log["old_points"]) == 0.0
    assert float(log["new_points"]) == 1.0


def test_dashboard_shows_attempt_history(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)
    db_client.post("/attempts/" + str(attempt_id) + "/submit")

    page = db_client.get("/enrollment/")
    assert b"Software Engineering" in page.data
    assert b"Week 1 Quiz" in page.data


def test_dashboard_redirects_by_role(db_client):
    assert db_client.get("/dashboard").headers["Location"] == "/login"
    assert db_client.get("/login").status_code == 200
    assert db_client.get("/register").status_code == 200

    add_user("Dr Sami", "sami@test.com", "instructor")
    login(db_client, "sami@test.com")
    assert db_client.get("/dashboard").headers["Location"] == "/quizzes/dashboard"
    assert db_client.get("/enrollment/").headers["Location"] == "/login"

    db_client.get("/logout")
    assert db_client.get("/dashboard").headers["Location"] == "/login"


def test_regrade_request_rejected_keeps_score(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)
    db_client.post("/attempts/" + str(attempt_id) + "/submit")

    answer_id = BaseRepository().execute(
        "INSERT INTO answers (attempt_id, question_id, selected_option_ids, is_correct, points_earned) "
        "VALUES (%s, %s, '[]', FALSE, 0)", (attempt_id, data["mcq_id"])
    )
    db_client.post("/grading/regrade/" + str(answer_id), data={"reason": "Please check"})
    response = db_client.post("/grading/regrade/" + str(answer_id), data={"reason": "Again"})
    assert b"already have a pending request" in response.data

    db_client.get("/logout")
    login(db_client, "sami@test.com")
    request_id = BaseRepository().fetch_one("SELECT id FROM regrade_requests")["id"]
    response = db_client.post("/grading/regrades/" + str(request_id),
                              data={"decision": "reject", "response": "Answer is wrong"})
    assert b"Request rejected" in response.data

    row = BaseRepository().fetch_one("SELECT status FROM regrade_requests WHERE id=%s", (request_id,))
    assert row["status"] == "rejected"


def add_accommodation(data, extra_minutes, extra_attempts):
    BaseRepository().execute(
        "INSERT INTO accommodations (quiz_id, student_id, extra_minutes, extra_attempts) "
        "VALUES (%s, %s, %s, %s)",
        (data["quiz_id"], data["student_id"], extra_minutes, extra_attempts)
    )


def test_extra_minutes_keep_the_attempt_open(db_client):
    data = add_quiz_data()
    add_accommodation(data, 15, 0)
    attempt_id = enroll_and_start(db_client, data)
    BaseRepository().execute(
        "UPDATE attempts SET start_time = NOW() - INTERVAL 40 MINUTE WHERE id=%s", (attempt_id,)
    )

    page = db_client.get("/attempts/" + str(attempt_id))
    assert page.status_code == 200
    assert b"What does MVC stand for?" in page.data

    BaseRepository().execute(
        "UPDATE attempts SET start_time = NOW() - INTERVAL 46 MINUTE WHERE id=%s", (attempt_id,)
    )
    response = db_client.get("/attempts/" + str(attempt_id))
    assert response.headers["Location"] == "/grading/result/" + str(attempt_id)


def test_extra_attempt_allows_a_second_attempt(db_client):
    data = add_quiz_data(max_attempts=1)
    add_accommodation(data, 0, 1)
    attempt_id = enroll_and_start(db_client, data)
    db_client.post("/attempts/" + str(attempt_id) + "/submit")

    page = db_client.get("/enrollment/")
    assert b"1 / 2" in page.data

    response = db_client.post("/attempts/quiz/" + str(data["quiz_id"]) + "/start")
    assert response.status_code == 302
    count = BaseRepository().fetch_one("SELECT COUNT(*) AS total FROM attempts")["total"]
    assert count == 2


def test_resolved_regrade_notifies_student(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)
    db_client.post("/attempts/" + str(attempt_id) + "/save",
                   data={"question_id": data["mcq_id"], "option_ids": [data["mcq_wrong"]]})
    db_client.post("/attempts/" + str(attempt_id) + "/submit")
    answer = BaseRepository().fetch_one("SELECT id FROM answers WHERE attempt_id=%s", (attempt_id,))
    db_client.post("/grading/regrade/" + str(answer["id"]), data={"reason": "Please check"})

    db_client.get("/logout")
    login(db_client, "sami@test.com")
    request_id = BaseRepository().fetch_one("SELECT id FROM regrade_requests")["id"]
    db_client.post("/grading/regrades/" + str(request_id),
                   data={"decision": "accept", "new_points": "1", "response": "OK"})

    db_client.get("/logout")
    login(db_client, "ali@test.com")
    page = db_client.get("/enrollment/")
    assert b"1 new" in page.data

    page = db_client.get("/notifications/")
    assert b"was accepted" in page.data
    page = db_client.get("/enrollment/")
    assert b"1 new" not in page.data


def test_result_page_can_be_printed(db_client):
    data = add_quiz_data()
    attempt_id = enroll_and_start(db_client, data)
    db_client.post("/attempts/" + str(attempt_id) + "/submit")

    page = db_client.get("/grading/result/" + str(attempt_id))
    assert b"Print Grades" in page.data
    assert b"print.css" in page.data


def test_sidebar_shows_unread_notification_count(db_client):
    student_id = add_user("Ali", "ali@test.com", "student")
    BaseRepository().execute(
        "INSERT INTO notifications (user_id, message, type) VALUES (%s, 'New quiz published: Week 1 Quiz', 'quiz_published')",
        (student_id,)
    )
    login(db_client, "ali@test.com")

    page = db_client.get("/enrollment/")
    assert b'class="nav-count"' in page.data

    db_client.get("/notifications/")
    page = db_client.get("/enrollment/")
    assert b'class="nav-count"' not in page.data

