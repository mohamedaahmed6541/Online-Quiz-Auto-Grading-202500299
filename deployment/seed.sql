USE quiz_db;

-- Users (passwords: admin123, instructor123, student123)
INSERT INTO users (id, name, email, password_hash, role) VALUES
(1, 'Admin User', 'admin@quiz.com', 'pbkdf2:sha256:1000000$uv78Yt7tLAevhfyX$2e303b574d123a492e89f7dc4f281589fc689aa5e13f03e0396589b7d2ba83cb', 'admin'),
(2, 'Dr. Smith', 'instructor@quiz.com', 'pbkdf2:sha256:1000000$2NTTrASJFAhVTjtk$a57b46b22490104f5814a5702d1e2d8917da517f53b69c5407ea9587737d2b33', 'instructor'),
(3, 'Student One', 'student1@quiz.com', 'pbkdf2:sha256:1000000$O2PHzXFg6Nb24E5N$2e81dfb3899b26f949dcfeb94131293072c04ec103115173f08a99d351a94e3d', 'student'),
(4, 'Student Two', 'student2@quiz.com', 'pbkdf2:sha256:1000000$O2PHzXFg6Nb24E5N$2e81dfb3899b26f949dcfeb94131293072c04ec103115173f08a99d351a94e3d', 'student');