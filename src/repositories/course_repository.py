from mysql.connector import IntegrityError
from models.course import Course
from models.user import User
from repositories.base_repository import BaseRepository


class CourseRepository(BaseRepository):
    def get_all(self):
        rows = self.fetch_all("SELECT * FROM courses")
        return [Course(**row) for row in rows]

    def get_by_id(self, id):
        row = self.fetch_one("SELECT * FROM courses WHERE id = %s", (id,))
        return Course(**row) if row else None

    def get_instructors(self):
        rows = self.fetch_all("SELECT * FROM users WHERE role = 'instructor'")
        return [User(**row) for row in rows]

    def code_exists(self, code):
        return self.fetch_one(
            "SELECT id FROM courses WHERE UPPER(code) = %s", (code.upper(),)
        ) is not None

    def create(self, title, code, instructor_id):
        try:
            return self.execute(
                """
                INSERT INTO courses
                (title, code, instructor_id)
                VALUES (%s, %s, %s)
                """,
                (title, code, instructor_id)
            )
        except IntegrityError as error:
            if error.errno == 1062:
                return None
            raise
