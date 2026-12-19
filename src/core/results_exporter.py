import csv
from io import StringIO


class ResultsExporter:
    """Adapt csv.writer to the quiz results export interface."""

    @staticmethod
    def safe_cell(value):
        if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value

    def export(self, rows):
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["Student ID", "Name", "Email", "Attempt", "Score",
                         "Total points", "Percent", "Submitted at"])
        for row in rows:
            writer.writerow([
                row["student_id"], self.safe_cell(row["name"]), self.safe_cell(row["email"]),
                row["attempt_number"], row["score"], row["total_points"],
                f'{row["percent"]:.2f}', row["submit_time"] or ""
            ])
        return output.getvalue()
