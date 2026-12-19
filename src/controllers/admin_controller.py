from secrets import token_urlsafe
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


# FR25
def prepare_account_form():
    if "account_token" not in session:
        session["account_token"] = token_urlsafe(32)


def valid_account_form():
    token = session.get("account_token")
    return token and request.form.get("token") == token


def render_accounts(repo, query="", error=None, success=None):
    prepare_account_form()
    accounts = repo.search(query) if query else repo.get_all()
    return render_template(
        "admin/accounts.html", accounts=accounts, query=query,
        error=error, success=success
    )


def account_error(account):
    if account is None:
        return "Account not found."
    if account.id == session["user_id"]:
        return "You cannot change your own account here."
    if account.role not in ("student", "instructor"):
        return "Only student and instructor accounts can be managed."


@admin_bp.route("/accounts")
def accounts():
    if session.get("role") != "admin" or not session.get("user_id"):
        return redirect("/login")

    repo = RepositoryFactory.get_repository("account")
    query = request.args.get("q", "").strip()
    return render_accounts(repo, query)


@admin_bp.route("/accounts/<int:user_id>/edit", methods=["GET", "POST"])
def edit_account(user_id):
    if session.get("role") != "admin" or not session.get("user_id"):
        return redirect("/login")

    repo = RepositoryFactory.get_repository("account")
    account = repo.get_by_id(user_id)
    error = account_error(account)
    if error:
        return render_accounts(repo, error=error)

    if request.method == "GET":
        prepare_account_form()
        return render_template("admin/edit_account.html", account=account)

    if not valid_account_form():
        return "Invalid form. Reload the accounts page.", 400

    name = request.form.get("name", "").strip()
    role = request.form.get("role", "")
    if not name or len(name) > 100:
        error = "Name must be between 1 and 100 characters."
    elif role not in ("student", "instructor"):
        error = "Select a student or instructor role."

    if error:
        return render_template("admin/edit_account.html", account=account, error=error)

    repo.update(user_id, name, role)
    return render_accounts(repo, success="Account updated successfully.")


@admin_bp.route("/accounts/<int:user_id>/<action>", methods=["POST"])
def change_account_status(user_id, action):
    if session.get("role") != "admin" or not session.get("user_id"):
        return redirect("/login")

    if not valid_account_form():
        return "Invalid form. Reload the accounts page.", 400

    repo = RepositoryFactory.get_repository("account")
    account = repo.get_by_id(user_id)
    error = account_error(account)
    if error:
        return render_accounts(repo, error=error)

    if action == "suspend":
        repo.set_active(user_id, False)
        return render_accounts(repo, success="Account suspended.")
    if action == "reactivate":
        repo.set_active(user_id, True)
        return render_accounts(repo, success="Account reactivated.")
    if action != "delete":
        return render_accounts(repo, error="Invalid account action.")

    linked = "This account has linked records. Suspend the account instead of deleting it."
    if repo.has_related_data(user_id):
        return render_accounts(repo, error=linked)

    try:
        repo.delete(user_id)
    except IntegrityError as error:
        # A record may have been added after the check.
        if error.errno == 1451:
            return render_accounts(repo, error=linked)
        raise

    return render_accounts(repo, success="Account deleted.")
