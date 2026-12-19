from core.db_singleton import DatabaseConnection
from models.user import Notification


class NotificationRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def create(self, user_id, message, type):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        try:
            cursor.execute(
                """
                INSERT INTO notifications (user_id, message, type)
                VALUES (%s, %s, %s)
                """,
                (user_id, message, type)
            )
            return cursor.lastrowid
        finally:
            cursor.close()

    def create_for_course(self, course_id, message, type):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        try:
            cursor.execute(
                """
                INSERT INTO notifications (user_id, message, type)
                SELECT student_id, %s, %s
                FROM enrollments
                WHERE course_id = %s
                """,
                (message, type, course_id)
            )
            return cursor.rowcount
        finally:
            cursor.close()

    def get_for_user(self, user_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        try:
            cursor.execute(
                """
                SELECT * FROM notifications
                WHERE user_id = %s
                ORDER BY created_at DESC, id DESC
                """,
                (user_id,)
            )
            return [Notification(**row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def count_unread(self, user_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        try:
            cursor.execute(
                """
                SELECT COUNT(*) AS unread_count FROM notifications
                WHERE user_id = %s AND is_read = FALSE
                """,
                (user_id,)
            )
            return cursor.fetchone()["unread_count"]
        finally:
            cursor.close()

    def mark_all_read(self, user_id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        try:
            cursor.execute(
                """
                UPDATE notifications SET is_read = TRUE
                WHERE user_id = %s AND is_read = FALSE
                """,
                (user_id,)
            )
        finally:
            cursor.close()
