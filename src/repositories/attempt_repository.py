from core.db_singleton import DatabaseConnection
from models.attempt import Attempt
from models.quiz import Quiz
from models.question import Question, Option


class AttemptRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_by_id(self, id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM attempts WHERE id=%s", (id,))
        row = cursor.fetchone()
        return Attempt(**row) if row else None

    def get_available_quizzes(self, student_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT quizzes.* FROM quizzes "
            "JOIN enrollments ON enrollments.course_id = quizzes.course_id "
            "WHERE enrollments.student_id=%s AND quizzes.is_published=TRUE "
            "ORDER BY quizzes.start_time",
            (student_id,)
        )
        rows = cursor.fetchall()
        return [Quiz(**row) for row in rows]

    def count_attempts(self, quiz_id, student_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT COUNT(*) AS total FROM attempts WHERE quiz_id=%s AND student_id=%s",
            (quiz_id, student_id)
        )
        return cursor.fetchone()["total"]

    def get_in_progress(self, quiz_id, student_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT * FROM attempts WHERE quiz_id=%s AND student_id=%s AND status='in_progress'",
            (quiz_id, student_id)
        )
        row = cursor.fetchone()
        return Attempt(**row) if row else None

    def create(self, quiz_id, student_id, attempt_number):
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO attempts (quiz_id, student_id, attempt_number, status) "
            "VALUES (%s, %s, %s, 'in_progress')",
            (quiz_id, student_id, attempt_number)
        )
        return cursor.lastrowid

    def save_question_order(self, attempt_id, quiz_id):
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO attempt_question_order (attempt_id, question_id, position) "
            "SELECT %s, question_id, position FROM quiz_questions WHERE quiz_id=%s",
            (attempt_id, quiz_id)
        )

    def get_questions(self, attempt_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT questions.* FROM questions "
            "JOIN attempt_question_order ON attempt_question_order.question_id = questions.id "
            "WHERE attempt_question_order.attempt_id=%s "
            "ORDER BY attempt_question_order.position",
            (attempt_id,)
        )
        rows = cursor.fetchall()
        return [Question(**row) for row in rows]

    def get_options(self, question_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM options WHERE question_id=%s ORDER BY id", (question_id,))
        rows = cursor.fetchall()
        return [Option(**row) for row in rows]
    
    def has_question(self, attempt_id, question_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT * FROM attempt_question_order WHERE attempt_id=%s AND question_id=%s",
            (attempt_id, question_id)
        )
        return cursor.fetchone() is not None

    def submit(self, attempt_id):
        cursor = self.db.cursor()
        cursor.execute(
            "UPDATE attempts SET status='submitted', submit_time=NOW() "
            "WHERE id=%s AND status='in_progress'",
            (attempt_id,)
        )
        
    def update_score_and_status(self, attempt_id, score, status):
        cursor = self.db.cursor()
        cursor.execute(
            "UPDATE attempts SET score=%s, status=%s WHERE id=%s",
            (score, status, attempt_id)
        )