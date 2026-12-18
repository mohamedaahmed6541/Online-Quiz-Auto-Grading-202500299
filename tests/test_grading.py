from datetime import datetime
from unittest.mock import MagicMock, patch
from models.attempt import Attempt, Answer
from models.question import Question, Option
from controllers.grading_controller import auto_grade


def test_mcq_correct_answer_gets_full_points():
    answer = Answer(1, 10, 5, [2], None, None)
    assert answer.auto_grade([2], 2) == 2
    assert answer.is_correct is True


def test_mcq_wrong_answer_gets_zero():
    answer = Answer(1, 10, 5, [3], None, None)
    assert answer.auto_grade([2], 2) == 0
    assert answer.is_correct is False


def test_multi_select_needs_all_correct_options():
    answer = Answer(1, 10, 5, [7], None, None)
    assert answer.auto_grade([7, 8], 2) == 0

    answer = Answer(1, 10, 5, [8, 7], None, None)
    assert answer.auto_grade([7, 8], 2) == 2


def test_empty_answer_gets_zero():
    answer = Answer(1, 10, 5, [], None, None)
    assert answer.auto_grade([2], 2) == 0


@patch("controllers.grading_controller.RepositoryFactory")
def test_auto_grade_sums_score_and_marks_graded(mock_factory):
    mock_repo = MagicMock()
    mock_repo.get_questions.return_value = [
        Question(1, 1, "Q1", "mcq", "easy", None, 2, None),
        Question(2, 1, "Q2", "mcq", "easy", None, 3, None),
    ]
    mock_repo.get_answers.return_value = [
        Answer(100, 10, 1, [11], None, None),
        Answer(101, 10, 2, [22], None, None),
    ]
    mock_repo.get_options.side_effect = [
        [Option(11, 1, "right", True), Option(12, 1, "wrong", False)],
        [Option(21, 2, "right", True), Option(22, 2, "wrong", False)],
    ]
    mock_factory.get_repository.return_value = mock_repo

    score = auto_grade(10)

    assert score == 2
    mock_repo.update_score_and_status.assert_called_once_with(10, 2, "graded")
    

def test_partial_credit_one_of_two_correct_gets_half():
    answer = Answer(1, 10, 5, [7], None, None)
    assert answer.partial_credit([7, 8], 2) == 1
    assert answer.is_correct is False


def test_partial_credit_all_correct_gets_full_points():
    answer = Answer(1, 10, 5, [8, 7], None, None)
    assert answer.partial_credit([7, 8], 2) == 2
    assert answer.is_correct is True


def test_partial_credit_wrong_choices_cancel_right_ones():
    answer = Answer(1, 10, 5, [7, 9], None, None)
    assert answer.partial_credit([7, 8], 2) == 0

    answer = Answer(1, 10, 5, [9, 10], None, None)
    assert answer.partial_credit([7, 8], 2) == 0


@patch("controllers.grading_controller.RepositoryFactory")
def test_auto_grade_uses_partial_credit_for_multi_select(mock_factory):
    mock_repo = MagicMock()
    mock_repo.get_questions.return_value = [
        Question(1, 1, "Q1", "multi_select", "easy", None, 2, None),
    ]
    mock_repo.get_answers.return_value = [
        Answer(100, 10, 1, [11], None, None),
    ]
    mock_repo.get_options.return_value = [
        Option(11, 1, "right", True), Option(12, 1, "right too", True), Option(13, 1, "wrong", False)
    ]
    mock_factory.get_repository.return_value = mock_repo

    score = auto_grade(10)

    assert score == 1
    mock_repo.update_score_and_status.assert_called_once_with(10, 1, "graded")