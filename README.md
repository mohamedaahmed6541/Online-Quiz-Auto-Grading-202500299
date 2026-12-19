# Online Quiz & Auto-Grading System

**CSAI 203 – Introduction to Software Engineering, Fall 2026**
Zewail City of Science, Technology and Innovation – University of Science and Technology
School of Computational Sciences and Artificial Intelligence

## Team Members

| Name | ID |
|------|----|
| Mohamed Ahmed | 202500299 |
| Youssef Abdelmomen | 202511194 |

Contact: s-mohamed.ahmed84@zewailcity.edu.eg

## Project Description

The Online Quiz & Auto-Grading System is a web application that lets instructors build reusable question banks and create timed quizzes, and lets students take quizzes and receive their grades right after submission.

Main features:

- Accounts with student, instructor and admin roles; hashed passwords; admin account management (suspend, edit, delete)
- Courses created by the admin, enrollment with a course code
- Question bank with multiple choice, true/false and multi-select questions (topic, difficulty, points, explanation)
- Quiz builder: time limit, availability window, attempt limit, manual or random question selection, publishing
- Timed attempts with a server-controlled clock, auto-save, auto-submit on timeout, question and option shuffling, tab-switch logging
- Automatic grading with partial credit for multi-select questions, feedback, attempt history
- Regrade requests with an audit log, per-student accommodations (extra time and attempts), in-app notifications
- Instructor analytics (grade distribution, statistics, question analysis), CSV export and printable results

**Tech stack:** Python 3.13, Flask (MVC with Blueprints), MySQL 8 (raw SQL through a Repository layer), HTML, CSS, JavaScript, Bootstrap 5, pytest, Docker, GitHub Actions

## Architecture

- `src/app.py` – Application Factory `create_app(config_name)` that registers all Blueprints
- `src/config.py` – Development, Testing (separate `quiz_test_db`) and Production configurations
- `src/controllers/` – Flask Blueprints (one per area: auth, enrollment, attempts, grading, quizzes, questions, admin, analytics, accommodations, notifications)
- `src/models/` – plain Python classes with the business rules (e.g. attempt limits, deadlines, grading)
- `src/repositories/` – Repository layer: every SQL query lives here; all repositories inherit `BaseRepository` and are created by `RepositoryFactory`
- `src/core/` – `DatabaseConnection` (Singleton), `GradingStrategy` (Strategy), `PasswordHasher` and `ResultsExporter` (Adapters)
- `src/templates/`, `src/static/` – Jinja2 views, CSS and JavaScript (timer, auto-save, tab-switch logging)

## Repository Structure

```
├── .github/workflows/   GitHub Actions: tests + coverage on MySQL, Docker build
├── deployment/          schema.sql, seed.sql, .env.example, setup instructions
├── docs/                SRS, design document, reports, testing evidence
├── src/                 Source code (MVC)
├── tests/               Unit tests and integration tests
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Running the Application (Windows PowerShell)

Full instructions: [deployment/setup_instructions.md](deployment/setup_instructions.md)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Get-Content deployment\schema.sql -Raw | mysql -u root -p
Get-Content deployment\seed.sql -Raw | mysql -u root -p
$env:DB_PASSWORD="your_mysql_password"
python src/app.py
```

Open http://127.0.0.1:5000. Sample accounts are listed in the setup instructions.

## Running with Docker

```powershell
docker compose up --build
```

This starts MySQL (with the schema and sample data) and the application on http://localhost:5000.

## Running the Tests

```powershell
(Get-Content deployment\schema.sql -Raw) -replace 'quiz_db', 'quiz_test_db' | mysql -u root -p
python -m pytest -v --cov=src/controllers --cov=src/repositories --cov-report=term-missing
```

The integration tests use the separate `quiz_test_db` database and are skipped if it does not exist. GitHub Actions runs every test on a MySQL 8.4 container on each push and pull request, fails below 80% coverage, and then builds and runs the Docker image.

## Documents

- [Software Requirements Specification (Phase 2)](docs/SRS_Phase2.pdf)
- [Design Document (Phase 3)](docs/Phase3_Design_Document.pdf)
- [Phase 4 Report](docs/CSAI203%20Phase%204%20Report.pdf)
- [NFR testing plans](docs/testing/README.md)
