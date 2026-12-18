import os
from flask import Flask, flash, jsonify, redirect, request, url_for
from flask_login import LoginManager
from models import db, User
from routes import bp as main_bp
from auth import bp as auth_bp

login_manager = LoginManager()
login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@login_manager.unauthorized_handler
def unauthorized():
    if request.path.startswith("/api/"):
        return jsonify({"error": "Authentication required."}), 401
    flash("Please log in to continue.", "error")
    return redirect(url_for("auth.login", next=request.path))


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///students.db"
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    login_manager.init_app(app)
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)

    with app.app_context():
        db.create_all()
    return app


if __name__ == "__main__":
    create_app().run(debug=True)
