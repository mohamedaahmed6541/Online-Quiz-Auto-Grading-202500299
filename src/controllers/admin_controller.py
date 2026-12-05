from flask import Blueprint, render_template, request, session, redirect
from mysql.connector import IntegrityError
from repositories.repository_factory import RepositoryFactory


admin_bp = Blueprint(
    "admin", __name__, url_prefix="/admin"
)


def render_dashboard(repo, error=None, success=None):
    courses = repo.get_all()
    instructors = repo.get_instructors()

    instructor_names = {}

    for instructor in instructors:
        instructor_names[instructor.id] = instructor.name

    return render_template(
        "admin/dashboard.html",
        courses=courses,
        instructors=instructors,
        instructor_names=instructor_names,
        error=error,
        success=success
    )


@admin_bp.route("/dashboard")
def dashboard():
    if session.get("role") != "admin":
        return redirect("/login")

    repo = RepositoryFactory.get_repository("course")

    return render_dashboard(repo)


@admin_bp.route("/courses/create", methods=["POST"])
def create_course():
    if session.get("role") != "admin":
        return redirect("/login")

    repo = RepositoryFactory.get_repository("course")

    title = request.form.get("title", "").strip()
    code = request.form.get("code", "").strip().upper()
    instructor_id = request.form.get("instructor_id", "")

    if not title:
        return render_dashboard(
            repo,
            error="Course title is required."
        )

    if not code:
        return render_dashboard(
            repo,
            error="Course code is required."
        )

    if len(title) > 150:
        return render_dashboard(
            repo,
            error="Course title is too long."
        )

    if len(code) > 20:
        return render_dashboard(
            repo,
            error="Course code is too long."
        )

    try:
        instructor_id = int(instructor_id)

    except ValueError:
        return render_dashboard(
            repo,
            error="Please select an instructor."
        )

    instructors = repo.get_instructors()

    valid_instructor = False

    for instructor in instructors:
        if instructor.id == instructor_id:
            valid_instructor = True
            break

    if not valid_instructor:
        return render_dashboard(
            repo,
            error="Invalid instructor."
        )

    courses = repo.get_all()

    for course in courses:
        if course.code.upper() == code:
            return render_dashboard(
                repo,
                error="Course code already exists."
            )

    try:
        repo.create(title, code, instructor_id)

    except IntegrityError as error:
        if error.errno == 1062:
            return render_dashboard(
                repo,
                error="Course code already exists."
            )
        raise

    return render_dashboard(
        repo,
        success="Course created successfully."
    )