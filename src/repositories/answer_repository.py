import json
from repositories.base_repository import BaseRepository
from models.attempt import Answer


class AnswerRepository(BaseRepository):
    def get_by_id(self, id):
        row = self.fetch_one("SELECT * FROM answers WHERE id=%s", (id,))
        return Answer(**row) if row else None

    def upsert_answer(self, attempt_id, question_id, selected_option_ids):
        self.execute(
            "INSERT INTO answers (attempt_id, question_id, selected_option_ids) "
            "VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE selected_option_ids = %s",
            (attempt_id, question_id, json.dumps(selected_option_ids), json.dumps(selected_option_ids))
        )

    def get_selected_options(self, attempt_id):
        rows = self.fetch_all(
            "SELECT question_id, selected_option_ids FROM answers WHERE attempt_id=%s",
            (attempt_id,)
        )
        selected = {}
        for row in rows:
            selected[row["question_id"]] = json.loads(row["selected_option_ids"])
        return selected
    
    def get_answers(self, attempt_id):
        rows = self.fetch_all("SELECT * FROM answers WHERE attempt_id=%s", (attempt_id,))
        answers = []
        for row in rows:
            row["selected_option_ids"] = json.loads(row["selected_option_ids"] or "[]")
            answers.append(Answer(**row))
        return answers

    def save_grade(self, answer_id, is_correct, points_earned):
        self.execute(
            "UPDATE answers SET is_correct=%s, points_earned=%s WHERE id=%s",
            (is_correct, points_earned, answer_id)
        )
        
    
    def update_points(self, answer_id, points_earned, is_correct):
        self.execute(
            "UPDATE answers SET points_earned=%s, is_correct=%s WHERE id=%s",
            (points_earned, is_correct, answer_id)
        )