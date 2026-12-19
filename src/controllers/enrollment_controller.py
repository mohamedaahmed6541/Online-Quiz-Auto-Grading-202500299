from datetime import datetime
from flask import Blueprint, render_template, request, redirect, session
from repositories.repository_factory import RepositoryFactory
from models.attempt import Attempt
from controllers.attempt_controller import get_extras

enrollment_bp = Blueprint("enrollment", __name__, url_prefix="/enrollment")


def show_dashboard(error=None, success=None):
    repo = RepositoryFactory.get_repository("enrollment")
    courses = repo.get_courses_for_student(session["user_id"])

    attempt_repo = RepositoryFactory.get_repository("attempt")
    quizzes = []
    for quiz in attempt_repo.get_available_quizzes(session["user_id"]):
        used = attempt_repo.count_attempts(quiz.id, session["user_id"])
        minutes, max_attempts = get_extras(quiz, session["user_id"])
        status = Attempt.can_start(quiz, used, datetime.now(), max_attempts - quiz.max_attempts)
        quizzes.append({"quiz": quiz, "used": used, "status": status,
                        "minutes": minutes, "max_attempts": max_attempts})

    history = attempt_repo.get_history(session["user_id"])
    unread = RepositoryFactory.get_repository("notification").count_unread(session["user_id"])

    return render_template("student/dashboard.html", name=session["name"],
                           courses=courses, quizzes=quizzes, history=history,
                           unread=unread, error=error, success=success)


@enrollment_bp.route("/")
def dashboard():
    if session.get("role") != "student":
        return redirect("/login")
    return show_dashboard()


@enrollment_bp.route("/enroll", methods=["POST"])
def enroll():
    if session.get("role") != "student":
        return redirect("/login")

    code = request.form.get("code", "").strip().upper()
    if code == "":
        return show_dashboard(error="Please enter a course code")

    repo = RepositoryFactory.get_repository("enrollment")
    course = repo.get_course_by_code(code)

    if course is None:
        return show_dashboard(error="Invalid course code")

    if repo.is_enrolled(session["user_id"], course.id):
        return show_dashboard(error="You are already enrolled in " + course.title)

    repo.create(session["user_id"], course.id)
    return show_dashboard(success="Enrolled in " + course.title)