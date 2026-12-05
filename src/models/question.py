class Question:
    def __init__(self, id, course_id, text, type,
                 difficulty, topic, points, explanation):

        self.id = id
        self.course_id = course_id
        self.text = text
        self.type = type
        self.difficulty = difficulty
        self.topic = topic
        self.points = points
        self.explanation = explanation

    def to_dict(self):
        return {
            "id": self.id,
            "course_id": self.course_id,
            "text": self.text,
            "type": self.type,
            "difficulty": self.difficulty,
            "topic": self.topic,
            "points": float(self.points),
            "explanation": self.explanation
        }


class Option:
    def __init__(self, id, question_id, text, is_correct):
        self.id = id
        self.question_id = question_id
        self.text = text
        self.is_correct = is_correct

    def to_dict(self, include_correct=False):
        data = {
            "id": self.id,
            "question_id": self.question_id,
            "text": self.text
        }

        if include_correct:
            data["is_correct"] = bool(self.is_correct)

        return data