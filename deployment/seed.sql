USE quiz_db;

-- Users (passwords: admin123, instructor123, student123)
INSERT INTO users (id, name, email, password_hash, role) VALUES
(1, 'Admin User', 'admin@quiz.com', 'pbkdf2:sha256:1000000$uv78Yt7tLAevhfyX$2e303b574d123a492e89f7dc4f281589fc689aa5e13f03e0396589b7d2ba83cb', 'admin'),
(2, 'Dr. Smith', 'instructor@quiz.com', 'pbkdf2:sha256:1000000$2NTTrASJFAhVTjtk$a57b46b22490104f5814a5702d1e2d8917da517f53b69c5407ea9587737d2b33', 'instructor'),
(3, 'Student One', 'student1@quiz.com', 'pbkdf2:sha256:1000000$O2PHzXFg6Nb24E5N$2e81dfb3899b26f949dcfeb94131293072c04ec103115173f08a99d351a94e3d', 'student'),
(4, 'Student Two', 'student2@quiz.com', 'pbkdf2:sha256:1000000$O2PHzXFg6Nb24E5N$2e81dfb3899b26f949dcfeb94131293072c04ec103115173f08a99d351a94e3d', 'student');

-- Course (students are not enrolled, so FR4 can be tested with code XYZ-123)
INSERT INTO courses (id, title, code, instructor_id) VALUES
(1, 'Introduction to Software Engineering', 'XYZ-123', 2);

-- Questions
INSERT INTO questions (id, course_id, text, type, difficulty, topic, points, explanation) VALUES
(1, 1, 'What does SRS stand for?', 'mcq', 'easy', 'Week 1', 2, 'SRS is the Software Requirements Specification.'),
(2, 1, 'Which pattern separates data, display and control?', 'mcq', 'easy', 'Software Design', 2, 'MVC splits an app into Model, View and Controller.'),
(3, 1, 'Which tool was used to track code versions in the labs?', 'mcq', 'easy', 'Week 1', 2, 'Git tracks versions and GitHub stores the repository online.'),
(4, 1, 'In MVC, the View contains the business logic.', 'true_false', 'medium', 'Software Design', 2, 'The Model holds business logic. The View only displays data.'),
(5, 1, 'Which of these are functional requirements?', 'multi_select', 'medium', 'Week 1', 2, 'Login and registration are features. Response time is a quality attribute.'),
(6, 1, 'Which of these belong to the Model layer?', 'multi_select', 'hard', 'Software Design', 2, 'Models hold data and rules. Templates belong to the View.');

-- Options
INSERT INTO options (question_id, text, is_correct) VALUES
(1, 'Software Requirements Specification', TRUE),
(1, 'System Run Schedule', FALSE),
(1, 'Simple Regression Study', FALSE),
(1, 'Software Release Summary', FALSE),
(2, 'Singleton', FALSE),
(2, 'MVC', TRUE),
(2, 'Factory', FALSE),
(2, 'Adapter', FALSE),
(3, 'Git', TRUE),
(3, 'Excel', FALSE),
(3, 'Paint', FALSE),
(3, 'Notepad', FALSE),
(4, 'True', FALSE),
(4, 'False', TRUE),
(5, 'User login', TRUE),
(5, 'User registration', TRUE),
(5, 'Respond within 2 seconds', FALSE),
(5, 'Mobile friendly layout', FALSE),
(6, 'User class', TRUE),
(6, 'Quiz class', TRUE),
(6, 'login.html template', FALSE),
(6, 'Bootstrap CSS', FALSE);

-- One published quiz, open from yesterday for 30 days
INSERT INTO quizzes (id, course_id, title, duration_minutes, start_time, end_time, max_attempts, shuffle, show_answers, is_published) VALUES
(1, 1, 'Week 1 Quiz', 30, NOW() - INTERVAL 1 DAY, NOW() + INTERVAL 30 DAY, 2, TRUE, TRUE, TRUE);

INSERT INTO quiz_questions (quiz_id, question_id, position) VALUES
(1, 1, 1),
(1, 2, 2),
(1, 3, 3),
(1, 4, 4),
(1, 5, 5),
(1, 6, 6);
