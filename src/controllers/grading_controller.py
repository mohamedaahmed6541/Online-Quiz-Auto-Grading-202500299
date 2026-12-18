from flask import Blueprint, render_template, redirect, session
from repositories.repository_factory import RepositoryFactory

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

            if types[answer.question_id] == "multi_select":
                earned = answer.partial_credit(correct_ids, points[answer.question_id])
            else:
                earned = answer.auto_grade(correct_ids, points[answer.question_id])
        answer_repo.save_grade(answer.id, answer.is_correct, earned)
        score = score + earned

    attempt_repo.update_score_and_status(attempt_id, score, "graded")
    return score


@grading_bp.route("/result/<int:attempt_id>")
def result(attempt_id):
    if session.get("role") != "student":
        return redirect("/login")

    attempt_repo = RepositoryFactory.get_repository("attempt")
    attempt = attempt_repo.get_by_id(attempt_id)
    if attempt is None or attempt.student_id != session["user_id"]:
        return "Attempt not found", 404
    if attempt.status == "in_progress":
        return redirect("/attempts/" + str(attempt.id))

    quiz = RepositoryFactory.get_repository("quiz").get_by_id(attempt.quiz_id)

    total = 0
    for question in attempt_repo.get_questions(attempt.id):
        total = total + question.points

    return render_template("student/result.html", attempt=attempt, quiz=quiz, total=total)