from flask import Flask
from controllers.auth_controller import auth_bp

from controllers.enrollment_controller import enrollment_bp

from controllers.attempt_controller import attempt_bp
from controllers.grading_controller import grading_bp

app = Flask(__name__)

app.register_blueprint(auth_bp)

app.register_blueprint(enrollment_bp)

app.register_blueprint(attempt_bp)
app.register_blueprint(grading_bp)


@app.route("/")
def home():
    return """
    <h1>Online Quiz &amp; Auto-Grading System</h1>
    """


if __name__ == "__main__":
    app.run(debug=True, threaded=False)
