from datetime import datetime
from flask import Blueprint, render_template, request, session, redirect
from repositories.repository_factory import RepositoryFactory

quiz_bp = Blueprint("quizzes", __name__, url_prefix="/quizzes")


def render_dashboard(error=None, success=None):
    course_repo = RepositoryFactory.get_repository("course")
    quiz_repo = RepositoryFactory.get_repository("quiz")

    courses = [
        c for c in course_repo.get_all()
        if c.instructor_id == session["user_id"]
    ]

    quizzes = []

    for course in courses:
        quizzes.extend(quiz_repo.list_for_course(course.id))

    return render_template(
        "instructor/dashboard.html",
        courses=courses,
        quizzes=quizzes,
        error=error,
        success=success
    )


def get_owned_quiz(quiz_id):
    quiz_repo = RepositoryFactory.get_repository("quiz")
    course_repo = RepositoryFactory.get_repository("course")

    quiz = quiz_repo.get_by_id(quiz_id)

    if not quiz:
        return None

    course = course_repo.get_by_id(quiz.course_id)

    if not course or course.instructor_id != session["user_id"]:
        return None

    return quiz


def render_builder(quiz, error=None, success=None):
    quiz_repo = RepositoryFactory.get_repository("quiz")
    question_repo = RepositoryFactory.get_repository("question")

    selected = quiz_repo.list_linked_questions(quiz.id)
    selected_ids = [q.id for q in selected]

    available = [
        q for q in question_repo.get_by_course(quiz.course_id)
        if q.id not in selected_ids
    ]

    return render_template(
        "quizzes/builder.html",
        quiz=quiz,
        selected=selected,
        available=available,
        error=error,
        success=success
    )


@quiz_bp.route("/dashboard")
def dashboard():
    if session.get("role") != "instructor":
        return redirect("/login")

    return render_dashboard()


# FR7
@quiz_bp.route("/create", methods=["POST"])
def create_quiz():
    if session.get("role") != "instructor":
        return redirect("/login")

    course_id = request.form.get("course_id", type=int)
    title = request.form.get("title", "").strip()
    duration = request.form.get("duration_minutes", type=int)
    max_attempts = request.form.get("max_attempts", type=int)

    course_repo = RepositoryFactory.get_repository("course")
    course = course_repo.get_by_id(course_id)

    if not course or course.instructor_id != session["user_id"]:
        return render_dashboard(error="Invalid course.")

    if not title or len(title) > 150:
        return render_dashboard(error="Valid quiz title is required.")

    if duration is None or duration <= 0:
        return render_dashboard(
            error="Duration must be greater than zero."
        )

    if max_attempts is None or max_attempts < 1:
        return render_dashboard(
            error="Maximum attempts must be at least one."
        )

    try:
        start_time = datetime.strptime(
            request.form.get("start_time", ""),
            "%Y-%m-%dT%H:%M"
        )

        end_time = datetime.strptime(
            request.form.get("end_time", ""),
            "%Y-%m-%dT%H:%M"
        )

    except ValueError:
        return render_dashboard(error="Invalid date or time.")

    if end_time <= start_time:
        return render_dashboard(
            error="End time must be later than start time."
        )

    shuffle = request.form.get("shuffle") == "on"
    show_answers = request.form.get("show_answers") == "on"

    repo = RepositoryFactory.get_repository("quiz")

    quiz_id = repo.create_draft(
        course_id, title, duration, start_time, end_time,
        max_attempts, shuffle, show_answers
    )

    return redirect(f"/quizzes/{quiz_id}/builder")


@quiz_bp.route("/<int:quiz_id>/builder")
def builder(quiz_id):
    if session.get("role") != "instructor":
        return redirect("/login")

    quiz = get_owned_quiz(quiz_id)

    if not quiz:
        return redirect("/quizzes/dashboard")

    return render_builder(quiz)


# FR8
@quiz_bp.route("/<int:quiz_id>/add", methods=["POST"])
def add_question(quiz_id):
    if session.get("role") != "instructor":
        return redirect("/login")

    quiz = get_owned_quiz(quiz_id)

    if not quiz:
        return redirect("/quizzes/dashboard")

    if quiz.is_published:
        return render_builder(
            quiz, error="Published quizzes cannot be edited."
        )

    question_id = request.form.get("question_id", type=int)

    question_repo = RepositoryFactory.get_repository("question")
    quiz_repo = RepositoryFactory.get_repository("quiz")

    question = question_repo.get_by_id(question_id)

    if not question or question.course_id != quiz.course_id:
        return render_builder(
            quiz, error="Question must belong to the quiz course."
        )

    selected = quiz_repo.list_linked_questions(quiz.id)

    if question_id in [q.id for q in selected]:
        return render_builder(
            quiz, error="Question already added."
        )

    quiz_repo.add_bank_question(quiz.id, question_id)

    return render_builder(
        quiz, success="Question added successfully."
    )


# FR9
@quiz_bp.route("/<int:quiz_id>/random", methods=["POST"])
def add_random_questions(quiz_id):
    if session.get("role") != "instructor":
        return redirect("/login")

    quiz = get_owned_quiz(quiz_id)

    if not quiz:
        return redirect("/quizzes/dashboard")

    if quiz.is_published:
        return render_builder(
            quiz, error="Published quizzes cannot be edited."
        )

    count = request.form.get("count", type=int)
    topic = request.form.get("topic", "").strip()

    if count is None or count <= 0:
        return render_builder(
            quiz, error="Question count must be greater than zero."
        )

    repo = RepositoryFactory.get_repository("quiz")

    questions = repo.random_bank_questions(
        quiz.id, quiz.course_id, count, topic
    )

    if len(questions) < count:
        return render_builder(
            quiz, error="Not enough available questions."
        )

    for question in questions:
        repo.add_bank_question(quiz.id, question.id)

    return render_builder(
        quiz,
        success=f"{count} random questions added successfully."
    )


# FR10
@quiz_bp.route("/<int:quiz_id>/publish", methods=["POST"])
def publish_quiz(quiz_id):
    if session.get("role") != "instructor":
        return redirect("/login")

    quiz = get_owned_quiz(quiz_id)

    if not quiz:
        return redirect("/quizzes/dashboard")

    repo = RepositoryFactory.get_repository("quiz")

    if not repo.list_linked_questions(quiz.id):
        return render_builder(
            quiz, error="Cannot publish an empty quiz."
        )

    if not quiz.is_published:
        published = repo.publish_draft(quiz.id)
        if published:
            alerts = RepositoryFactory.get_repository("notification")
            alerts.create_for_course(
                quiz.course_id,
                f"New quiz published: {quiz.title}",
                "quiz_published"
            )

    quiz.is_published = True

    return render_builder(
        quiz, success="Quiz published successfully."
    )
