from core.db_singleton import DatabaseConnection
from models.attempt import RegradeRequest


class RegradeRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def create(self, answer_id, reason):
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO regrade_requests (answer_id, reason, status) VALUES (%s, %s, 'pending')",
            (answer_id, reason)
        )
        return cursor.lastrowid

    def has_pending(self, answer_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT id FROM regrade_requests WHERE answer_id=%s AND status='pending'",
            (answer_id,)
        )
        return cursor.fetchone() is not None

    def get_for_attempt(self, attempt_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT regrade_requests.* FROM regrade_requests "
            "JOIN answers ON answers.id = regrade_requests.answer_id "
            "WHERE answers.attempt_id=%s ORDER BY regrade_requests.id",
            (attempt_id,)
        )
        rows = cursor.fetchall()
        requests = {}
        for row in rows:
            requests[row["answer_id"]] = RegradeRequest(**row)
        return requests

    def get_pending_for_instructor(self, instructor_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT regrade_requests.id, regrade_requests.reason, "
            "answers.points_earned, questions.text AS question_text, questions.points AS max_points, "
            "users.name AS student_name, quizzes.title AS quiz_title "
            "FROM regrade_requests "
            "JOIN answers ON answers.id = regrade_requests.answer_id "
            "JOIN questions ON questions.id = answers.question_id "
            "JOIN attempts ON attempts.id = answers.attempt_id "
            "JOIN users ON users.id = attempts.student_id "
            "JOIN quizzes ON quizzes.id = attempts.quiz_id "
            "JOIN courses ON courses.id = quizzes.course_id "
            "WHERE regrade_requests.status='pending' AND courses.instructor_id=%s "
            "ORDER BY regrade_requests.id",
            (instructor_id,)
        )
        return cursor.fetchall()

    def get_details(self, request_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT regrade_requests.id, regrade_requests.status, regrade_requests.answer_id, "
            "answers.attempt_id, answers.points_earned, questions.points AS max_points, "
            "courses.instructor_id "
            "FROM regrade_requests "
            "JOIN answers ON answers.id = regrade_requests.answer_id "
            "JOIN questions ON questions.id = answers.question_id "
            "JOIN attempts ON attempts.id = answers.attempt_id "
            "JOIN quizzes ON quizzes.id = attempts.quiz_id "
            "JOIN courses ON courses.id = quizzes.course_id "
            "WHERE regrade_requests.id=%s",
            (request_id,)
        )
        return cursor.fetchone()

    def resolve(self, request_id, status, instructor_response):
        cursor = self.db.cursor()
        cursor.execute(
            "UPDATE regrade_requests SET status=%s, instructor_response=%s, resolved_at=NOW() "
            "WHERE id=%s AND status='pending'",
            (status, instructor_response, request_id)
        )

    def add_audit_log(self, answer_id, changed_by, old_points, new_points):
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO audit_log (answer_id, changed_by, old_points, new_points) "
            "VALUES (%s, %s, %s, %s)",
            (answer_id, changed_by, old_points, new_points)
        )