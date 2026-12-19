# CSAI 203 — Online Quiz & Auto-Grading System
## Phase 5: Youssef's final report sections

This document provides the user documentation, technical documentation and bonus design trade-offs for Youssef's part. It describes the combined Phase 5 implementation prepared for review. The team must incorporate the final merged commit and actual testing evidence into FinalReport.pdf.

# 1. User documentation — installation

**Prerequisites.** Git, Python 3.13 (the Docker image uses Python 3.13; the project also runs on the user's Python 3.14 environment), MySQL 8.0.16 or later, and a browser. MySQL must be running, and the mysql client must be on PATH. Docker Desktop is an alternative to the manual installation.

From the project root in Windows PowerShell, install the dependencies:

```powershell
py -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create and populate a fresh local database. The seed is for demonstration accounts; do not run the seed repeatedly against an existing populated database.

```powershell
Get-Content deployment\schema.sql -Raw | mysql -u root -p
Get-Content deployment\seed.sql -Raw | mysql -u root -p
$env:DB_PASSWORD = Read-Host "MySQL password"
.\venv\Scripts\python.exe src/app.py
```

Open http://127.0.0.1:5000 in the browser. DB_HOST, DB_PORT, DB_USER and DB_NAME can be set in the terminal if the default local settings are different. Do not commit your password. Use Ctrl+C to stop the local Flask server.

**Docker alternative.** From the project root:

```powershell
docker compose up --build
```

Open the same local URL. The first start initializes the database from schema.sql and seed.sql. Stop with Ctrl+C or docker compose stop. Keep the database container if you need its sample data; docker compose down removes the containers, and a subsequent up may not reattach the anonymous MySQL volume.

**Demo credentials (local seed only).** Admin: admin@quiz.com / admin123. Instructor: instructor@quiz.com / instructor123. Students: student1@quiz.com and student2@quiz.com / student123. Course code: XYZ-123. These are public demonstration credentials and must not be used for a real deployment.

# 2. User documentation — administrator and instructor

**Administrator.**
- Sign in as the administrator and open the dashboard. Enter a course title, a unique code and the assigned instructor, then create the course. A duplicate code produces a validation message.
- Open Manage Accounts to view all accounts and search by name or email. Use Edit to change permitted account details.
- Suspend or reactivate an account when access must be disabled or restored. Delete only accounts that have no dependent records. The current administrator cannot suspend or delete their own account.

**Instructor.**
- Sign in as the instructor. Use Question Bank to open an assigned course. Enter question text, type (MCQ, true/false or multi-select), difficulty, topic, points, answer options, correct answer(s) and explanation. Submit the form.
- Open the instructor dashboard and create a draft quiz with a title, duration, start and end times, attempt limit, and shuffle/feedback preferences.
- Open the builder and add specific questions or a random selection from the course bank. Publish the quiz after it contains questions. Publication is irreversible through the builder. Enrolled students receive an inbox notification when publication succeeds.
- Open Accommodations. Select one of your quizzes and an enrolled student, then enter nonnegative extra minutes and extra attempts. Save and review the setting.
- For a published quiz that has closed, open Results. Review best-attempt scores, average, median, highest, lowest, pass rate, grade distribution and question analysis. Choose CSV Export for a spreadsheet-compatible report or Print for the browser's print dialog. The implemented default pass threshold is 50%; the SRS does not supply a specific threshold.

**Student.**
- Register or use a demo student account, sign in and enroll using the course code. The seed provides an already-published Week 1 Quiz open for 30 days from initialization.
- Select an available quiz, start an attempt, select answers, and submit before its time limit. Autosave records choices. Review results and any feedback allowed by the quiz's settings. Use the regrade feature for a disputed answer.
- Open Notifications to read publication messages. The inbox marks that user's notifications read on opening. Mohamed's follow-up integration must connect accommodations to timing and attempt limits, regrade notifications, and the student dashboard/print controls.

# 3. Technical documentation — controllers and routes

The Flask application uses an app factory and MVC. Jinja templates render views; Blueprints handle role checks, validation and redirects; repositories perform parameterized SQL against MySQL. Each instructor operation checks that the course or quiz belongs to the current instructor.

| Controller | Route and operation |
|---|---|
| admin_controller | GET /admin/dashboard; POST /admin/courses/create — list/create courses |
| admin_controller | GET /admin/accounts; GET/POST /admin/accounts/<user_id>/edit; POST /admin/accounts/<user_id>/<action> — account search, edit, suspend, reactivate, delete |
| question_controller | GET /questions/; GET /questions/course/<course_id>; POST /questions/ — question bank |
| quiz_controller | GET /quizzes/dashboard; POST /quizzes/create; GET /quizzes/<quiz_id>/builder; POST /quizzes/<quiz_id>/add, /random, /publish — draft and publish |
| accommodation_controller | GET/POST /accommodations/ — save student-specific allowances |
| analytics_controller | GET /analytics/<quiz_id>; GET /analytics/<quiz_id>/csv — closed-quiz analytics, print and CSV |
| notification_controller | GET /notifications/ — own inbox |

Validation checks role and ownership before mutations. Course codes are unique; quizzes cannot be published empty; question options must match their course and question type. Account mutation and accommodation forms use session-bound tokens. The account repository handles dependent-record checks and database constraints. The notification repository inserts one message per enrolled student only after the conditional publication update succeeds.

# 4. Technical documentation — persistence

| Table | Purpose and key relations |
|---|---|
| courses | Course ID, unique code, instructor foreign key to users. |
| questions, options | Each question belongs to a course; each option belongs to its question. |
| quizzes, quiz_questions | Quiz settings and publication status; ordered links to bank questions. |
| users, enrollments | Shared account and enrollment tables. Admin account actions respect existing references. Only student and instructor accounts are editable here. |
| accommodations | Unique quiz/student pair with extra minutes and extra attempts. |
| notifications | User ID, notification type, message, read flag and creation time. |
| attempts, answers | Student quiz attempts and graded responses; analytics uses read-only queries. |
| attempt_question_order | Preserves per-attempt order for quiz delivery (Mohamed's component). |

BaseRepository exposes fetch_one, fetch_all and execute. RepositoryFactory resolves domain names to repositories. DatabaseConnection supplies the configured MySQL connection and enables autocommit. Quiz publishing uses a conditional update and an affected-row check. Removing obsolete QuizRepository methods prevents duplicate paths with manual commit. Analytics uses one eligible best graded attempt per student, calculating percentages from earned and available points; tie-breaking uses the later attempt. The distribution uses six score ranges. Question difficulty is the correct-response fraction, and discrimination is the difference between upper and lower thirds when each has at least two students. Flags are heuristic indicators.

# 5. Bonus trade-offs and discussion notes

**1A — Blueprints.** Grouping routes by domain separates administration, questions, quizzes, notifications, accommodations and analytics from student features. register_blueprints(app) centralizes registration within create_app. Benefits include a readable application entry point, isolated URL prefixes and simpler testing. Costs are an additional registration step per domain and the need to avoid circular imports. Blueprints existed in Phase 4; central registration is the Phase 5 refinement.

**1D — ResultsExporter Adapter.** The analytics controller calls ResultsExporter.export(rows), which wraps Python's csv.writer, handles quoting and protects string cells from spreadsheet formula interpretation. This keeps serialization details out of the controller and offers a single testable contract. The additional class is small, but it introduces an interface that must stay consistent if export fields change. No new library is required. Mohamed's PasswordHasher similarly wraps Werkzeug's hashing API.

**1B — App Factory (Mohamed).** create_app(config_name) selects development, testing or production configuration before registering Blueprints. Tests can isolate configuration and use a separate database.

**1C — Repository (shared).** BaseRepository standardizes database access; RepositoryFactory chooses the repository. Controllers are not coupled to SQL or MySQL cursor APIs. This improves mockability and consistency, at the cost of more abstractions. The shared Singleton still needs concurrency verification.

**Strategy (Mohamed).** The grading controller chooses ExactMatchStrategy or PartialCreditStrategy depending on question type. Both implement grade(answer, correct_option_ids, question_points). This makes evaluation logic replaceable.

**Bonus 3 — Integration tests.** Instructor route tests use the shared db_client fixture and a real test database, checking HTTP outcomes and persisted rows. They complement unit tests that mock repositories.

# 6. Verification and integration handover

For unit and integration tests, create a fresh separate test database (not the real quiz_db):

```powershell
(Get-Content deployment\schema.sql -Raw) -replace 'quiz_db', 'quiz_test_db' | mysql -u root -p
.\venv\Scripts\python.exe -m pytest -v --cov=src/controllers --cov=src/repositories --cov-report=term-missing
```

CI requires at least 80% combined controller and repository coverage. Combined review snapshot: **182 passed, 27 skipped** locally. MySQL-backed tests are skipped when the database is unavailable. Some independent branch tests are gated until their corresponding feature is present. These counts do not establish real database or concurrency success.

NFR1 and NFR5: JMeter scenarios and isolated test-data/verification scripts are provided under docs/testing. A real load run, measured latency and concurrency results remain pending. NFR3: responsive layout is implemented; actual 360px browser screenshots are pending. No load-test results or screenshots have been fabricated.

The ten feature/bonus branches have been submitted as individual pull requests into main. They remain subject to Mohamed's review and merging. The combined archive is a tested merge reference rather than a replacement for the Git history. Resolve overlapping app registration, repository methods, account/course controller and templates using the combined reference. Wire the adapter into analytics and retain new layout navigation when the relevant branches are merged. The accompanying editable class diagram documents the proposed combined structure; the sequence diagrams and final team testing evidence are Mohamed's responsibility.
