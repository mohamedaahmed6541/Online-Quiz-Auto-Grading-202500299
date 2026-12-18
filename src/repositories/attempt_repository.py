import json
from repositories.base_repository import BaseRepository
from models.attempt import Attempt, TabSwitchEvent
from models.quiz import Quiz
from models.question import Question, Option


class AttemptRepository(BaseRepository):
    def get_by_id(self, id):
        row = self.fetch_one("SELECT * FROM attempts WHERE id=%s", (id,))
        return Attempt(**row) if row else None

    def get_available_quizzes(self, student_id):
        rows = self.fetch_all(
            "SELECT quizzes.* FROM quizzes "
            "JOIN enrollments ON enrollments.course_id = quizzes.course_id "
            "WHERE enrollments.student_id=%s AND quizzes.is_published=TRUE "
            "ORDER BY quizzes.start_time",
            (student_id,)
        )
        return [Quiz(**row) for row in rows]

    def count_attempts(self, quiz_id, student_id):
        return self.fetch_one(
            "SELECT COUNT(*) AS total FROM attempts WHERE quiz_id=%s AND student_id=%s",
            (quiz_id, student_id)
        )["total"]

    def get_in_progress(self, quiz_id, student_id):
        row = self.fetch_one(
            "SELECT * FROM attempts WHERE quiz_id=%s AND student_id=%s AND status='in_progress'",
            (quiz_id, student_id)
        )
        return Attempt(**row) if row else None

    def create(self, quiz_id, student_id, attempt_number):
        return self.execute(
            "INSERT INTO attempts (quiz_id, student_id, attempt_number, status) "
            "VALUES (%s, %s, %s, 'in_progress')",
            (quiz_id, student_id, attempt_number)
        )

    def get_quiz_question_ids(self, quiz_id):
        rows = self.fetch_all(
            "SELECT question_id FROM quiz_questions WHERE quiz_id=%s ORDER BY position",
            (quiz_id,)
        )
        return [row["question_id"] for row in rows]

    def save_question_order(self, attempt_id, order):
        for question_id, position, option_ids in order:
            self.execute(
                "INSERT INTO attempt_question_order (attempt_id, question_id, position, option_order) "
                "VALUES (%s, %s, %s, %s)",
                (attempt_id, question_id, position, json.dumps(option_ids))
            )

    def get_option_orders(self, attempt_id):
        rows = self.fetch_all(
            "SELECT question_id, option_order FROM attempt_question_order WHERE attempt_id=%s",
            (attempt_id,)
        )
        orders = {}
        for row in rows:
            if row["option_order"]:
                orders[row["question_id"]] = json.loads(row["option_order"])
        return orders

    def get_questions(self, attempt_id):
        rows = self.fetch_all(
            "SELECT questions.* FROM questions "
            "JOIN attempt_question_order ON attempt_question_order.question_id = questions.id "
            "WHERE attempt_question_order.attempt_id=%s "
            "ORDER BY attempt_question_order.position",
            (attempt_id,)
        )
        return [Question(**row) for row in rows]

    def get_options(self, question_id):
        rows = self.fetch_all("SELECT * FROM options WHERE question_id=%s ORDER BY id", (question_id,))
        return [Option(**row) for row in rows]

    def has_question(self, attempt_id, question_id):
        return self.fetch_one(
            "SELECT * FROM attempt_question_order WHERE attempt_id=%s AND question_id=%s",
            (attempt_id, question_id)
        ) is not None

    def submit(self, attempt_id):
        self.execute(
            "UPDATE attempts SET status='submitted', submit_time=NOW() "
            "WHERE id=%s AND status='in_progress'",
            (attempt_id,)
        )

    def update_score_and_status(self, attempt_id, score, status):
        self.execute(
            "UPDATE attempts SET score=%s, status=%s WHERE id=%s",
            (score, status, attempt_id)
        )

    def log_tab_left(self, attempt_id):
        self.execute(
            "INSERT INTO tab_switch_events (attempt_id, left_at) VALUES (%s, NOW())",
            (attempt_id,)
        )

    def log_tab_returned(self, attempt_id):
        self.execute(
            "UPDATE tab_switch_events SET returned_at=NOW() "
            "WHERE attempt_id=%s AND returned_at IS NULL "
            "ORDER BY id DESC LIMIT 1",
            (attempt_id,)
        )

    def get_tab_switches(self, attempt_id):
        rows = self.fetch_all(
            "SELECT * FROM tab_switch_events WHERE attempt_id=%s ORDER BY id",
            (attempt_id,)
        )
        return [TabSwitchEvent(**row) for row in rows]
    
    
    def recalculate_score(self, attempt_id):
        self.execute(
            "UPDATE attempts SET score = "
            "(SELECT COALESCE(SUM(points_earned), 0) FROM answers WHERE attempt_id=%s) "
            "WHERE id=%s",
            (attempt_id, attempt_id)
        )
        
    
    def get_history(self, student_id):
        return self.fetch_all(
            "SELECT attempts.id, attempts.attempt_number, attempts.status, attempts.score, "
            "attempts.submit_time, quizzes.title AS quiz_title "
            "FROM attempts JOIN quizzes ON quizzes.id = attempts.quiz_id "
            "WHERE attempts.student_id=%s ORDER BY attempts.id DESC",
            (student_id,)
        )