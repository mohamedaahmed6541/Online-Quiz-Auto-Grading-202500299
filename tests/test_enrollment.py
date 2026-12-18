from unittest.mock import MagicMock, patch
from models.course import Course


def login_as_student(client):
    with client.session_transaction() as session:
        session["user_id"] = 3
        session["name"] = "Student One"
        session["role"] = "student"


@patch("controllers.enrollment_controller.RepositoryFactory")
def test_enroll_valid_code(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_course_by_code.return_value = Course(1, "Software Engineering", "XYZ-123", 2)
    mock_repo.is_enrolled.return_value = False
    mock_repo.get_courses_for_student.return_value = []
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/enrollment/enroll", data={"code": "xyz-123"})

    assert b"Enrolled in Software Engineering" in response.data
    mock_repo.create.assert_called_once_with(3, 1)


@patch("controllers.enrollment_controller.RepositoryFactory")
def test_enroll_invalid_code(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_course_by_code.return_value = None
    mock_repo.get_courses_for_student.return_value = []
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/enrollment/enroll", data={"code": "WRONG"})

    assert b"Invalid course code" in response.data
    mock_repo.create.assert_not_called()


@patch("controllers.enrollment_controller.RepositoryFactory")
def test_enroll_twice(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_course_by_code.return_value = Course(1, "Software Engineering", "XYZ-123", 2)
    mock_repo.is_enrolled.return_value = True
    mock_repo.get_courses_for_student.return_value = []
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.post("/enrollment/enroll", data={"code": "XYZ-123"})

    assert b"already enrolled" in response.data
    mock_repo.create.assert_not_called()


def test_enroll_requires_login(client):
    response = client.post("/enrollment/enroll", data={"code": "XYZ-123"})
    assert response.status_code == 302
    


@patch("controllers.enrollment_controller.RepositoryFactory")
def test_dashboard_shows_attempt_history_with_feedback_link(mock_factory, client):
    mock_repo = MagicMock()
    mock_repo.get_courses_for_student.return_value = []
    mock_repo.get_available_quizzes.return_value = []
    mock_repo.get_history.return_value = [
        {"id": 10, "attempt_number": 1, "status": "graded", "score": 8, "submit_time": None, "quiz_title": "Week 1 Quiz"}
    ]
    mock_factory.get_repository.return_value = mock_repo
    login_as_student(client)

    response = client.get("/enrollment/")

    assert b"Week 1 Quiz" in response.data
    assert b"/grading/result/10" in response.data