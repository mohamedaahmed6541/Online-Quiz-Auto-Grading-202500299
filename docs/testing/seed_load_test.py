"""Seed a dedicated empty quiz_load_db. Never use a real quiz database."""
from pathlib import Path
import csv
import os
import sys
import mysql.connector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from core.password_hasher import PasswordHasher


def connection():
    if os.environ.get("DB_NAME") != "quiz_load_db":
        raise SystemExit("Set DB_NAME=quiz_load_db explicitly. Real database is forbidden.")
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database="quiz_load_db", autocommit=False
    )


def seed():
    conn = connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0]:
        raise SystemExit("Load database is not empty. Create a fresh dedicated database.")
    password = "LoadOnly123!"
    hashed = PasswordHasher().hash_password(password)

    def insert(sql, values=()):
        cur.execute(sql, values)
        return cur.lastrowid

    try:
        instructor = insert("INSERT INTO users (name,email,password_hash,role) VALUES (%s,%s,%s,'instructor')",
                            ("Load Teacher", "load.teacher@example.test", hashed))
        course = insert("INSERT INTO courses (title,code,instructor_id) VALUES (%s,%s,%s)",
                        ("Load Test Course", "LOAD203", instructor))
        question = insert("INSERT INTO questions (course_id,text,type,points) VALUES (%s,%s,'mcq',1)",
                          (course, "Load test question"))
        right = insert("INSERT INTO options (question_id,text,is_correct) VALUES (%s,'Correct',TRUE)", (question,))
        wrong = insert("INSERT INTO options (question_id,text,is_correct) VALUES (%s,'Wrong',FALSE)", (question,))
        batches = {}
        for group, expired in (("performance", False), ("submit", True)):
            quiz = insert(
                "INSERT INTO quizzes (course_id,title,duration_minutes,start_time,end_time,is_published) "
                "VALUES (%s,%s,120,NOW()-INTERVAL 4 HOUR,NOW()+INTERVAL 1 DAY,TRUE)",
                (course, "Load " + group)
            )
            insert("INSERT INTO quiz_questions (quiz_id,question_id,position) VALUES (%s,%s,1)", (quiz, question))
            rows = []
            for i in range(1, 101):
                email = f"{group}{i}@example.test"
                student = insert("INSERT INTO users (name,email,password_hash,role) VALUES (%s,%s,%s,'student')",
                                 (f"Load {group} {i}", email, hashed))
                insert("INSERT INTO enrollments (student_id,course_id) VALUES (%s,%s)", (student, course))
                start_sql = "NOW()-INTERVAL 3 HOUR" if expired else "NOW()"
                attempt = insert(
                    f"INSERT INTO attempts (quiz_id,student_id,attempt_number,start_time) VALUES (%s,%s,1,{start_sql})",
                    (quiz, student)
                )
                insert("INSERT INTO attempt_question_order (attempt_id,question_id,position,option_order) VALUES (%s,%s,1,%s)",
                       (attempt, question, f"[{right},{wrong}]"))
                rows.append((email, password, attempt, question, right))
            batches[group] = rows
        conn.commit()
        for group, rows in batches.items():
            path = Path(__file__).with_name("load_" + group + ".csv")
            with path.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows(rows)
            print(f"Wrote {len(rows)} test-only accounts to {path.name}")
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    seed()
