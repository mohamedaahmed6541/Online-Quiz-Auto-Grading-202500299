from models.question import Question, Option
from repositories.base_repository import BaseRepository


class QuestionRepository(BaseRepository):
    def get_by_id(self, id):
        row = self.fetch_one("SELECT * FROM questions WHERE id = %s", (id,))
        return Question(**row) if row else None

    def get_by_course(self, course_id):
        rows = self.fetch_all(
            "SELECT * FROM questions WHERE course_id = %s", (course_id,)
        )
        return [Question(**row) for row in rows]

    def get_options(self, question_id):
        rows = self.fetch_all(
            "SELECT * FROM options WHERE question_id = %s", (question_id,)
        )
        return [Option(**row) for row in rows]

    def create(self, course_id, text, type, difficulty,
               topic, points, explanation, options):
        question_id = self.execute(
            """
            INSERT INTO questions
            (course_id, text, type, difficulty,
             topic, points, explanation)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (course_id, text, type, difficulty, topic, points, explanation)
        )
        for option in options:
            self.execute(
                """
                INSERT INTO options (question_id, text, is_correct)
                VALUES (%s, %s, %s)
                """,
                (question_id, option["text"], option["is_correct"])
            )
        return question_id

    def delete(self, id):
        cursor = self.db.cursor()
        try:
            cursor.execute("DELETE FROM questions WHERE id = %s", (id,))
            return cursor.rowcount > 0
        finally:
            cursor.close()
