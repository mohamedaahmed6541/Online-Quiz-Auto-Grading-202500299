from core.password_hasher import PasswordHasher


class User:
    def __init__(self, id, name, email, password_hash, role, created_at, is_active=True):
        self.id = id
        self.name = name
        self.email = email
        self.password_hash = password_hash
        self.role = role
        self.created_at = created_at
        self.is_active = is_active

    def authenticate(self, password):
        return PasswordHasher().check_password(self.password_hash, password)


class Notification:
    def __init__(self, id, user_id, message, type, is_read, created_at):
        self.id = id
        self.user_id = user_id
        self.message = message
        self.type = type
        self.is_read = is_read
        self.created_at = created_at