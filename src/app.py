import os
from flask import Flask
from config import config_by_name
from core.db_singleton import DatabaseConnection
from controllers.auth_controller import auth_bp
from controllers.quiz_controller import quiz_bp
from controllers.accommodation_controller import accommodation_bp
from controllers.question_controller import question_bp
from controllers.enrollment_controller import enrollment_bp
from controllers.attempt_controller import attempt_bp
from controllers.grading_controller import grading_bp
from controllers.analytics_controller import analytics_bp
from controllers.admin_controller import admin_bp
from controllers.notification_controller import notification_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(accommodation_bp)
    app.register_blueprint(enrollment_bp)
    app.register_blueprint(attempt_bp)
    app.register_blueprint(grading_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(question_bp)
    app.register_blueprint(notification_bp)


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    DatabaseConnection.init_app(app)

    register_blueprints(app)

    @app.route("/")
    def home():
        return """
        <h1>Online Quiz &amp; Auto-Grading System</h1>
        <p><a href='/login'>Login</a> | <a href='/register'>Register</a></p>
        """

    return app


if __name__ == "__main__":
    app = create_app(os.environ.get("APP_CONFIG", "development"))
    app.run(
        host=os.environ.get("FLASK_HOST", "127.0.0.1"),
        port=int(os.environ.get("FLASK_PORT", "5000")),
        debug=app.config["DEBUG"],
        threaded=False
    )
