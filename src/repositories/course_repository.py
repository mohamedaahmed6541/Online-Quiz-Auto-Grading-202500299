from core.db_singleton import DatabaseConnection
from models.course import Course
from models.user import User

class CourseRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_all(self):
        cursor = self.db.cursor(
            dictionary=True, buffered=True
        )

        cursor.execute("SELECT * FROM courses")
        rows = cursor.fetchall()
        cursor.close()

        return [Course(**row) for row in rows]

    def get_by_id(self, id):
        cursor = self.db.cursor(
            dictionary=True, buffered=True
        )

        cursor.execute(
            "SELECT * FROM courses WHERE id = %s",
            (id,)
        )

        row = cursor.fetchone()
        cursor.close()

        return Course(**row) if row else None

    def get_instructors(self):
        cursor = self.db.cursor(
            dictionary=True, buffered=True
        )

        cursor.execute(
            "SELECT * FROM users WHERE role = 'instructor'"
        )

        rows = cursor.fetchall()
        cursor.close()

        return [User(**row) for row in rows]

    def create(self, title, code, instructor_id):
        cursor = self.db.cursor(
            dictionary=True, buffered=True
        )

        cursor.execute(
            """
            INSERT INTO courses
            (title, code, instructor_id)
            VALUES (%s, %s, %s)
            """,
            (title, code, instructor_id)
        )

        course_id = cursor.lastrowid
        cursor.close()

        return course_id