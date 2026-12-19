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


    # FR7
    def list_for_course(self, course_id):
        from models.quiz import Quiz

        cursor = self.db.cursor(dictionary=True, buffered=True)

        cursor.execute(
            "SELECT * FROM quizzes WHERE course_id = %s",
            (course_id,)
        )

        rows = cursor.fetchall()
        cursor.close()

        return [Quiz(**row) for row in rows]

    def create_draft(self, course_id, title, duration_minutes,
                     start_time, end_time, max_attempts,
                     shuffle, show_answers):

        cursor = self.db.cursor(dictionary=True, buffered=True)

        cursor.execute(
            """
            INSERT INTO quizzes
            (course_id, title, duration_minutes, start_time,
             end_time, max_attempts, shuffle, show_answers,
             is_published)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, FALSE)
            """,
            (
                course_id, title, duration_minutes,
                start_time, end_time, max_attempts,
                shuffle, show_answers
            )
        )

        quiz_id = cursor.lastrowid
        cursor.close()

        return quiz_id

    # FR8
    def list_linked_questions(self, quiz_id):
        from models.question import Question

        cursor = self.db.cursor(dictionary=True, buffered=True)

        cursor.execute(
            """
            SELECT q.* FROM questions q
            JOIN quiz_questions qq ON q.id = qq.question_id
            WHERE qq.quiz_id = %s
            ORDER BY qq.position
            """,
            (quiz_id,)
        )

        rows = cursor.fetchall()
        cursor.close()

        return [Question(**row) for row in rows]

    def add_bank_question(self, quiz_id, question_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        cursor.execute(
            """
            SELECT COALESCE(MAX(position), 0) AS last_position
            FROM quiz_questions
            WHERE quiz_id = %s
            """,
            (quiz_id,)
        )

        position = cursor.fetchone()["last_position"] + 1

        cursor.execute(
            """
            INSERT INTO quiz_questions
            (quiz_id, question_id, position)
            VALUES (%s, %s, %s)
            """,
            (quiz_id, question_id, position)
        )

        cursor.close()

    # FR9
    def random_bank_questions(self, quiz_id, course_id,
                              count, topic=None):

        from models.question import Question

        cursor = self.db.cursor(dictionary=True, buffered=True)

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

        cursor.execute(sql, tuple(params))

        rows = cursor.fetchall()
        cursor.close()

        return [Question(**row) for row in rows]

    # FR10
    def publish_draft(self, quiz_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        try:
            cursor.execute(
                """
                UPDATE quizzes SET is_published = TRUE
                WHERE id = %s AND is_published = FALSE
                """,
                (quiz_id,)
            )
            return cursor.rowcount == 1
        finally:
            cursor.close()
