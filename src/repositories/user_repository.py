from core.db_singleton import DatabaseConnection
from models.user import User


class UserRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_all(self):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM users")
        rows = cursor.fetchall()
        return [User(**row) for row in rows]

    def get_by_id(self, id):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM users WHERE id=%s", (id,))
        row = cursor.fetchone()
        return User(**row) if row else None

    def get_by_email(self, email):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        row = cursor.fetchone()
        return User(**row) if row else None

    def create(self, name, email, password_hash, role):
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
            (name, email, password_hash, role)
        )
        return cursor.lastrowid