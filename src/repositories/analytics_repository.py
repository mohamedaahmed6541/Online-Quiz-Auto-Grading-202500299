from models.quiz import Quiz
from repositories.base_repository import BaseRepository


class AnalyticsRepository(BaseRepository):
    def get_quiz(self, quiz_id, instructor_id):
        row = self.fetch_one(
            """
            SELECT q.* FROM quizzes q
            JOIN courses c ON c.id = q.course_id
            WHERE q.id = %s AND c.instructor_id = %s
            """,
            (quiz_id, instructor_id)
        )
        return Quiz(**row) if row else None

    def get_results(self, quiz_id):
        return self.fetch_all(
            """
            SELECT a.id AS attempt_id, a.student_id, u.name, u.email,
                   a.attempt_number, a.score, a.submit_time,
                   (SELECT COALESCE(SUM(q.points), 0)
                    FROM attempt_question_order o
                    JOIN questions q ON q.id = o.question_id
                    WHERE o.attempt_id = a.id) AS total_points
            FROM attempts a JOIN users u ON u.id = a.student_id
            WHERE a.quiz_id = %s AND a.status = 'graded' AND a.score IS NOT NULL
            ORDER BY a.student_id, a.attempt_number DESC
            """,
            (quiz_id,)
        )

    def get_question_results(self, quiz_id):
        return self.fetch_all(
            """
            SELECT a.id AS attempt_id, q.id AS question_id, q.text,
                   COALESCE(ans.is_correct, FALSE) AS is_correct
            FROM attempts a
            JOIN attempt_question_order o ON o.attempt_id = a.id
            JOIN questions q ON q.id = o.question_id
            LEFT JOIN answers ans ON ans.attempt_id = a.id
                AND ans.question_id = q.id
            WHERE a.quiz_id = %s AND a.status = 'graded' AND a.score IS NOT NULL
            ORDER BY q.id, a.id
            """,
            (quiz_id,)
        )
