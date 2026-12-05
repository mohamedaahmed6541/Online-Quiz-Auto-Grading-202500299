from datetime import datetime
from flask import Blueprint, request, jsonify, session
from mysql.connector import IntegrityError

from controllers.admin_controller import can_manage_course
from repositories.repository_factory import RepositoryFactory

quiz_bp = Blueprint("quizzes", __name__, url_prefix="/quizzes")


def can_manage_quiz(quiz):
    course_repo = RepositoryFactory.get_repository("course")
    course = course_repo.get_by_id(quiz.course_id)

    return course is not None and can_manage_course(course)


@quiz_bp.route("/course/<int:course_id>", methods=["GET"])
def get_quizzes(course_id):
    if session.get("role") not in ("admin", "instructor"):
        return jsonify({"error": "Access denied"}), 403

    course_repo = RepositoryFactory.get_repository("course")
    course = course_repo.get_by_id(course_id)

    if not course:
        return jsonify({"error": "Course not found"}), 404

    if not can_manage_course(course):
        return jsonify({"error": "Access denied"}), 403

    repo = RepositoryFactory.get_repository("quiz")
    quizzes = repo.get_by_course(course_id)

    return jsonify([quiz.to_dict() for quiz in quizzes])


@quiz_bp.route("/", methods=["POST"])
def create_quiz():
    if session.get("role") not in ("admin", "instructor"):
        return jsonify({"error": "Access denied"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    course_id = data.get("course_id")
    title = data.get("title")
    duration = data.get("duration_minutes")
    max_attempts = data.get("max_attempts", 1)
    shuffle = data.get("shuffle", True)
    show_answers = data.get("show_answers", True)

    if (
        type(course_id) is not int
        or not isinstance(title, str)
        or not title.strip()
        or len(title) > 150
        or type(duration) is not int
        or duration <= 0
        or type(max_attempts) is not int
        or max_attempts <= 0
        or type(shuffle) is not bool
        or type(show_answers) is not bool
    ):
        return jsonify({"error": "Invalid quiz data"}), 400

    try:
        start_time = datetime.fromisoformat(data["start_time"])
        end_time = datetime.fromisoformat(data["end_time"])

        if start_time.tzinfo or end_time.tzinfo:
            raise ValueError

    except (ValueError, TypeError, KeyError):
        return jsonify({"error": "Invalid date format"}), 400

    if end_time <= start_time:
        return jsonify({
            "error": "End time must be after start time"
        }), 400

    course_repo = RepositoryFactory.get_repository("course")
    course = course_repo.get_by_id(course_id)

    if not course:
        return jsonify({"error": "Course not found"}), 404

    if not can_manage_course(course):
        return jsonify({"error": "Access denied"}), 403

    repo = RepositoryFactory.get_repository("quiz")

    quiz_id = repo.create(
        course_id=course_id,
        title=title,
        duration_minutes=duration,
        start_time=start_time,
        end_time=end_time,
        max_attempts=max_attempts,
        shuffle=shuffle,
        show_answers=show_answers
    )

    return jsonify({
        "message": "Quiz created successfully",
        "quiz_id": quiz_id
    }), 201


@quiz_bp.route("/<int:quiz_id>/questions", methods=["POST"])
def add_question(quiz_id):
    if session.get("role") not in ("admin", "instructor"):
        return jsonify({"error": "Access denied"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    question_id = data.get("question_id")
    position = data.get("position")

    if (
        type(question_id) is not int
        or type(position) is not int
        or position <= 0
    ):
        return jsonify({"error": "Invalid question data"}), 400

    quiz_repo = RepositoryFactory.get_repository("quiz")
    question_repo = RepositoryFactory.get_repository("question")

    quiz = quiz_repo.get_by_id(quiz_id)
    question = question_repo.get_by_id(question_id)

    if not quiz or not question:
        return jsonify({"error": "Quiz or question not found"}), 404

    if not can_manage_quiz(quiz):
        return jsonify({"error": "Access denied"}), 403

    if quiz.is_published:
        return jsonify({"error": "Quiz is already published"}), 409

    if quiz.course_id != question.course_id:
        return jsonify({
            "error": "Question belongs to a different course"
        }), 400

    try:
        quiz_repo.add_question(
            quiz_id,
            question_id,
            position
        )
    except IntegrityError:
        return jsonify({"error": "Question already added"}), 409

    return jsonify({
        "message": "Question added successfully"
    }), 201


@quiz_bp.route("/<int:quiz_id>/publish", methods=["POST"])
def publish_quiz(quiz_id):
    if session.get("role") not in ("admin", "instructor"):
        return jsonify({"error": "Access denied"}), 403

    repo = RepositoryFactory.get_repository("quiz")
    quiz = repo.get_by_id(quiz_id)

    if not quiz:
        return jsonify({"error": "Quiz not found"}), 404

    if not can_manage_quiz(quiz):
        return jsonify({"error": "Access denied"}), 403

    questions = repo.get_questions(quiz_id)

    if not questions:
        return jsonify({
            "error": "Cannot publish an empty quiz"
        }), 400

    repo.publish(quiz_id)

    return jsonify({
        "message": "Quiz published successfully"
    })


@quiz_bp.route("/<int:quiz_id>", methods=["DELETE"])
def delete_quiz(quiz_id):
    if session.get("role") not in ("admin", "instructor"):
        return jsonify({"error": "Access denied"}), 403

    repo = RepositoryFactory.get_repository("quiz")
    quiz = repo.get_by_id(quiz_id)

    if not quiz:
        return jsonify({"error": "Quiz not found"}), 404

    if not can_manage_quiz(quiz):
        return jsonify({"error": "Access denied"}), 403

    if quiz.is_published:
        return jsonify({"error": "Cannot delete published quiz"}), 409

    try:
        repo.delete(quiz_id)
    except IntegrityError:
        return jsonify({"error": "Quiz has related records"}), 409

    return jsonify({
        "message": "Quiz deleted successfully"
    })