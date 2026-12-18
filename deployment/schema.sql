CREATE DATABASE IF NOT EXISTS quiz_db;
USE quiz_db;

CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(254) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK (role IN ('student', 'instructor', 'admin'))
);

CREATE TABLE courses (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(150) NOT NULL,
    code VARCHAR(20) NOT NULL UNIQUE,
    instructor_id INT,
    FOREIGN KEY (instructor_id) REFERENCES users(id)
);

CREATE TABLE enrollments (
    student_id INT NOT NULL,
    course_id INT NOT NULL,
    enrolled_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (student_id, course_id),
    FOREIGN KEY (student_id) REFERENCES users(id),
    FOREIGN KEY (course_id) REFERENCES courses(id)
);

CREATE TABLE questions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    course_id INT NOT NULL,
    text TEXT NOT NULL,
    type VARCHAR(12) NOT NULL,
    difficulty VARCHAR(6) NOT NULL DEFAULT 'easy',
    topic VARCHAR(80),
    points DECIMAL(5,2) NOT NULL DEFAULT 1,
    explanation TEXT,
    FOREIGN KEY (course_id) REFERENCES courses(id),
    CHECK (type IN ('mcq', 'true_false', 'multi_select')),
    CHECK (difficulty IN ('easy', 'medium', 'hard')),
    CHECK (points > 0)
);

CREATE TABLE options (
    id INT PRIMARY KEY AUTO_INCREMENT,
    question_id INT NOT NULL,
    text TEXT NOT NULL,
    is_correct BOOLEAN NOT NULL DEFAULT FALSE,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);

CREATE TABLE quizzes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    course_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    duration_minutes INT NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    max_attempts INT NOT NULL DEFAULT 1,
    shuffle BOOLEAN NOT NULL DEFAULT TRUE,
    show_answers BOOLEAN NOT NULL DEFAULT TRUE,
    is_published BOOLEAN NOT NULL DEFAULT FALSE,
    FOREIGN KEY (course_id) REFERENCES courses(id),
    CHECK (duration_minutes > 0),
    CHECK (end_time > start_time)
);

CREATE TABLE quiz_questions (
    quiz_id INT NOT NULL,
    question_id INT NOT NULL,
    position INT NOT NULL,
    PRIMARY KEY (quiz_id, question_id),
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions(id)
);

CREATE TABLE attempts (
    id INT PRIMARY KEY AUTO_INCREMENT,
    quiz_id INT NOT NULL,
    student_id INT NOT NULL,
    attempt_number INT NOT NULL,
    start_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    submit_time DATETIME,
    score DECIMAL(6,2),
    status VARCHAR(11) NOT NULL DEFAULT 'in_progress',
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id),
    FOREIGN KEY (student_id) REFERENCES users(id),
    UNIQUE (quiz_id, student_id, attempt_number),
    CHECK (status IN ('in_progress', 'submitted', 'graded', 'expired'))
);

CREATE TABLE attempt_question_order (
    attempt_id INT NOT NULL,
    question_id INT NOT NULL,
    position INT NOT NULL,
    option_order JSON,
    PRIMARY KEY (attempt_id, question_id),
    FOREIGN KEY (attempt_id) REFERENCES attempts(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions(id)
);

CREATE TABLE answers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    attempt_id INT NOT NULL,
    question_id INT NOT NULL,
    selected_option_ids JSON,
    is_correct BOOLEAN,
    points_earned DECIMAL(5,2),
    FOREIGN KEY (attempt_id) REFERENCES attempts(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions(id),
    UNIQUE (attempt_id, question_id)
);

CREATE TABLE regrade_requests (
    id INT PRIMARY KEY AUTO_INCREMENT,
    answer_id INT NOT NULL,
    reason TEXT NOT NULL,
    status VARCHAR(8) NOT NULL DEFAULT 'pending',
    instructor_response TEXT,
    resolved_at DATETIME,
    FOREIGN KEY (answer_id) REFERENCES answers(id),
    CHECK (status IN ('pending', 'accepted', 'rejected'))
);

CREATE TABLE accommodations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    quiz_id INT NOT NULL,
    student_id INT NOT NULL,
    extra_minutes INT NOT NULL DEFAULT 0,
    extra_attempts INT NOT NULL DEFAULT 0,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id),
    FOREIGN KEY (student_id) REFERENCES users(id),
    UNIQUE (quiz_id, student_id)
);

CREATE TABLE tab_switch_events (
    id INT PRIMARY KEY AUTO_INCREMENT,
    attempt_id INT NOT NULL,
    left_at DATETIME NOT NULL,
    returned_at DATETIME,
    FOREIGN KEY (attempt_id) REFERENCES attempts(id) ON DELETE CASCADE
);

CREATE TABLE notifications (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    type VARCHAR(20) NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE audit_log (
    id INT PRIMARY KEY AUTO_INCREMENT,
    answer_id INT NOT NULL,
    changed_by INT NOT NULL,
    old_points DECIMAL(5,2),
    new_points DECIMAL(5,2),
    changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (answer_id) REFERENCES answers(id),
    FOREIGN KEY (changed_by) REFERENCES users(id)
);
