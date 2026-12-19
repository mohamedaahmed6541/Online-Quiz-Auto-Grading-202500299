from models.quiz import Quiz
from models.question import Question
from repositories.base_repository import BaseRepository


class QuizRepository(BaseRepository):
    def get_by_id(self, id):
        row = self.fetch_one("SELECT * FROM quizzes WHERE id = %s", (id,))
        return Quiz(**row) if row else None

    def get_by_course(self, course_id):
        rows = self.fetch_all(
            "SELECT * FROM quizzes WHERE course_id = %s", (course_id,)
        )
        return [Quiz(**row) for row in rows]

    def list_for_course(self, course_id):
        return self.get_by_course(course_id)

    def create_draft(self, course_id, title, duration_minutes,
                     start_time, end_time, max_attempts,
                     shuffle, show_answers):
        return self.execute(
            """
            INSERT INTO quizzes
            (course_id, title, duration_minutes, start_time,
             end_time, max_attempts, shuffle, show_answers,
             is_published)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, FALSE)
            """,
            (course_id, title, duration_minutes, start_time, end_time,
             max_attempts, shuffle, show_answers)
        )

    def list_linked_questions(self, quiz_id):
        rows = self.fetch_all(
            """
            SELECT q.* FROM questions q
            JOIN quiz_questions qq ON q.id = qq.question_id
            WHERE qq.quiz_id = %s
            ORDER BY qq.position
            """,
            (quiz_id,)
        )
        return [Question(**row) for row in rows]

    def add_bank_question(self, quiz_id, question_id):
        row = self.fetch_one(
            """
            SELECT COALESCE(MAX(position), 0) AS last_position
            FROM quiz_questions
            WHERE quiz_id = %s
            """,
            (quiz_id,)
        )
        self.execute(
            """
            INSERT INTO quiz_questions
            (quiz_id, question_id, position)
            VALUES (%s, %s, %s)
            """,
            (quiz_id, question_id, row["last_position"] + 1)
        )

    def random_bank_questions(self, quiz_id, course_id,
                              count, topic=None):
        sql = """
            SELECT q.* FROM questions q
            WHERE q.course_id = %s
            AND NOT EXISTS (
                SELECT 1 FROM quiz_questions qq
                WHERE qq.quiz_id = %s
                AND qq.question_id = q.id
            )
        """
        params = [course_id, quiz_id]
        if topic:
            sql += " AND q.topic = %s"
            params.append(topic)
        sql += " ORDER BY RAND() LIMIT %s"
        params.append(count)
        rows = self.fetch_all(sql, tuple(params))
        return [Question(**row) for row in rows]

    def publish_draft(self, quiz_id):
        # rowcount comes from the same cursor as the UPDATE, so it is reliable.
        cursor = self.db.cursor()
        try:
            cursor.execute(
                """
                UPDATE quizzes
                SET is_published = TRUE
                WHERE id = %s AND is_published = FALSE
                """,
                (quiz_id,)
            )
            return cursor.rowcount == 1
        finally:
            cursor.close()
