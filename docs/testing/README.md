# NFR verification

## Current evidence

| Requirement | Acceptance criterion | Status |
|---|---|---|
| NFR1 | At least 95% of navigation and autosave responses within 2 seconds under up to 100 users | JMeter plan prepared; measurement pending |
| NFR3 | 360px mobile screen, no horizontal page scrolling and comfortably clickable controls | Responsive CSS and template regression tests run; browser screenshots pending |
| NFR5 | 100 simultaneous expired-attempt submissions, no dropped requests and all 100 attempts recorded | JMeter plan and database verification prepared; measurement pending |

These are test plans, not measured load-test outcomes. Apache JMeter and a working local MySQL/browser executable were unavailable in the preparation environment. Use an isolated test database and local app. Never run the load scenario against real student data.

## Quick check without JMeter (NFR1 and NFR5)

`nfr_load_check.py` seeds 100 students into an empty `quiz_load_db`, logs them in, then:

- NFR1: runs 100 students at the same time, each doing 5 rounds of dashboard + quiz page + auto-save (1,500 requests), and reports the 95th percentile and the share within 2 seconds.
- NFR5: releases 100 submissions of expired attempts at the same moment and checks that all 100 attempts are graded in the database.

```powershell
(Get-Content deployment\schema.sql -Raw) -replace 'quiz_db', 'quiz_load_db' | mysql -u root -p
$env:DB_NAME = "quiz_load_db"
python src/app.py
```

In a second window (same DB_PASSWORD):

```powershell
pip install requests
$env:DB_NAME = "quiz_load_db"
python docs/testing/nfr_load_check.py
```

Screenshot the output for the report. To run it again, drop `quiz_load_db` and create it again.

## Setup (Windows PowerShell, project root)

Install Apache JMeter 5.6.x and Java using their official distribution; put the JMeter bin directory on PATH. Use the project venv and set DB_HOST, DB_USER, DB_PASSWORD to your local MySQL server.

Create a **new** empty database using the deployment schema:

```powershell
(Get-Content deployment/schema.sql -Raw) -replace 'quiz_db', 'quiz_load_db' | mysql -u root -p
$env:DB_NAME = "quiz_load_db"
python docs/testing/seed_load_test.py
python src/app.py
```

The seed helper refuses a nonempty database and any database name other than quiz_load_db. It creates two independent sets of 100 synthetic enrolled students, quizzes and attempts, plus two local CSV files containing test-only credentials. Keep that CSV and the measured JTL logs out of Git. Do not share your MySQL password.

In a second PowerShell window, keep the application running and run from docs/testing:

```powershell
Set-Location docs/testing
jmeter -n -t performance.jmx -l performance.jtl -e -o performance-report
jmeter -n -t submit.jmx -l submit.jtl -e -o submit-report
Set-Location ../..
$env:DB_NAME = "quiz_load_db"
python docs/testing/verify_load_test.py
```

Set the same database connection variables here as for the application. If previous output exists, use a fresh test database and fresh output paths. The HTML report directory must be empty before JMeter writes its report. Do not reset an existing real database.

## Test design

- Performance: 100 session-isolated threads log in, then each repeats navigation and saves a valid option five times. Measure all 1,000 navigation and autosave responses; logins are excluded from the percentile. Require each sample to succeed and at least 95% within 2 seconds.
- Concurrency: each of 100 unique students has one previously expired attempt. Cookie Manager retains the student's authenticated session. The synchronizing timer releases the 100 submissions together. The expected HTTP status is 302 and the database must show all 100 of the designated attempts graded with a submit time. Fail if requests are missing or unsuccessful.
- The development server currently uses threaded=False and the database Singleton is shared. Failures in stress testing must be recorded and sent to Mohamed for the connection/server portion. Do not claim a pass based on unit tests.
- Mobile: use DevTools responsive view at 360x800, verify admin course form/table, instructor dashboard, bank, builder, accommodations, accounts, notifications and analytics. Check that the page itself does not scroll horizontally; buttons are at least 44px high. Mohamed verifies taking a quiz, as specified by NFR3. Capture actual screenshots under docs/testing, including the viewport dimensions.

## Evidence after test

Save the actual JMeter summary report, graph/screenshots, terminal verification output and 360px screenshots. Record hardware, Python/MySQL/JMeter versions, exact tested commit, sample count, 95th percentile, error count and recorded graded attempts. A failed run is valid evidence; do not fabricate screenshots or metrics.
