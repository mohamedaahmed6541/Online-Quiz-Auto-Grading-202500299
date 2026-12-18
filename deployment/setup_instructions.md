# Setup Instructions (Windows PowerShell)

## Prerequisites
- Python 3.x
- MySQL 8.0.16 or newer (with the `mysql` command available in PowerShell)

## Steps

1. Create and activate a virtual environment, then install the packages:
   ```
   python -m venv venv
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Create the database and tables (runs `deployment/schema.sql`):
   ```
   Get-Content deployment\schema.sql -Raw | mysql -u root -p
   ```

3. Add the sample data (runs `deployment/seed.sql`):
   ```
   Get-Content deployment\seed.sql -Raw | mysql -u root -p
   ```

4. Set your MySQL password for this terminal window (see `deployment/.env.example`):
   ```
   $env:DB_PASSWORD="your_mysql_password"
   ```

5. Run the application and open http://127.0.0.1:5000:
   ```
   python src/app.py
   ```

6. Run the tests:
   ```
   python -m pytest -v
   ```

## Sample accounts (from seed.sql)

| Role | Email | Password |
|---|---|---|
| Admin | admin@quiz.com | admin123 |
| Instructor | instructor@quiz.com | instructor123 |
| Student | student1@quiz.com | student123 |
| Student | student2@quiz.com | student123 |

Sample course code: `XYZ-123`

## Reset the database

```
mysql -u root -p -e "DROP DATABASE IF EXISTS quiz_db;"
Get-Content deployment\schema.sql -Raw | mysql -u root -p
Get-Content deployment\seed.sql -Raw | mysql -u root -p
```

## Database settings

The app reads its database settings from environment variables (see `deployment/.env.example`):

| Variable | Default |
|---|---|
| `DB_HOST` | localhost |
| `DB_PORT` | 3306 |
| `DB_USER` | root |
| `DB_PASSWORD` | (empty) |
| `DB_NAME` | quiz_db |

Locally you only need `$env:DB_PASSWORD="your_mysql_password"`. To keep it for every new terminal:
```
[Environment]::SetEnvironmentVariable("DB_PASSWORD", "your_mysql_password", "User")
```


## Run with Docker

Requires Docker Desktop. From the project root:

```
docker compose up --build
```

Open http://127.0.0.1:5000 (same sample accounts as above). The first start creates the database from `schema.sql` and `seed.sql`.

Stop with Ctrl+C. To delete the Docker database and start fresh:
```
docker compose down -v
```

Build only the application image (what CI does):
```
docker build -t quiz-app .
```

## Run the integration tests (test database)

The integration tests use a separate database, `quiz_test_db`, so they never change your real data. Create it once:

```powershell
(Get-Content deployment\schema.sql -Raw) -replace 'quiz_db', 'quiz_test_db' | mysql -u root -p
```

Then run all tests with coverage (DB_PASSWORD must be set in the same window):

```powershell
python -m pytest -v --cov=src/controllers --cov=src/repositories --cov-report=term-missing
```

If `quiz_test_db` does not exist, the integration tests are skipped and only the unit tests run. In GitHub Actions a MySQL container creates `quiz_test_db` automatically and the build fails if coverage is below 80%.
