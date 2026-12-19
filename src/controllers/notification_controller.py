from flask import Blueprint, redirect, render_template, request, session
from repositories.repository_factory import RepositoryFactory


notification_bp = Blueprint(
    "notifications", __name__, url_prefix="/notifications"
)


@notification_bp.route("/")
def list_notifications():
    if session.get("role") not in ("student", "instructor", "admin"):
        return redirect("/login")

    user_id = session.get("user_id")
    if user_id is None:
        return redirect("/login")

    repo = RepositoryFactory.get_repository("notification")

    if request.method == "GET":
        repo.mark_all_read(user_id)

    return render_template(
        "notifications/list.html",
        notifications=repo.get_for_user(user_id)
    )
