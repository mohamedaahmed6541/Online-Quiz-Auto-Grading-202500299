from core.db_singleton import DatabaseConnection
from models.question import Question, Option


class QuestionRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_by_id(self, id):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        try:
            cursor.execute(
                "SELECT * FROM questions WHERE id = %s",
                (id,)
            )

            row = cursor.fetchone()
            return Question(**row) if row else None
        finally:
            cursor.close()

    def get_by_course(self, course_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        try:
            cursor.execute(
                "SELECT * FROM questions WHERE course_id = %s",
                (course_id,)
            )

            rows = cursor.fetchall()
            return [Question(**row) for row in rows]
        finally:
            cursor.close()

    def get_options(self, question_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        try:
            cursor.execute(
                "SELECT * FROM options WHERE question_id = %s",
                (question_id,)
            )

            rows = cursor.fetchall()
            return [Option(**row) for row in rows]
        finally:
            cursor.close()

    def create(self, course_id, text, type, difficulty,
               topic, points, explanation, options):

        cursor = self.db.cursor()

        try:
            self.db.start_transaction()

            cursor.execute(
                """
                INSERT INTO questions
                (course_id, text, type, difficulty,
                 topic, points, explanation)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (course_id, text, type, difficulty,
                 topic, points, explanation)
            )

            question_id = cursor.lastrowid

            for option in options:
                cursor.execute(
                    """
                    INSERT INTO options
                    (question_id, text, is_correct)
                    VALUES (%s, %s, %s)
                    """,
                    (
                        question_id,
                        option["text"],
                        option["is_correct"]
                    )
                )

            self.db.commit()
            return question_id

        except Exception:
            self.db.rollback()
            raise

        finally:
            cursor.close()

    def delete(self, id):
        cursor = self.db.cursor()

        try:
            cursor.execute(
                "DELETE FROM questions WHERE id = %s",
                (id,)
            )

            self.db.commit()
            return cursor.rowcount > 0
        finally:
            cursor.close()