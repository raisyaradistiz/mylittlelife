from urllib.parse import urljoin, urlparse
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.models.user import User
from app.utils.helpers import seed_user_defaults

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _is_safe_next_url(target: str | None) -> bool:
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ("http", "https") and ref_url.netloc == test_url.netloc


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip().lower()
        email = (request.form.get("email") or "").strip().lower()
        display_name = (request.form.get("display_name") or "").strip()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        errors = []
        if not username or len(username) < 3 or len(username) > 50 or not username.replace("_", "").isalnum():
            errors.append("Username must be 3–50 alphanumeric or underscore characters.")
        if not email or "@" not in email or "." not in email.split("@")[-1]:
            errors.append("Please enter a valid email address.")
        if not display_name or len(display_name) > 80:
            errors.append("Display name is required (max 80 characters).")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters long.")
        if password != confirm_password:
            errors.append("Passwords do not match.")

        if not errors:
            if User.query.filter_by(username=username).first():
                errors.append("That username is already taken.")
            if User.query.filter_by(email=email).first():
                errors.append("An account with that email already exists.")

        if errors:
            for err in errors:
                flash(err, "error")
            return render_template(
                "auth/register.html",
                form_data={
                    "username": username,
                    "email": email,
                    "display_name": display_name,
                },
            ), 400

        user = User(
            username=username,
            email=email,
            display_name=display_name,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        seed_user_defaults(user.id)
        login_user(user)
        flash(f"Welcome to My Little Life, {user.display_name}!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/register.html", form_data={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        identifier = (request.form.get("identifier") or "").strip().lower()
        password = request.form.get("password") or ""
        remember = bool(request.form.get("remember"))

        if not identifier or not password:
            flash("Please enter both your username/email and password.", "error")
            return render_template("auth/login.html", identifier=identifier), 400

        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()

        if not user or not user.check_password(password):
            flash("Invalid username/email or password.", "error")
            return render_template("auth/login.html", identifier=identifier), 401

        login_user(user, remember=remember)
        flash(f"Welcome back, {user.display_name}.", "success")

        next_url = request.args.get("next")
        if next_url and _is_safe_next_url(next_url):
            return redirect(next_url)
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", identifier="")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out. See you soon!", "info")
    return redirect(url_for("auth.login"))
