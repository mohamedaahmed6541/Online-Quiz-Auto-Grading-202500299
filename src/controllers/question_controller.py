from flask import Blueprint, request, jsonify, session
from mysql.connector import IntegrityError
from math import isfinite

from controllers.admin_controller import can_manage_course
from repositories.repository_factory import RepositoryFactory

question_bp = Blueprint(
    "questions", __name__, url_prefix="/questions"
)


@question_bp.route("/course/<int:course_id>", methods=["GET"])
def get_questions(course_id):
    if session.get("role") not in ("admin", "instructor"):
        return jsonify({"error": "Access denied"}), 403

    course_repo = RepositoryFactory.get_repository("course")
    course = course_repo.get_by_id(course_id)

    if not course:
        return jsonify({"error": "Course not found"}), 404

    if not can_manage_course(course):
        return jsonify({"error": "Access denied"}), 403

    repo = RepositoryFactory.get_repository("question")
    questions = repo.get_by_course(course_id)

    result = []

    for question in questions:
        item = question.to_dict()

        item["options"] = [
            option.to_dict(include_correct=True)
            for option in repo.get_options(question.id)
        ]

        result.append(item)

    return jsonify(result)


@question_bp.route("/", methods=["POST"])
def create_question():
    if session.get("role") not in ("admin", "instructor"):
        return jsonify({"error": "Access denied"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    course_id = data.get("course_id")
    text = data.get("text")
    question_type = data.get("type")
    difficulty = data.get("difficulty", "easy")
    options = data.get("options", [])
    points = data.get("points", 1)

    if (
        type(course_id) is not int
        or not isinstance(text, str)
        or not text.strip()
    ):
        return jsonify({"error": "Missing or invalid fields"}), 400

    if question_type not in ("mcq", "true_false", "multi_select"):
        return jsonify({"error": "Invalid question type"}), 400

    if difficulty not in ("easy", "medium", "hard"):
        return jsonify({"error": "Invalid difficulty"}), 400

    if (
        type(points) not in (int, float)
        or not isfinite(points)
        or not 0 < points <= 999.99
    ):
        return jsonify({"error": "Invalid points"}), 400

    if not isinstance(options, list) or len(options) < 2:
        return jsonify({"error": "At least two options required"}), 400

    for option in options:
        if (
            not isinstance(option, dict)
            or not isinstance(option.get("text"), str)
            or not option["text"].strip()
            or type(option.get("is_correct")) is not bool
        ):
            return jsonify({"error": "Invalid option data"}), 400

    correct_count = sum(
        option["is_correct"] for option in options
    )

    if question_type in ("mcq", "true_false"):
        if correct_count != 1:
            return jsonify({
                "error": "Exactly one correct answer is required"
            }), 400

    if question_type == "true_false":
        labels = {option["text"].strip().lower() for option in options}

        if len(options) != 2 or labels != {"true", "false"}:
            return jsonify({
                "error": "True/False questions require True and False"
            }), 400

    if question_type == "multi_select" and correct_count < 2:
        return jsonify({
            "error": "At least two correct answers are required"
        }), 400

    course_repo = RepositoryFactory.get_repository("course")
    course = course_repo.get_by_id(course_id)

    if not course:
        return jsonify({"error": "Course not found"}), 404

    if not can_manage_course(course):
        return jsonify({"error": "Access denied"}), 403

    topic = data.get("topic")
    explanation = data.get("explanation")

    if topic is not None and (
        not isinstance(topic, str) or len(topic) > 80
    ):
        return jsonify({"error": "Invalid topic"}), 400

    if explanation is not None and not isinstance(explanation, str):
        return jsonify({"error": "Invalid explanation"}), 400

    repo = RepositoryFactory.get_repository("question")

    question_id = repo.create(
        course_id=course_id,
        text=text,
        type=question_type,
        difficulty=difficulty,
        topic=topic,
        points=points,
        explanation=explanation,
        options=options
    )

    return jsonify({
        "message": "Question created successfully",
        "question_id": question_id
    }), 201


@question_bp.route("/<int:question_id>", methods=["DELETE"])
def delete_question(question_id):
    if session.get("role") not in ("admin", "instructor"):
        return jsonify({"error": "Access denied"}), 403

    repo = RepositoryFactory.get_repository("question")
    question = repo.get_by_id(question_id)

    if not question:
        return jsonify({"error": "Question not found"}), 404

    course_repo = RepositoryFactory.get_repository("course")
    course = course_repo.get_by_id(question.course_id)

    if not course or not can_manage_course(course):
        return jsonify({"error": "Access denied"}), 403

    try:
        repo.delete(question_id)
    except IntegrityError:
        return jsonify({"error": "Question is being used"}), 409

    return jsonify({
        "message": "Question deleted successfully"
    })