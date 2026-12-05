from repositories.user_repository import UserRepository

from repositories.enrollment_repository import EnrollmentRepository

from repositories.attempt_repository import AttemptRepository
from repositories.answer_repository import AnswerRepository


class RepositoryFactory:
    @staticmethod
    def get_repository(entity_type):
        if entity_type == "user":
            return UserRepository()
        
        elif entity_type == "enrollment":
            return EnrollmentRepository()
        
        elif entity_type == "attempt":
            return AttemptRepository()
        elif entity_type == "answer":
            return AnswerRepository()
        else:
            raise ValueError("Unknown repository type")
