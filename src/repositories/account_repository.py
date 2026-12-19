from mysql.connector import IntegrityError
from models.user import User
from repositories.base_repository import BaseRepository


class AccountRepository(BaseRepository):
    def get_all(self):
        rows = self.fetch_all("SELECT * FROM users ORDER BY name, id")
        return [User(**row) for row in rows]

    def search(self, query):
        rows = self.fetch_all(
            """
            SELECT * FROM users
            WHERE LOCATE(%s, name) > 0 OR LOCATE(%s, email) > 0
            ORDER BY name, id
            """,
            (query, query)
        )
        return [User(**row) for row in rows]

    def get_by_id(self, user_id):
        row = self.fetch_one("SELECT * FROM users WHERE id = %s", (user_id,))
        return User(**row) if row else None

    def update(self, user_id, name, role):
        self.execute(
            """
            UPDATE users SET name = %s, role = %s
            WHERE id = %s AND role IN ('student', 'instructor')
            """,
            (name, role, user_id)
        )

    def set_active(self, user_id, is_active):
        self.execute(
            """
            UPDATE users SET is_active = %s
            WHERE id = %s AND role IN ('student', 'instructor')
            """,
            (is_active, user_id)
        )

    def has_related_data(self, user_id):
        row = self.fetch_one(
            """
            SELECT (
                EXISTS (SELECT 1 FROM enrollments WHERE student_id = %s)
                OR EXISTS (SELECT 1 FROM attempts WHERE student_id = %s)
                OR EXISTS (SELECT 1 FROM courses WHERE instructor_id = %s)
                OR EXISTS (SELECT 1 FROM accommodations WHERE student_id = %s)
                OR EXISTS (SELECT 1 FROM notifications WHERE user_id = %s)
                OR EXISTS (SELECT 1 FROM audit_log WHERE changed_by = %s)
            ) AS linked
            """,
            (user_id,) * 6
        )
        return bool(row["linked"])

    def delete(self, user_id):
        try:
            self.execute(
                "DELETE FROM users WHERE id = %s AND role IN ('student', 'instructor')",
                (user_id,)
            )
        except IntegrityError as error:
            if error.errno == 1451:
                return False
            raise
        return True
