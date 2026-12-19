from secrets import token_urlsafe

from flask import Blueprint, redirect, render_template, request, session
from repositories.repository_factory import RepositoryFactory


accommodation_bp = Blueprint(
    "accommodations", __name__, url_prefix="/accommodations"
)


def read_extra(field):
    value = request.form.get(field, "")
    if not value.isascii() or not value.isdigit() or len(value) > 10:
        return None
    number = int(value)
    if number > 2147483647:
        return None
    return number


@accommodation_bp.route("/", methods=["GET", "POST"])
def manage():
    if session.get("role") != "instructor":
        return redirect("/login")

    if request.method == "POST":
        token = session.get("accommodation_token")
        if not token or request.form.get("token") != token:
            return "Please reopen the accommodations page.", 403
        data = request.form
    else:
        data = request.args
        if "accommodation_token" not in session:
            session["accommodation_token"] = token_urlsafe(32)

    repo = RepositoryFactory.get_repository("accommodation")
    quizzes = {q.id: q for q in repo.get_instructor_quizzes(session["user_id"])}
    quiz = quizzes.get(data.get("quiz_id", type=int))
    students = {}
    settings = {}
    error = None
    success = None
    student_id = data.get("student_id", type=int)

    if quiz is None:
        if "quiz_id" in data or request.method == "POST":
            error = "Please select one of your quizzes."
    else:
        students = {s.id: s for s in repo.get_students(quiz.course_id)}
        if student_id not in students:
            if "student_id" in data or request.method == "POST":
                error = "Please select an enrolled student."
        elif request.method == "POST":
            minutes = read_extra("extra_minutes")
            attempts = read_extra("extra_attempts")
            if minutes is None or attempts is None:
                error = "Enter whole numbers from 0 to 2147483647."
            else:
                repo.upsert(quiz.id, student_id, minutes, attempts)
                success = "Accommodation saved successfully."

        settings = {a.student_id: a for a in repo.get_for_quiz(quiz.id)}

    return render_template(
        "instructor/accommodations.html",
        quizzes=quizzes.values(), quiz=quiz, students=students,
        student=students.get(student_id), settings=settings,
        error=error, success=success
    )
