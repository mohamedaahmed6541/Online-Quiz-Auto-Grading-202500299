from datetime import datetime
from flask import Blueprint, render_template, request, redirect, session
from repositories.repository_factory import RepositoryFactory
from models.attempt import Attempt, RegradeRequest
from core.grading_strategies import get_grading_strategy

grading_bp = Blueprint("grading", __name__, url_prefix="/grading")


def auto_grade(attempt_id):
    attempt_repo = RepositoryFactory.get_repository("attempt")
    answer_repo = RepositoryFactory.get_repository("answer")

    points = {}
    types = {}
    for question in attempt_repo.get_questions(attempt_id):
        points[question.id] = question.points
        types[question.id] = question.type

    score = 0
    for answer in answer_repo.get_answers(attempt_id):
        correct_ids = []
        for option in attempt_repo.get_options(answer.question_id):
            if option.is_correct:
                correct_ids.append(option.id)

        strategy = get_grading_strategy(types[answer.question_id])
        earned = strategy.grade(answer, correct_ids, points[answer.question_id])
        answer_repo.save_grade(answer.id, answer.is_correct, earned)
        score = score + earned

    attempt_repo.update_score_and_status(attempt_id, score, "graded")
    return score


def render_result(attempt, error=None, success=None):
    attempt_repo = RepositoryFactory.get_repository("attempt")
    quiz = RepositoryFactory.get_repository("quiz").get_by_id(attempt.quiz_id)

    answers = {}
    for answer in RepositoryFactory.get_repository("answer").get_answers(attempt.id):
        answers[answer.question_id] = answer

    regrades = RepositoryFactory.get_repository("regrade").get_for_attempt(attempt.id)

    questions = attempt_repo.get_questions(attempt.id)
    options = {}
    total = 0
    for question in questions:
        options[question.id] = attempt_repo.get_options(question.id)
        total = total + question.points

    return render_template("student/result.html", attempt=attempt, quiz=quiz, total=total,
                           questions=questions, options=options, answers=answers,
                           regrades=regrades,
                           show_feedback=Attempt.can_show_feedback(quiz, datetime.now()),
                           error=error, success=success)


@grading_bp.route("/result/<int:attempt_id>")
def result(attempt_id):
    if session.get("role") != "student":
        return redirect("/login")

    attempt = RepositoryFactory.get_repository("attempt").get_by_id(attempt_id)
    if attempt is None or attempt.student_id != session["user_id"]:
        return "Attempt not found", 404
    if attempt.status == "in_progress":
        return redirect("/attempts/" + str(attempt.id))

    return render_result(attempt)


@grading_bp.route("/regrade/<int:answer_id>", methods=["POST"])
def request_regrade(answer_id):
    if session.get("role") != "student":
        return redirect("/login")

    answer = RepositoryFactory.get_repository("answer").get_by_id(answer_id)
    if answer is None:
        return "Answer not found", 404

    attempt = RepositoryFactory.get_repository("attempt").get_by_id(answer.attempt_id)
    if attempt is None or attempt.student_id != session["user_id"]:
        return "Answer not found", 404
    if attempt.status != "graded":
        return render_result(attempt, error="You can only request a regrade after grading")

    reason = request.form.get("reason", "").strip()
    if reason == "":
        return render_result(attempt, error="Please write a reason for the regrade request")
    if len(reason) > 1000:
        return render_result(attempt, error="The reason is too long (maximum 1000 characters)")

    regrade_repo = RepositoryFactory.get_repository("regrade")
    if regrade_repo.has_pending(answer.id):
        return render_result(attempt, error="You already have a pending request for this question")

    regrade_repo.create(answer.id, reason)
    return render_result(attempt, success="Regrade request sent to the instructor")


def render_regrades(error=None, success=None):
    requests = RepositoryFactory.get_repository("regrade").get_pending_for_instructor(session["user_id"])
    return render_template("grading/regrades.html", requests=requests,
                           error=error, success=success)


@grading_bp.route("/regrades")
def regrades():
    if session.get("role") != "instructor":
        return redirect("/login")
    return render_regrades()


@grading_bp.route("/regrades/<int:request_id>", methods=["POST"])
def resolve_regrade(request_id):
    if session.get("role") != "instructor":
        return redirect("/login")

    regrade_repo = RepositoryFactory.get_repository("regrade")
    details = regrade_repo.get_details(request_id)
    if details is None or details["instructor_id"] != session["user_id"]:
        return "Request not found", 404
    if details["status"] != "pending":
        return render_regrades(error="This request was already resolved")

    decision = request.form.get("decision", "")
    response = request.form.get("response", "").strip()

    notification_repo = RepositoryFactory.get_repository("notification")

    if decision == "reject":
        regrade_repo.resolve(request_id, "rejected", response)
        notification_repo.create(details["student_id"],
                                 "Your regrade request for " + details["quiz_title"] + " was rejected.",
                                 "regrade_resolved")
        return render_regrades(success="Request rejected")

    if decision != "accept":
        return render_regrades(error="Invalid decision")

    new_points = request.form.get("new_points", type=float)
    error = RegradeRequest.check_new_points(new_points, float(details["max_points"]))
    if error:
        return render_regrades(error=error)

    old_points = details["points_earned"]
    is_correct = new_points == float(details["max_points"])

    RepositoryFactory.get_repository("answer").update_points(details["answer_id"], new_points, is_correct)
    RepositoryFactory.get_repository("attempt").recalculate_score(details["attempt_id"])
    regrade_repo.add_audit_log(details["answer_id"], session["user_id"], old_points, new_points)
    regrade_repo.resolve(request_id, "accepted", response)
    notification_repo.create(details["student_id"],
                             "Your regrade request for " + details["quiz_title"] +
                             " was accepted. Your score has been updated.",
                             "regrade_resolved")

    return render_regrades(success="Request accepted and the score was updated")