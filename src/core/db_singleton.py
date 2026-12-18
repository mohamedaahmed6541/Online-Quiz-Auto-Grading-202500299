import os
import mysql.connector
from mysql.connector import Error


class DatabaseConnection:
    _instance = None
    settings = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseConnection, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, "connection") or self.connection is None:
            self.connect()

    @classmethod
    def init_app(cls, app):
        cls.settings = {
            "host": app.config["DB_HOST"],
            "port": app.config["DB_PORT"],
            "user": app.config["DB_USER"],
            "password": app.config["DB_PASSWORD"],
            "database": app.config["DB_NAME"]
        }
        if cls._instance is not None:
            cls._instance.connection = None

    def get_settings(self):
        if DatabaseConnection.settings is not None:
            return DatabaseConnection.settings
        return {
            "host": os.environ.get("DB_HOST", "localhost"),
            "port": int(os.environ.get("DB_PORT", "3306")),
            "user": os.environ.get("DB_USER", "root"),
            "password": os.environ.get("DB_PASSWORD", ""),
            "database": os.environ.get("DB_NAME", "quiz_db")
        }

    def connect(self):
        settings = self.get_settings()
        try:
            self.connection = mysql.connector.connect(
                host=settings["host"],
                port=settings["port"],
                user=settings["user"],
                password=settings["password"],
                database=settings["database"],
                autocommit=True
            )
            print("Connected to MySQL")
        except Error as e:
            print("ERROR connecting to MySQL:", e)
            self.connection = None

    def get_connection(self):
        if self.connection is None or not self.connection.is_connected():
            self.connect()
        return self.connection
