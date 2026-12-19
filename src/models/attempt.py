from datetime import timedelta
import random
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
    def can_start(quiz, attempts_used, now, extra_attempts=0):
        if not quiz.is_published:
            return "This quiz is not published"
        if now < quiz.start_time:
            return "Not open yet"
        if now > quiz.end_time:
            return "Closed"
        if attempts_used >= quiz.max_attempts + extra_attempts:
            return "Attempt limit reached"
        return None    
    
    def get_deadline(self, duration_minutes):
        return self.start_time + timedelta(minutes=duration_minutes)
    @staticmethod
    def can_show_feedback(quiz, now):
        return bool(quiz.show_answers) and now > quiz.end_time

    def is_expired(self, duration_minutes, now):
        return now > self.get_deadline(duration_minutes)    


class AttemptQuestionOrder:
    def __init__(self, attempt_id, question_id, position, option_order):
        self.attempt_id = attempt_id
        self.question_id = question_id
        self.position = position
        self.option_order = option_order

    @staticmethod
    def build(question_ids, option_ids, shuffle):
        question_ids = list(question_ids)
        if shuffle:
            random.shuffle(question_ids)

        order = []
        position = 1
        for question_id in question_ids:
            options = list(option_ids[question_id])
            if shuffle:
                random.shuffle(options)
            order.append((question_id, position, options))
            position = position + 1
        return order

    @staticmethod
    def sort_options(options, option_order):
        if not option_order:
            return options
        by_id = {}
        for option in options:
            by_id[option.id] = option
        sorted_options = []
        for option_id in option_order:
            if option_id in by_id:
                sorted_options.append(by_id[option_id])
        return sorted_options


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
    
    def partial_credit(self, correct_option_ids, question_points):
        right = 0
        wrong = 0
        for option_id in self.selected_option_ids or []:
            if option_id in correct_option_ids:
                right = right + 1
            else:
                wrong = wrong + 1

        hits = max(0, right - wrong)
        self.points_earned = round(question_points * hits / len(correct_option_ids), 2)
        self.is_correct = hits == len(correct_option_ids)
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
        
        
    @staticmethod
    def check_new_points(new_points, max_points):
        if new_points is None:
            return "Please enter the new points"
        if new_points < 0 or new_points > max_points:
            return "Points must be between 0 and " + str(max_points)
        return None


class AuditLog:
    def __init__(self, id, answer_id, changed_by, old_points, new_points, changed_at):
        self.id = id
        self.answer_id = answer_id
        self.changed_by = changed_by
        self.old_points = old_points
        self.new_points = new_points
        self.changed_at = changed_at
