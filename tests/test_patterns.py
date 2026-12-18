import pytest
from unittest.mock import MagicMock
from models.attempt import Answer
from models.user import User
from core.grading_strategies import (GradingStrategy, ExactMatchStrategy,
                                     PartialCreditStrategy, get_grading_strategy)
from core.password_hasher import PasswordHasher


def test_multi_select_uses_partial_credit_strategy():
    assert isinstance(get_grading_strategy("multi_select"), PartialCreditStrategy)


def test_mcq_and_true_false_use_exact_match_strategy():
    assert isinstance(get_grading_strategy("mcq"), ExactMatchStrategy)
    assert isinstance(get_grading_strategy("true_false"), ExactMatchStrategy)


def test_strategies_give_different_points_for_same_answer():
    exact_answer = Answer(1, 1, 1, [7], None, 0)
    partial_answer = Answer(2, 1, 1, [7], None, 0)

    assert ExactMatchStrategy().grade(exact_answer, [7, 8], 2) == 0
    assert PartialCreditStrategy().grade(partial_answer, [7, 8], 2) == 1


def test_base_strategy_cannot_grade():
    with pytest.raises(NotImplementedError):
        GradingStrategy().grade(MagicMock(), [1], 1)


def test_password_hasher_hashes_and_checks():
    hasher = PasswordHasher()
    password_hash = hasher.hash_password("secret123")

    assert password_hash != "secret123"
    assert hasher.check_password(password_hash, "secret123") is True
    assert hasher.check_password(password_hash, "wrong") is False


def test_user_authenticate_uses_password_hasher():
    password_hash = PasswordHasher().hash_password("secret123")
    user = User(1, "Ali", "ali@test.com", password_hash, "student", None)

    assert user.authenticate("secret123") is True
    assert user.authenticate("wrong") is False
