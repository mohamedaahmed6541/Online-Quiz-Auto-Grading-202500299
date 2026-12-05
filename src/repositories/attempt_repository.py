from core.db_singleton import DatabaseConnection
from models.attempt import Attempt


class AttemptRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_by_id(self, id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM attempts WHERE id=%s", (id,))
        row = cursor.fetchone()
        return Attempt(**row) if row else None
