from repositories.base_repository import BaseRepository
from models.enrollment import Enrollment
from models.course import Course


class EnrollmentRepository(BaseRepository):
    def get_course_by_code(self, code):
        row = self.fetch_one("SELECT * FROM courses WHERE code=%s", (code,))
        return Course(**row) if row else None

    def is_enrolled(self, student_id, course_id):
        row = self.fetch_one(
            "SELECT * FROM enrollments WHERE student_id=%s AND course_id=%s",
            (student_id, course_id)
        )
        return row is not None

    def create(self, student_id, course_id):
        self.execute(
            "INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s)",
            (student_id, course_id)
        )

    def get_courses_for_student(self, student_id):
        rows = self.fetch_all(
            "SELECT courses.* FROM courses "
            "JOIN enrollments ON enrollments.course_id = courses.id "
            "WHERE enrollments.student_id=%s",
            (student_id,)
        )
        return [Course(**row) for row in rows]