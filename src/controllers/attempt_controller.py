from datetime import datetime
from flask import Blueprint, render_template, redirect, session
from repositories.repository_factory import RepositoryFactory
from models.attempt import Attempt

attempt_bp = Blueprint("attempts", __name__, url_prefix="/attempts")


@attempt_bp.route("/quiz/<int:quiz_id>")
def start_page(quiz_id):
    if session.get("role") != "student":
        return redirect("/login")

    quiz = RepositoryFactory.get_repository("quiz").get_by_id(quiz_id)
    enrollment_repo = RepositoryFactory.get_repository("enrollment")
    if quiz is None or not enrollment_repo.is_enrolled(session["user_id"], quiz.course_id):
        return "Quiz not found", 404

    attempt_repo = RepositoryFactory.get_repository("attempt")
    used = attempt_repo.count_attempts(quiz.id, session["user_id"])
    error = Attempt.can_start(quiz, used, datetime.now())
    open_attempt = attempt_repo.get_in_progress(quiz.id, session["user_id"])

    return render_template("student/quiz_start.html", quiz=quiz, used=used,
                           error=error, open_attempt=open_attempt)


@attempt_bp.route("/quiz/<int:quiz_id>/start", methods=["POST"])
def start(quiz_id):
    if session.get("role") != "student":
        return redirect("/login")

    quiz = RepositoryFactory.get_repository("quiz").get_by_id(quiz_id)
    enrollment_repo = RepositoryFactory.get_repository("enrollment")
    if quiz is None or not enrollment_repo.is_enrolled(session["user_id"], quiz.course_id):
        return "Quiz not found", 404

    attempt_repo = RepositoryFactory.get_repository("attempt")

    open_attempt = attempt_repo.get_in_progress(quiz.id, session["user_id"])
    if open_attempt:
        return redirect("/attempts/" + str(open_attempt.id))

    used = attempt_repo.count_attempts(quiz.id, session["user_id"])
    error = Attempt.can_start(quiz, used, datetime.now())
    if error:
        return render_template("student/quiz_start.html", quiz=quiz, used=used,
                               error=error, open_attempt=None)

    attempt_id = attempt_repo.create(quiz.id, session["user_id"], used + 1)
    attempt_repo.save_question_order(attempt_id, quiz.id)
    return redirect("/attempts/" + str(attempt_id))


@attempt_bp.route("/<int:attempt_id>")
def take(attempt_id):
    if session.get("role") != "student":
        return redirect("/login")

    attempt_repo = RepositoryFactory.get_repository("attempt")
    attempt = attempt_repo.get_by_id(attempt_id)
    if attempt is None or attempt.student_id != session["user_id"]:
        return "Attempt not found", 404

    quiz = RepositoryFactory.get_repository("quiz").get_by_id(attempt.quiz_id)
    questions = attempt_repo.get_questions(attempt.id)
    options = {}
    for q in questions:
        options[q.id] = attempt_repo.get_options(q.id)

    return render_template("student/quiz_take.html", attempt=attempt, quiz=quiz,
                           questions=questions, options=options)