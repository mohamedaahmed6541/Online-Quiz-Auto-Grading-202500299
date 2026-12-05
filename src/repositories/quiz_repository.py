from core.db_singleton import DatabaseConnection
from models.quiz import Quiz
from models.question import Question


class QuizRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_by_id(self, id):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        try:
            cursor.execute(
                "SELECT * FROM quizzes WHERE id = %s",
                (id,)
            )

            row = cursor.fetchone()
            return Quiz(**row) if row else None
        finally:
            cursor.close()

    def get_by_course(self, course_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        try:
            cursor.execute(
                "SELECT * FROM quizzes WHERE course_id = %s",
                (course_id,)
            )

            rows = cursor.fetchall()
            return [Quiz(**row) for row in rows]
        finally:
            cursor.close()

    def create(self, course_id, title, duration_minutes,
               start_time, end_time, max_attempts,
               shuffle, show_answers):

        cursor = self.db.cursor()

        try:
            cursor.execute(
                """
                INSERT INTO quizzes
                (course_id, title, duration_minutes,
                 start_time, end_time, max_attempts,
                 shuffle, show_answers)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    course_id, title, duration_minutes,
                    start_time, end_time, max_attempts,
                    shuffle, show_answers
                )
            )

            self.db.commit()
            return cursor.lastrowid
        finally:
            cursor.close()

    def add_question(self, quiz_id, question_id, position):
        cursor = self.db.cursor()

        try:
            cursor.execute(
                """
                INSERT INTO quiz_questions
                (quiz_id, question_id, position)
                VALUES (%s, %s, %s)
                """,
                (quiz_id, question_id, position)
            )

            self.db.commit()
        finally:
            cursor.close()

    def get_questions(self, quiz_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        try:
            cursor.execute(
                """
                SELECT q.*
                FROM questions q
                JOIN quiz_questions qq
                    ON q.id = qq.question_id
                WHERE qq.quiz_id = %s
                ORDER BY qq.position
                """,
                (quiz_id,)
            )

            rows = cursor.fetchall()
            return [Question(**row) for row in rows]
        finally:
            cursor.close()

    def publish(self, quiz_id):
        cursor = self.db.cursor()

        try:
            cursor.execute(
                """
                UPDATE quizzes
                SET is_published = TRUE
                WHERE id = %s
                """,
                (quiz_id,)
            )

            self.db.commit()
        finally:
            cursor.close()

    def delete(self, quiz_id):
        cursor = self.db.cursor()

        try:
            cursor.execute(
                "DELETE FROM quizzes WHERE id = %s",
                (quiz_id,)
            )

            self.db.commit()
            return cursor.rowcount > 0
        finally:
            cursor.close()