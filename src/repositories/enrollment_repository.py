from core.db_singleton import DatabaseConnection
from models.enrollment import Enrollment


class EnrollmentRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()
