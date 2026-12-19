from unittest.mock import patch

from mysql.connector import IntegrityError
import pytest
from repositories.base_repository import BaseRepository
from repositories.course_repository import CourseRepository
from repositories.question_repository import QuestionRepository
from repositories.quiz_repository import QuizRepository


@patch("repositories.base_repository.DatabaseConnection")
def test_course_lookup_and_duplicate_race(db):
    repo = CourseRepository()
    assert isinstance(repo, BaseRepository)
    cursor = repo.db.cursor.return_value
    cursor.fetchone.side_effect = [{"id": 1}, None]
    assert repo.code_exists("abc")
    assert cursor.execute.call_args.args[1] == ("ABC",)
    assert not repo.code_exists("xyz")
    cursor.execute.side_effect = IntegrityError(errno=1062)
    assert repo.create("Test", "ABC", 2) is None
    cursor.execute.side_effect = IntegrityError(errno=1452)
    with pytest.raises(IntegrityError):
        repo.create("Test", "ABC", 2)


@patch("repositories.base_repository.DatabaseConnection")
def test_question_creation_and_delete_results(db):
    repo = QuestionRepository()
    cursor = repo.db.cursor.return_value
    cursor.lastrowid = 7
    assert repo.create(1, "Question", "mcq", "easy", "", 1, "", [
        {"text": "A", "is_correct": True}, {"text": "B", "is_correct": False}
    ]) == 7
    assert cursor.execute.call_args.args[1] == (7, "B", False)
    cursor.fetchone.side_effect = [{"affected": 1}, {"affected": 0}]
    assert repo.delete(7)
    assert not repo.delete(7)
    repo.db.commit.assert_not_called()


@patch("repositories.base_repository.DatabaseConnection")
def test_quiz_builder_queries_and_idempotent_publish(db):
    repo = QuizRepository()
    cursor = repo.db.cursor.return_value
    cursor.fetchone.side_effect = [
        None, {"last_position": 2}, {"affected": 1}, {"affected": 0}
    ]
    cursor.fetchall.return_value = []
    assert repo.get_by_id(9) is None
    assert repo.list_for_course(1) == []
    assert repo.list_linked_questions(9) == []
    assert repo.random_bank_questions(9, 1, 2, "MVC") == []
    assert cursor.execute.call_args.args[1] == (1, 9, "MVC", 2)
    assert repo.random_bank_questions(9, 1, 2) == []
    repo.add_bank_question(9, 7)
    assert cursor.execute.call_args.args[1] == (9, 7, 3)
    assert repo.publish_draft(9)
    assert not repo.publish_draft(9)
    repo.db.commit.assert_not_called()
