r"""NFR1 and NFR5 load check without JMeter.

Run from the project root, with the application running on a SEPARATE database:

    (Get-Content deployment\schema.sql -Raw) -replace 'quiz_db', 'quiz_load_db' | mysql -u root -p
    $env:DB_NAME = "quiz_load_db"
    python src/app.py                      (window 1)
    pip install requests
    $env:DB_NAME = "quiz_load_db"
    python docs/testing/nfr_load_check.py  (window 2)

NFR1: 100 logged-in students at the same time, each doing 5 rounds of
      dashboard page + quiz page + auto-save (1,500 requests). Pass if 95% are within 2 seconds.
NFR5: 100 students submit an expired attempt at exactly the same moment.
      Pass if all 100 requests succeed and 100 attempts are graded in the database.
"""
import os
import sys
import threading
import time

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from core.password_hasher import PasswordHasher
from repositories.base_repository import BaseRepository

BASE = os.environ.get("APP_URL", "http://127.0.0.1:5000")
USERS = 100

if os.environ.get("DB_NAME") != "quiz_load_db":
    sys.exit("Set DB_NAME to quiz_load_db first. This script never runs on the real database.")

repo = BaseRepository()
if repo.fetch_one("SELECT COUNT(*) AS total FROM users")["total"] > 0:
    sys.exit("quiz_load_db is not empty. Drop it and create it again from schema.sql.")


def seed():
    password = PasswordHasher().hash_password("secret123")
    instructor = repo.execute("INSERT INTO users (name, email, password_hash, role) "
                              "VALUES ('Load Instructor', 'instructor@load.test', %s, 'instructor')", (password,))
    course = repo.execute("INSERT INTO courses (title, code, instructor_id) VALUES ('Load Test', 'LOAD-1', %s)",
                          (instructor,))
    question = repo.execute("INSERT INTO questions (course_id, text, type, points) VALUES (%s, 'Load question', 'mcq', 1)",
                            (course,))
    option = repo.execute("INSERT INTO options (question_id, text, is_correct) VALUES (%s, 'Right', TRUE)", (question,))
    repo.execute("INSERT INTO options (question_id, text, is_correct) VALUES (%s, 'Wrong', FALSE)", (question,))

    quizzes = {}
    for name, minutes in (("expired", 30), ("open", 600)):
        quizzes[name] = repo.execute(
            "INSERT INTO quizzes (course_id, title, duration_minutes, start_time, end_time, max_attempts, "
            "shuffle, show_answers, is_published) VALUES (%s, %s, %s, NOW() - INTERVAL 3 HOUR, "
            "NOW() + INTERVAL 1 DAY, 1, FALSE, TRUE, TRUE)", (course, name, minutes))
        repo.execute("INSERT INTO quiz_questions (quiz_id, question_id, position) VALUES (%s, %s, 1)",
                     (quizzes[name], question))

    students = []
    for i in range(USERS):
        student = repo.execute("INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, 'student')",
                               ("Student %d" % i, "student%d@load.test" % i, password))
        repo.execute("INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s)", (student, course))
        attempts = {}
        for name, started in (("expired", "NOW() - INTERVAL 2 HOUR"), ("open", "NOW()")):
            attempts[name] = repo.execute(
                "INSERT INTO attempts (quiz_id, student_id, attempt_number, status, start_time) "
                "VALUES (%s, %s, 1, 'in_progress', " + started + ")", (quizzes[name], student))
            repo.execute("INSERT INTO attempt_question_order (attempt_id, question_id, position) VALUES (%s, %s, 1)",
                         (attempts[name], question))
        students.append({"email": "student%d@load.test" % i, "attempts": attempts})
    return students, question, option


def run_together(work):
    barrier = threading.Barrier(len(work))
    threads = []
    for target, args in work:
        def start(target=target, args=args):
            barrier.wait()
            target(*args)
        threads.append(threading.Thread(target=start))
    begin = time.time()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return time.time() - begin


students, question_id, option_id = seed()
for student in students:
    student["session"] = requests.Session()
    response = student["session"].post(BASE + "/login", allow_redirects=False,
                                       data={"email": student["email"], "password": "secret123"})
    if response.status_code != 302:
        sys.exit("Login failed for " + student["email"])
print(USERS, "students seeded and logged in")

times = []
errors = []
lock = threading.Lock()


def nfr1_user(student):
    attempt = student["attempts"]["open"]
    requests_list = [("get", "/enrollment/", None),
                     ("get", "/attempts/%d" % attempt, None),
                     ("post", "/attempts/%d/save" % attempt, {"question_id": question_id, "option_ids": [option_id]})]
    for _ in range(5):
        for method, url, data in requests_list:
            begin = time.time()
            response = getattr(student["session"], method)(BASE + url, data=data, allow_redirects=False)
            with lock:
                times.append(time.time() - begin)
                if response.status_code != 200:
                    errors.append((url, response.status_code))


total = run_together([(nfr1_user, (s,)) for s in students])
times.sort()
within = 100 * sum(1 for t in times if t <= 2) / len(times)
print("\nNFR1 Performance")
print("  requests: %d, errors: %d, total time: %.1fs" % (len(times), len(errors), total))
print("  median: %.3fs, 95th percentile: %.3fs, slowest: %.3fs" % (
    times[len(times) // 2], times[int(len(times) * 0.95)], times[-1]))
print("  within 2 seconds: %.1f%%  ->  %s" % (within, "PASS" if within >= 95 and not errors else "FAIL"))

codes = []


def nfr5_user(student):
    try:
        response = student["session"].post(BASE + "/attempts/%d/submit" % student["attempts"]["expired"],
                                           allow_redirects=False, timeout=60)
        result = response.status_code
    except requests.RequestException as error:
        result = type(error).__name__
    with lock:
        codes.append(result)


total = run_together([(nfr5_user, (s,)) for s in students])
ids = [s["attempts"]["expired"] for s in students]
graded = repo.fetch_one("SELECT COUNT(*) AS total FROM attempts WHERE status = 'graded' "
                        "AND submit_time IS NOT NULL AND id IN (" + ",".join(["%s"] * len(ids)) + ")",
                        tuple(ids))["total"]
ok = sum(1 for c in codes if c == 302)
print("\nNFR5 Concurrency")
print("  simultaneous submissions: %d, successful responses: %d, total time: %.2fs" % (len(codes), ok, total))
print("  graded attempts in the database: %d / %d  ->  %s" % (graded, USERS,
                                                               "PASS" if ok == USERS and graded == USERS else "FAIL"))
