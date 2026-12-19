"""Report measured NFR1 and NFR5 results from real JMeter CSV logs."""
import csv
import math
from pathlib import Path
from seed_load_test import connection

root = Path(__file__).resolve().parent


def samples(name, labels):
    with (root / name).open(encoding="utf-8-sig", newline="") as f:
        return [row for row in csv.DictReader(f) if row["label"] in labels]


def main():
    performance = samples("performance.jtl", {"Quiz navigation", "Auto-save"})
    elapsed = sorted(int(r["elapsed"]) for r in performance)
    within = sum(t <= 2000 for t in elapsed)
    p95 = elapsed[math.ceil(.95 * len(elapsed)) - 1] if elapsed else None
    rate = within / len(elapsed) if elapsed else 0
    perf_ok = len(elapsed) == 1000 and rate >= .95 and all(r["success"] == "true" for r in performance)
    print(f"NFR1 samples={len(elapsed)} within_2s={rate:.2%} p95_ms={p95} pass={perf_ok}")

    submissions = samples("submit.jtl", {"Submit expired attempt"})
    conn = connection()
    cur = conn.cursor()
    cur.execute("""
    SELECT COUNT(*), SUM(a.status='graded' AND a.submit_time IS NOT NULL)
    FROM attempts a JOIN quizzes q ON q.id=a.quiz_id
    WHERE q.title='Load submit'
    """)
    count, graded = cur.fetchone()
    cur.close()
    conn.close()
    submit_ok = len(submissions) == 100 and all(
        r["success"] == "true" and r["responseCode"] == "302" for r in submissions
    ) and count == graded == 100
    print(f"NFR5 requests={len(submissions)} recorded={count} graded={graded} pass={submit_ok}")
    raise SystemExit(0 if perf_ok and submit_ok else 1)


if __name__ == "__main__":
    main()
