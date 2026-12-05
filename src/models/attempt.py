from datetime import timedelta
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

    @staticmethod
    def can_start(quiz, attempts_used, now):
        if not quiz.is_published:
            return "This quiz is not published"
        if now < quiz.start_time:
            return "Not open yet"
        if now > quiz.end_time:
            return "Closed"
        if attempts_used >= quiz.max_attempts:
            return "Attempt limit reached"
        return None    
    
    def get_deadline(self, duration_minutes):
        return self.start_time + timedelta(minutes=duration_minutes)

    def is_expired(self, duration_minutes, now):
        return now > self.get_deadline(duration_minutes)    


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
        
    def auto_grade(self, correct_option_ids, question_points):
        selected = sorted(self.selected_option_ids or [])
        correct = sorted(correct_option_ids)
        self.is_correct = len(selected) > 0 and selected == correct
        if self.is_correct:
            self.points_earned = question_points
        else:
            self.points_earned = 0
        return self.points_earned    
        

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
