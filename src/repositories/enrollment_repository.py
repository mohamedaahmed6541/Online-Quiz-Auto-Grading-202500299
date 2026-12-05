from core.db_singleton import DatabaseConnection
from models.enrollment import Enrollment
from models.course import Course


class EnrollmentRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_course_by_code(self, code):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM courses WHERE code=%s", (code,))
        row = cursor.fetchone()
        return Course(**row) if row else None

    def is_enrolled(self, student_id, course_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT * FROM enrollments WHERE student_id=%s AND course_id=%s",
            (student_id, course_id)
        )
        row = cursor.fetchone()
        return row is not None

    def create(self, student_id, course_id):
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s)",
            (student_id, course_id)
        )

    def get_courses_for_student(self, student_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(
            "SELECT courses.* FROM courses "
            "JOIN enrollments ON enrollments.course_id = courses.id "
            "WHERE enrollments.student_id=%s",
            (student_id,)
        )
        rows = cursor.fetchall()
        return [Course(**row) for row in rows]