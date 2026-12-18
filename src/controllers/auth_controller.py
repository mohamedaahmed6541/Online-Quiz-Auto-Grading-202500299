from flask import Blueprint, render_template, request, redirect, session
from core.password_hasher import PasswordHasher
from repositories.repository_factory import RepositoryFactory

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("auth/register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    role = request.form.get("role", "")

    error = None
    if name == "" or email == "" or password == "":
        error = "All fields are required"
    elif "@" not in email or "." not in email:
        error = "Invalid email format"
    elif len(password) < 6:
        error = "Password must be at least 6 characters"
    elif role not in ("student", "instructor"):
        error = "Invalid role"

    repo = RepositoryFactory.get_repository("user")
    if error is None and repo.get_by_email(email):
        error = "This email is already registered"

    if error:
        return render_template("auth/register.html", error=error, name=name, email=email)

    repo.create(name, email, PasswordHasher().hash_password(password), role)
    return render_template("auth/login.html", success="Account created. Please log in.")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("auth/login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    repo = RepositoryFactory.get_repository("user")
    user = repo.get_by_email(email)

    if user is None or not user.authenticate(password):
        return render_template("auth/login.html", error="Invalid email or password", email=email)
    
    if not user.is_active:
        return render_template("auth/login.html", error="This account is suspended. Please contact the admin.", email=email)
    
    session["user_id"] = user.id
    session["name"] = user.name
    session["role"] = user.role
    return redirect("/dashboard")


@auth_bp.route("/dashboard")
def dashboard():
    role = session.get("role")
    if role == "student":
        return redirect("/enrollment/")
    elif role == "instructor":
        return redirect("/quizzes/dashboard")
    elif role == "admin":
        return redirect("/admin/dashboard")
    else:
        return redirect("/login")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect("/login")