from core.db_singleton import DatabaseConnection
from models.course import Course


class CourseRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_all(self):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        try:
            cursor.execute("SELECT * FROM courses")
            rows = cursor.fetchall()
            return [Course(**row) for row in rows]
        finally:
            cursor.close()

    def get_by_id(self, id):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        try:
            cursor.execute(
                "SELECT * FROM courses WHERE id = %s",
                (id,)
            )

            row = cursor.fetchone()
            return Course(**row) if row else None
        finally:
            cursor.close()

    def get_by_code(self, code):
        cursor = self.db.cursor(dictionary=True, buffered=True)

        try:
            cursor.execute(
                "SELECT * FROM courses WHERE code = %s",
                (code,)
            )

            row = cursor.fetchone()
            return Course(**row) if row else None
        finally:
            cursor.close()

    def create(self, title, code, instructor_id):
        cursor = self.db.cursor()

        try:
            cursor.execute(
                """
                INSERT INTO courses (title, code, instructor_id)
                VALUES (%s, %s, %s)
                """,
                (title, code, instructor_id)
            )

            self.db.commit()
            return cursor.lastrowid
        finally:
            cursor.close()

    def update(self, id, title, code, instructor_id):
        cursor = self.db.cursor()

        try:
            cursor.execute(
                """
                UPDATE courses
                SET title = %s, code = %s, instructor_id = %s
                WHERE id = %s
                """,
                (title, code, instructor_id, id)
            )

            self.db.commit()
        finally:
            cursor.close()

    def delete(self, id):
        cursor = self.db.cursor()

        try:
            cursor.execute(
                "DELETE FROM courses WHERE id = %s",
                (id,)
            )

            self.db.commit()
            return cursor.rowcount > 0
        finally:
            cursor.close()