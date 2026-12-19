from datetime import datetime
from flask import Blueprint, render_template, request, redirect, session
from repositories.repository_factory import RepositoryFactory
from models.attempt import Attempt, AttemptQuestionOrder
from controllers.grading_controller import auto_grade

attempt_bp = Blueprint("attempts", __name__, url_prefix="/attempts")


def get_extras(quiz, student_id):
    extra = RepositoryFactory.get_repository("accommodation").get_for(quiz.id, student_id)
    minutes = quiz.duration_minutes + int(extra["extra_minutes"])
    attempts = quiz.max_attempts + int(extra["extra_attempts"])
    return minutes, attempts


def submit_and_grade(attempt_repo, attempt):
    attempt_repo.submit(attempt.id)
    auto_grade(attempt.id)


@attempt_bp.route("/quiz/<int:quiz_id>")
def start_page(quiz_id):
    if session.get("role") != "student":
        return redirect("/login")

    quiz = RepositoryFactory.get_repository("quiz").get_by_id(quiz_id)
    enrollment_repo = RepositoryFactory.get_repository("enrollment")
    if quiz is None or not enrollment_repo.is_enrolled(session["user_id"], quiz.course_id):
        return "Quiz not found", 404

    minutes, max_attempts = get_extras(quiz, session["user_id"])
    attempt_repo = RepositoryFactory.get_repository("attempt")
    open_attempt = attempt_repo.get_in_progress(quiz.id, session["user_id"])
    if open_attempt and open_attempt.is_expired(minutes, datetime.now()):
        submit_and_grade(attempt_repo, open_attempt)
        open_attempt = None

    used = attempt_repo.count_attempts(quiz.id, session["user_id"])
    error = Attempt.can_start(quiz, used, datetime.now(), max_attempts - quiz.max_attempts)

    return render_template("student/quiz_start.html", quiz=quiz, used=used,
                           minutes=minutes, max_attempts=max_attempts,
                           error=error, open_attempt=open_attempt)


@attempt_bp.route("/quiz/<int:quiz_id>/start", methods=["POST"])
def start(quiz_id):
    if session.get("role") != "student":
        return redirect("/login")

    quiz = RepositoryFactory.get_repository("quiz").get_by_id(quiz_id)
    enrollment_repo = RepositoryFactory.get_repository("enrollment")
    if quiz is None or not enrollment_repo.is_enrolled(session["user_id"], quiz.course_id):
        return "Quiz not found", 404

    minutes, max_attempts = get_extras(quiz, session["user_id"])
    attempt_repo = RepositoryFactory.get_repository("attempt")

    open_attempt = attempt_repo.get_in_progress(quiz.id, session["user_id"])
    if open_attempt:
        if open_attempt.is_expired(minutes, datetime.now()):
            submit_and_grade(attempt_repo, open_attempt)
        else:
            return redirect("/attempts/" + str(open_attempt.id))

    used = attempt_repo.count_attempts(quiz.id, session["user_id"])
    error = Attempt.can_start(quiz, used, datetime.now(), max_attempts - quiz.max_attempts)
    if error:
        return render_template("student/quiz_start.html", quiz=quiz, used=used,
                               minutes=minutes, max_attempts=max_attempts,
                               error=error, open_attempt=None)

    attempt_id = attempt_repo.create(quiz.id, session["user_id"], used + 1)

    question_ids = attempt_repo.get_quiz_question_ids(quiz.id)
    option_ids = {}
    for question_id in question_ids:
        option_ids[question_id] = [option.id for option in attempt_repo.get_options(question_id)]

    order = AttemptQuestionOrder.build(question_ids, option_ids, quiz.shuffle)
    attempt_repo.save_question_order(attempt_id, order)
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

    if attempt.status != "in_progress":
        return redirect("/grading/result/" + str(attempt.id))

    minutes, max_attempts = get_extras(quiz, session["user_id"])
    if attempt.is_expired(minutes, datetime.now()):
        submit_and_grade(attempt_repo, attempt)
        return redirect("/grading/result/" + str(attempt.id))

    questions = attempt_repo.get_questions(attempt.id)
    option_orders = attempt_repo.get_option_orders(attempt.id)
    options = {}
    for q in questions:
        options[q.id] = AttemptQuestionOrder.sort_options(attempt_repo.get_options(q.id), option_orders.get(q.id))

    selected = RepositoryFactory.get_repository("answer").get_selected_options(attempt.id)

    remaining = attempt.get_deadline(minutes) - datetime.now()
    seconds_left = max(0, int(remaining.total_seconds()))

    return render_template("student/quiz_take.html", attempt=attempt, quiz=quiz,
                           questions=questions, options=options, selected=selected,
                           seconds_left=seconds_left)


@attempt_bp.route("/<int:attempt_id>/save", methods=["POST"])
def auto_save(attempt_id):
    if session.get("role") != "student":
        return "Not logged in", 403

    attempt_repo = RepositoryFactory.get_repository("attempt")
    attempt = attempt_repo.get_by_id(attempt_id)
    if attempt is None or attempt.student_id != session["user_id"]:
        return "Attempt not found", 404
    if attempt.status != "in_progress":
        return "Attempt already submitted", 403

    quiz = RepositoryFactory.get_repository("quiz").get_by_id(attempt.quiz_id)
    minutes, max_attempts = get_extras(quiz, session["user_id"])
    if attempt.is_expired(minutes, datetime.now()):
        submit_and_grade(attempt_repo, attempt)
        return "Time is up", 403

    question_id = request.form.get("question_id", type=int)
    if question_id is None or not attempt_repo.has_question(attempt.id, question_id):
        return "Invalid question", 400

    valid_ids = []
    for option in attempt_repo.get_options(question_id):
        valid_ids.append(option.id)

    selected_ids = []
    for value in request.form.getlist("option_ids"):
        if value.isdigit() and int(value) in valid_ids:
            selected_ids.append(int(value))

    RepositoryFactory.get_repository("answer").upsert_answer(attempt.id, question_id, selected_ids)
    return "Saved", 200


@attempt_bp.route("/<int:attempt_id>/submit", methods=["POST"])
def submit(attempt_id):
    if session.get("role") != "student":
        return redirect("/login")

    attempt_repo = RepositoryFactory.get_repository("attempt")
    attempt = attempt_repo.get_by_id(attempt_id)
    if attempt is None or attempt.student_id != session["user_id"]:
        return "Attempt not found", 404

    if attempt.status == "in_progress":
        submit_and_grade(attempt_repo, attempt)
    return redirect("/grading/result/" + str(attempt.id))


@attempt_bp.route("/<int:attempt_id>/tab", methods=["POST"])
def log_tab(attempt_id):
    if session.get("role") != "student":
        return "Not logged in", 403

    attempt_repo = RepositoryFactory.get_repository("attempt")
    attempt = attempt_repo.get_by_id(attempt_id)
    if attempt is None or attempt.student_id != session["user_id"]:
        return "Attempt not found", 404
    if attempt.status != "in_progress":
        return "Attempt already submitted", 403

    event = request.form.get("event", "")
    if event == "left":
        attempt_repo.log_tab_left(attempt.id)
    elif event == "returned":
        attempt_repo.log_tab_returned(attempt.id)
    else:
        return "Invalid event", 400
    return "Logged", 200