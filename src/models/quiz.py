class Quiz:
    def __init__(self, id, course_id, title,
                 duration_minutes, start_time, end_time,
                 max_attempts, shuffle, show_answers,
                 is_published):

        self.id = id
        self.course_id = course_id
        self.title = title
        self.duration_minutes = duration_minutes
        self.start_time = start_time
        self.end_time = end_time
        self.max_attempts = max_attempts
        self.shuffle = shuffle
        self.show_answers = show_answers
        self.is_published = is_published

    def to_dict(self):
        return {
            "id": self.id,
            "course_id": self.course_id,
            "title": self.title,
            "duration_minutes": self.duration_minutes,
            "start_time": str(self.start_time),
            "end_time": str(self.end_time),
            "max_attempts": self.max_attempts,
            "shuffle": bool(self.shuffle),
            "show_answers": bool(self.show_answers),
            "is_published": bool(self.is_published)
        }


class QuizQuestion:
    def __init__(self, quiz_id, question_id, position):
        self.quiz_id = quiz_id
        self.question_id = question_id
        self.position = position


class Accommodation:
    def __init__(self, id, quiz_id, student_id,
                 extra_minutes, extra_attempts):

        self.id = id
        self.quiz_id = quiz_id
        self.student_id = student_id
        self.extra_minutes = extra_minutes
        self.extra_attempts = extra_attempts