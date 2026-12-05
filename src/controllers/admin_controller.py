from flask import Blueprint, request, jsonify, session
from mysql.connector import IntegrityError
from repositories.repository_factory import RepositoryFactory

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def is_admin():
    return (
        session.get("user_id") is not None
        and session.get("role") == "admin"
    )


def can_manage_course(course):
    if session.get("user_id") is None:
        return False

    if session.get("role") == "admin":
        return True

    return (
        session.get("role") == "instructor"
        and session.get("user_id") == course.instructor_id
    )


@admin_bp.route("/courses", methods=["GET"])
def get_courses():
    if not is_admin():
        return jsonify({"error": "Access denied"}), 403

    repo = RepositoryFactory.get_repository("course")
    courses = repo.get_all()

    return jsonify([course.to_dict() for course in courses])


@admin_bp.route("/courses", methods=["POST"])
def create_course():
    if not is_admin():
        return jsonify({"error": "Access denied"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    title = data.get("title")
    code = data.get("code")
    instructor_id = data.get("instructor_id")

    if (
        not isinstance(title, str)
        or not title.strip()
        or len(title) > 150
        or not isinstance(code, str)
        or not code.strip()
        or len(code) > 20
        or type(instructor_id) is not int
    ):
        return jsonify({"error": "Invalid course data"}), 400

    user_repo = RepositoryFactory.get_repository("user")
    instructor = user_repo.get_by_id(instructor_id)

    if not instructor or instructor.role != "instructor":
        return jsonify({"error": "Invalid instructor"}), 400

    repo = RepositoryFactory.get_repository("course")

    try:
        course_id = repo.create(
            title.strip(),
            code.strip().upper(),
            instructor_id
        )
    except IntegrityError:
        return jsonify({"error": "Course already exists or invalid data"}), 409

    return jsonify({
        "message": "Course created successfully",
        "course_id": course_id
    }), 201


@admin_bp.route("/courses/<int:course_id>", methods=["DELETE"])
def delete_course(course_id):
    if not is_admin():
        return jsonify({"error": "Access denied"}), 403

    repo = RepositoryFactory.get_repository("course")

    try:
        deleted = repo.delete(course_id)
    except IntegrityError:
        return jsonify({"error": "Course has related records"}), 409

    if not deleted:
        return jsonify({"error": "Course not found"}), 404

    return jsonify({"message": "Course deleted successfully"})