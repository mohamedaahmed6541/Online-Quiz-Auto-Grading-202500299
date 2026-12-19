from repositories.account_repository import AccountRepository
from repositories.user_repository import UserRepository
from repositories.course_repository import CourseRepository
from repositories.enrollment_repository import EnrollmentRepository
from repositories.question_repository import QuestionRepository
from repositories.accommodation_repository import AccommodationRepository
from repositories.quiz_repository import QuizRepository
from repositories.analytics_repository import AnalyticsRepository
from repositories.attempt_repository import AttemptRepository
from repositories.answer_repository import AnswerRepository
from repositories.regrade_repository import RegradeRepository
from repositories.notification_repository import NotificationRepository


class RepositoryFactory:
    @staticmethod
    def get_repository(entity_type):
        if entity_type == "user":
            return UserRepository()
        elif entity_type == "account":
            return AccountRepository()
        elif entity_type == "course":
            return CourseRepository()
        elif entity_type == "enrollment":
            return EnrollmentRepository()
        elif entity_type == "question":
            return QuestionRepository()
        elif entity_type == "accommodation":
            return AccommodationRepository()
        elif entity_type == "quiz":
            return QuizRepository()
        elif entity_type == "analytics":
            return AnalyticsRepository()
        elif entity_type == "attempt":
            return AttemptRepository()
        elif entity_type == "answer":
            return AnswerRepository()
        elif entity_type == "regrade":
            return RegradeRepository()
        elif entity_type == "notification":
            return NotificationRepository()
        else:
            raise ValueError("Unknown repository type")
