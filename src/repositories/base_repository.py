from core.db_singleton import DatabaseConnection


class BaseRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def fetch_one(self, sql, params=()):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(sql, params)
        row = cursor.fetchone()
        cursor.close()
        return row

    def fetch_all(self, sql, params=()):
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        cursor.close()
        return rows

    def execute(self, sql, params=()):
        cursor = self.db.cursor()
        cursor.execute(sql, params)
        new_id = cursor.lastrowid
        cursor.close()
        return new_id
