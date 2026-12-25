import time
from flask import Blueprint, request, render_template, redirect, flash, current_app, session
from flask_login import login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User

bp = Blueprint("auth", __name__)
attempts = {}

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        t, ip = time.time(), request.remote_addr
        attempts[ip] = [x for x in attempts.get(ip, []) if t - x < 300] + [t]
        if len(attempts[ip]) > 10:
            flash("Too many attempts. Wait 5 minutes.")
        elif user and check_password_hash(user.password, request.form.get("password", "")):
            login_user(user, remember="remember" in request.form)
            return redirect("/")
        else:
            flash("Wrong email or password.")
    return render_template("auth.html", stage="login")

@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not email or "@" not in email:
            flash("Enter a valid email address.")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists. Please sign in.")
        elif len(username) < 2 or User.query.filter_by(username=username).first():
            flash("Choose a unique username with at least 2 characters.")
        elif len(password) < 8:
            flash("Use a password with at least 8 characters.")
        else:
            user = User(email=email, username=username,
                        password=generate_password_hash(password), quota=current_app.config["QUOTA"],
                        email_verified=True)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            return redirect("/")
    return render_template("auth.html", stage="register")

@bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect("/login")
