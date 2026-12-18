class GradingStrategy:
    def grade(self, answer, correct_option_ids, question_points):
        raise NotImplementedError("Subclasses must implement grade()")


class ExactMatchStrategy(GradingStrategy):
    def grade(self, answer, correct_option_ids, question_points):
        return answer.auto_grade(correct_option_ids, question_points)


class PartialCreditStrategy(GradingStrategy):
    def grade(self, answer, correct_option_ids, question_points):
        return answer.partial_credit(correct_option_ids, question_points)


def get_grading_strategy(question_type):
    if question_type == "multi_select":
        return PartialCreditStrategy()
    return ExactMatchStrategy()
