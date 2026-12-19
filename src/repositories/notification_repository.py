from models.user import Notification
from repositories.base_repository import BaseRepository


class NotificationRepository(BaseRepository):
    def create(self, user_id, message, type):
        return self.execute(
            """
            INSERT INTO notifications (user_id, message, type)
            VALUES (%s, %s, %s)
            """,
            (user_id, message, type)
        )

    def create_for_course(self, course_id, message, type):
        self.execute(
            """
            INSERT INTO notifications (user_id, message, type)
            SELECT student_id, %s, %s
            FROM enrollments
            WHERE course_id = %s
            """,
            (message, type, course_id)
        )

    def get_for_user(self, user_id):
        rows = self.fetch_all(
            """
            SELECT * FROM notifications
            WHERE user_id = %s
            ORDER BY created_at DESC, id DESC
            """,
            (user_id,)
        )
        return [Notification(**row) for row in rows]

    def count_unread(self, user_id):
        row = self.fetch_one(
            """
            SELECT COUNT(*) AS unread_count FROM notifications
            WHERE user_id = %s AND is_read = FALSE
            """,
            (user_id,)
        )
        return row["unread_count"]

    def mark_read(self, notification_id, user_id):
        self.execute(
            """
            UPDATE notifications SET is_read = TRUE
            WHERE id = %s AND user_id = %s
            """,
            (notification_id, user_id)
        )

    def mark_all_read(self, user_id):
        self.execute(
            """
            UPDATE notifications SET is_read = TRUE
            WHERE user_id = %s AND is_read = FALSE
            """,
            (user_id,)
        )
