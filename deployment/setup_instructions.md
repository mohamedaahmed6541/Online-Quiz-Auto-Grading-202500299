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
   mysql -u root -p -e "source deployment/schema.sql"
   ```

3. Add the sample data (runs `deployment/seed.sql`):
   ```
   mysql -u root -p -e "source deployment/seed.sql"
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
mysql -u root -p -e "DROP DATABASE quiz_db;"
mysql -u root -p -e "source deployment/schema.sql"
mysql -u root -p -e "source deployment/seed.sql"
```
