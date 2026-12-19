from models.quiz import Accommodation, Quiz
from models.user import User
from repositories.base_repository import BaseRepository


class AccommodationRepository(BaseRepository):
    def get_for(self, quiz_id, student_id):
        row = self.fetch_one(
            "SELECT extra_minutes, extra_attempts FROM accommodations WHERE quiz_id = %s AND student_id = %s",
            (quiz_id, student_id)
        )
        return row if row else {"extra_minutes": 0, "extra_attempts": 0}

    def get_for_quiz(self, quiz_id):
        rows = self.fetch_all(
            "SELECT * FROM accommodations WHERE quiz_id = %s ORDER BY student_id",
            (quiz_id,)
        )
        return [Accommodation(**row) for row in rows]

    def upsert(self, quiz_id, student_id, extra_minutes, extra_attempts):
        self.execute(
            """
            INSERT INTO accommodations
                (quiz_id, student_id, extra_minutes, extra_attempts)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE extra_minutes = %s, extra_attempts = %s
            """,
            (quiz_id, student_id, extra_minutes, extra_attempts,
             extra_minutes, extra_attempts)
        )

    def get_instructor_quizzes(self, instructor_id):
        rows = self.fetch_all(
            """
            SELECT q.* FROM quizzes q
            JOIN courses c ON c.id = q.course_id
            WHERE c.instructor_id = %s
            ORDER BY q.title, q.id
            """,
            (instructor_id,)
        )
        return [Quiz(**row) for row in rows]

    def get_students(self, course_id):
        rows = self.fetch_all(
            """
            SELECT u.id, u.name, u.email, u.role, u.created_at, u.is_active,
                   NULL AS password_hash
            FROM users u JOIN enrollments e ON e.student_id = u.id
            WHERE e.course_id = %s AND u.role = 'student'
            ORDER BY u.name, u.id
            """,
            (course_id,)
        )
        return [User(**row) for row in rows]
