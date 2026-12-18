from repositories.base_repository import BaseRepository
from models.user import User


class UserRepository(BaseRepository):
    def get_all(self):
        rows = self.fetch_all("SELECT * FROM users")
        return [User(**row) for row in rows]

    def get_by_id(self, id):
        row = self.fetch_one("SELECT * FROM users WHERE id=%s", (id,))
        return User(**row) if row else None

    def get_by_email(self, email):
        row = self.fetch_one("SELECT * FROM users WHERE email=%s", (email,))
        return User(**row) if row else None

    def create(self, name, email, password_hash, role):
        return self.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
            (name, email, password_hash, role)
        )