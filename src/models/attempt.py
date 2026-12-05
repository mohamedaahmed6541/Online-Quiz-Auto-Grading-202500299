class Attempt:
    def __init__(self, id, quiz_id, student_id, attempt_number, start_time,
                 submit_time, score, status):
        self.id = id
        self.quiz_id = quiz_id
        self.student_id = student_id
        self.attempt_number = attempt_number
        self.start_time = start_time
        self.submit_time = submit_time
        self.score = score
        self.status = status


class AttemptQuestionOrder:
    def __init__(self, attempt_id, question_id, position, option_order):
        self.attempt_id = attempt_id
        self.question_id = question_id
        self.position = position
        self.option_order = option_order


class Answer:
    def __init__(self, id, attempt_id, question_id, selected_option_ids,
                 is_correct, points_earned):
        self.id = id
        self.attempt_id = attempt_id
        self.question_id = question_id
        self.selected_option_ids = selected_option_ids
        self.is_correct = is_correct
        self.points_earned = points_earned


class TabSwitchEvent:
    def __init__(self, id, attempt_id, left_at, returned_at):
        self.id = id
        self.attempt_id = attempt_id
        self.left_at = left_at
        self.returned_at = returned_at


class RegradeRequest:
    def __init__(self, id, answer_id, reason, status, instructor_response, resolved_at):
        self.id = id
        self.answer_id = answer_id
        self.reason = reason
        self.status = status
        self.instructor_response = instructor_response
        self.resolved_at = resolved_at


class AuditLog:
    def __init__(self, id, answer_id, changed_by, old_points, new_points, changed_at):
        self.id = id
        self.answer_id = answer_id
        self.changed_by = changed_by
        self.old_points = old_points
        self.new_points = new_points
        self.changed_at = changed_at
