import csv
from datetime import datetime
from io import StringIO
from statistics import mean, median

from flask import Blueprint, Response, redirect, render_template, session
from repositories.repository_factory import RepositoryFactory


analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")
PASS_PERCENT = 50


def best_results(rows):
    best = {}
    for row in rows:
        if row["total_points"] <= 0:
            continue
        result = dict(row)
        result["percent"] = float(row["score"] * 100 / row["total_points"])
        previous = best.get(row["student_id"])
        if previous is None or (
            result["percent"], result["attempt_number"]
        ) > (previous["percent"], previous["attempt_number"]):
            best[row["student_id"]] = result
    return sorted(best.values(), key=lambda r: (r["name"].lower(), r["student_id"]))


def summarize(results):
    scores = [r["percent"] for r in results]
    stats = None
    if scores:
        stats = {
            "average": mean(scores),
            "median": median(scores),
            "highest": max(scores),
            "lowest": min(scores),
            "pass_rate": 100 * sum(s >= PASS_PERCENT for s in scores) / len(scores)
        }

    distribution = []
    for lower, upper in [(0, 50), (50, 60), (60, 70), (70, 80), (80, 90), (90, 101)]:
        count = sum(lower <= s < upper for s in scores)
        label = f"{lower}-{upper - 1}%"
        distribution.append({
            "label": label,
            "count": count,
            "width": 100 * count / len(scores) if scores else 0
        })
    return stats, distribution


def analyze_questions(results, rows):
    ranked = sorted(results, key=lambda r: (r["percent"], r["attempt_id"]))
    ids = {r["attempt_id"] for r in ranked}
    # Compare lower and upper thirds only when there are enough students.
    size = len(ranked) // 3
    low = {r["attempt_id"] for r in ranked[:size]}
    high = {r["attempt_id"] for r in ranked[-size:]} if size else set()
    questions = {}
    for row in rows:
        if row["attempt_id"] not in ids:
            continue
        question = questions.setdefault(row["question_id"], {
            "text": row["text"], "all": [], "low": [], "high": []
        })
        correct = int(bool(row["is_correct"]))
        question["all"].append(correct)
        if row["attempt_id"] in low:
            question["low"].append(correct)
        elif row["attempt_id"] in high:
            question["high"].append(correct)

    analysis = []
    for question in questions.values():
        difficulty = mean(question["all"])
        discrimination = None
        if question["low"] and question["high"] and size >= 2:
            discrimination = mean(question["high"]) - mean(question["low"])
        flags = []
        if difficulty < 0.2:
            flags.append("Very hard")
        if difficulty > 0.9:
            flags.append("Very easy")
        if discrimination is not None and discrimination < 0.2:
            flags.append("Low discrimination")
        analysis.append({
            "text": question["text"], "difficulty": difficulty,
            "discrimination": discrimination, "flags": ", ".join(flags)
        })
    return analysis


def ready(quiz):
    return quiz.is_published and quiz.end_time <= datetime.now()


@analytics_bp.route("/<int:quiz_id>")
def results(quiz_id):
    if session.get("role") != "instructor":
        return redirect("/login")

    repo = RepositoryFactory.get_repository("analytics")
    quiz = repo.get_quiz(quiz_id, session["user_id"])
    if not quiz:
        return "Quiz not found", 404
    if not ready(quiz):
        return render_template("instructor/analytics.html", quiz=quiz,
                               error="Results are available after a published quiz closes.")

    rows = best_results(repo.get_results(quiz.id))
    stats, distribution = summarize(rows)
    questions = analyze_questions(rows, repo.get_question_results(quiz.id))
    return render_template(
        "instructor/analytics.html", quiz=quiz, rows=rows, stats=stats,
        distribution=distribution, questions=questions, pass_percent=PASS_PERCENT
    )


def safe_cell(value):
    # Prevent user-supplied names or emails from becoming spreadsheet formulas.
    if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


@analytics_bp.route("/<int:quiz_id>/csv")
def export_csv(quiz_id):
    if session.get("role") != "instructor":
        return redirect("/login")

    repo = RepositoryFactory.get_repository("analytics")
    quiz = repo.get_quiz(quiz_id, session["user_id"])
    if not quiz:
        return "Quiz not found", 404
    if not ready(quiz):
        return "Results are available after a published quiz closes.", 403

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Student ID", "Name", "Email", "Attempt", "Score",
                     "Total points", "Percent", "Submitted at"])
    for row in best_results(repo.get_results(quiz.id)):
        writer.writerow([
            row["student_id"], safe_cell(row["name"]), safe_cell(row["email"]),
            row["attempt_number"], row["score"], row["total_points"],
            f'{row["percent"]:.2f}', row["submit_time"] or ""
        ])

    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=quiz-{quiz.id}-results.csv",
                             "Cache-Control": "no-store"})
