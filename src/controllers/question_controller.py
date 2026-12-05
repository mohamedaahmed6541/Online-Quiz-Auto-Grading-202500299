from flask import Blueprint, render_template, request, session, redirect
from math import isfinite
from repositories.repository_factory import RepositoryFactory


question_bp = Blueprint(
    "questions", __name__, url_prefix="/questions"
)


@question_bp.route("/", methods=["GET"])
def dashboard():
    if session.get("role") != "instructor":
        return redirect("/login")

    repo = RepositoryFactory.get_repository("course")

    courses = [
        course for course in repo.get_all()
        if course.instructor_id == session["user_id"]
    ]

    return render_template(
        "questions/courses.html",
        courses=courses
    )


def render_bank(course, error=None, success=None):
    repo = RepositoryFactory.get_repository("question")

    questions = repo.get_by_course(course.id)

    options = {}

    for question in questions:
        options[question.id] = repo.get_options(question.id)

    return render_template(
        "questions/bank.html",
        course=course,
        questions=questions,
        options=options,
        error=error,
        success=success
    )


@question_bp.route("/course/<int:course_id>")
def get_questions(course_id):
    if session.get("role") != "instructor":
        return redirect("/login")

    course_repo = RepositoryFactory.get_repository("course")
    course = course_repo.get_by_id(course_id)

    if not course or course.instructor_id != session["user_id"]:
        return redirect("/questions/")

    return render_bank(course)


@question_bp.route("/", methods=["POST"])
def create_question():
    if session.get("role") != "instructor":
        return redirect("/login")

    course_id = request.form.get("course_id", type=int)

    course_repo = RepositoryFactory.get_repository("course")
    course = course_repo.get_by_id(course_id)

    if not course or course.instructor_id != session["user_id"]:
        return redirect("/questions/")

    text = request.form.get("text", "").strip()
    question_type = request.form.get("type", "")
    difficulty = request.form.get("difficulty", "easy")
    topic = request.form.get("topic", "").strip()
    explanation = request.form.get("explanation", "").strip()

    if not text:
        return render_bank(
            course, error="Question text is required."
        )

    if question_type not in ("mcq", "true_false", "multi_select"):
        return render_bank(
            course, error="Invalid question type."
        )

    if difficulty not in ("easy", "medium", "hard"):
        return render_bank(
            course, error="Invalid difficulty."
        )

    if len(topic) > 80:
        return render_bank(
            course, error="Topic is too long."
        )

    try:
        points = float(request.form.get("points", ""))

        if not isfinite(points) or not 0.01 <= points <= 999.99:
            raise ValueError

    except ValueError:
        return render_bank(
            course, error="Points must be greater than zero."
        )

    options = []

    if question_type == "true_false":
        correct = request.form.get("true_false_correct")

        if correct not in ("True", "False"):
            return render_bank(
                course, error="Select the correct answer."
            )

        options = [
            {"text": "True", "is_correct": correct == "True"},
            {"text": "False", "is_correct": correct == "False"}
        ]

    else:
        option_texts = request.form.getlist("option_text")
        correct_options = request.form.getlist("correct_options")

        for index, option_text in enumerate(option_texts, start=1):
            option_text = option_text.strip()

            if option_text:
                options.append({
                    "text": option_text,
                    "is_correct": str(index) in correct_options
                })

    if len(options) < 2:
        return render_bank(
            course, error="At least two options are required."
        )

    correct_count = sum(
        option["is_correct"] for option in options
    )

    if question_type in ("mcq", "true_false") and correct_count != 1:
        return render_bank(
            course, error="Exactly one correct answer is required."
        )

    if question_type == "multi_select" and correct_count < 1:
        return render_bank(
            course, error="At least one correct answer is required."
        )

    repo = RepositoryFactory.get_repository("question")

    repo.create(
        course_id, text, question_type, difficulty,
        topic, points, explanation, options
    )

    return render_bank(
        course, success="Question added successfully."
    )
