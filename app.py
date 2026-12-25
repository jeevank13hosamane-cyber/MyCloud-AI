import os, secrets
from sqlalchemy import inspect, text
from flask import Flask, request, session, abort
from flask_login import LoginManager
from config import Config
from models import db, User
from routes import auth, files

def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    db.init_app(app)
    login = LoginManager(app)
    login.login_view = "auth.login"
    login.user_loader(lambda i: db.session.get(User, int(i)))

    def csrf_token():
        session.setdefault("csrf", secrets.token_hex(16))
        return session["csrf"]
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf", "")
            if not session.get("csrf") or not secrets.compare_digest(sent.encode(), session["csrf"].encode()):
                abort(400)

    app.register_blueprint(auth.bp)
    app.register_blueprint(files.bp)
    os.makedirs(app.config["STORAGE"], exist_ok=True)
    with app.app_context():
        db.create_all()
        columns = {column["name"] for column in inspect(db.engine).get_columns("user")}
        if "email_verified" not in columns:
            with db.engine.begin() as connection:
                connection.execute(text("ALTER TABLE user ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT 0"))
        if "username" not in columns:
            with db.engine.begin() as connection:
                connection.execute(text("ALTER TABLE user ADD COLUMN username VARCHAR(80)"))
        file_columns = {column["name"] for column in inspect(db.engine).get_columns("file")}
        if "favorite" not in file_columns:
            with db.engine.begin() as connection:
                connection.execute(text("ALTER TABLE file ADD COLUMN favorite BOOLEAN NOT NULL DEFAULT 0"))
    return app

if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
