import os
from flask_wtf.csrf import CSRFProtect
from flask import Flask, flash, jsonify, redirect, request, url_for
from flask_login import LoginManager
from flask_migrate import Migrate
from sqlalchemy import event
from werkzeug.exceptions import HTTPException
from models import db, User
from routes import bp as main_bp
from tickets import bp as ticket_bp
from auth import bp as auth_bp

migrate = Migrate()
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


def database_url():
    """DATABASE_URL (PostgreSQL) when set; SQLite only for local development."""
    url = os.environ.get("DATABASE_URL", "").strip()
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):  # use the psycopg2 driver from requirements.txt
            url = "postgresql+psycopg2://" + url[len(prefix):]
    return url or "sqlite:///students.db"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url()
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
    if test_config:
        app.config.update(test_config)

    if not app.config["SECRET_KEY"]:
        if not app.testing:
            raise RuntimeError("SECRET_KEY is not set.")
        app.config["SECRET_KEY"] = "test-only-key"

    CSRFProtect(app)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(ticket_bp)

    @app.errorhandler(HTTPException)
    def api_error(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": error.description}), error.code
        return error

    with app.app_context():
        if db.engine.dialect.name == "sqlite":
            @event.listens_for(db.engine, "connect")
            def enable_foreign_keys(connection, _):
                cursor = connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
        if app.testing:
            db.create_all()
    return app


if __name__ == "__main__":
    create_app().run(debug=True)
