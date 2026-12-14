from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.user import User, UserSettings
from app.utils.helpers import seed_user_defaults
from app.utils.uploads import delete_uploaded_image, save_uploaded_image

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")

ACCENT_OPTIONS = {
    "dusty_rose": {"label": "Dusty Rose", "hex": "#D8A6A6", "soft": "#EFDADA"},
    "sage_green": {"label": "Sage Green", "hex": "#8FA987", "soft": "#DCE5D5"},
    "lavender": {"label": "Soft Lavender", "hex": "#A996C4", "soft": "#E7DFF0"},
    "cocoa_brown": {"label": "Cocoa Brown", "hex": "#746052", "soft": "#E8DFD7"},
    "soft_blush": {"label": "Blush Petal", "hex": "#CE8E96", "soft": "#F4DFDF"},
}


@settings_bp.route("/")
@login_required
def index():
    seed_user_defaults(current_user.id)
    user_settings = current_user.settings
    return render_template(
        "settings/index.html",
        user_settings=user_settings,
        accent_options=ACCENT_OPTIONS,
    )


@settings_bp.route("/profile", methods=["POST"])
@login_required
def update_profile():
    display_name = (request.form.get("display_name") or "").strip()
    username = (request.form.get("username") or "").strip().lower()
    email = (request.form.get("email") or "").strip().lower()
    bio = (request.form.get("bio") or "").strip() or None

    if not display_name or len(display_name) > 80:
        flash("Display name is required (max 80 characters).", "error")
        return redirect(url_for("settings.index"))
    if not username or len(username) < 3 or len(username) > 50 or not username.replace("_", "").isalnum():
        flash("Username must be 3–50 alphanumeric or underscore characters.", "error")
        return redirect(url_for("settings.index"))
    if not email or "@" not in email:
        flash("Please enter a valid email address.", "error")
        return redirect(url_for("settings.index"))

    dup_user = User.query.filter(
        User.username == username, User.id != current_user.id
    ).first()
    if dup_user:
        flash("That username is already taken.", "error")
        return redirect(url_for("settings.index"))

    dup_email = User.query.filter(
        User.email == email, User.id != current_user.id
    ).first()
    if dup_email:
        flash("That email address is already in use.", "error")
        return redirect(url_for("settings.index"))

    try:
        new_avatar = save_uploaded_image(request.files.get("profile_picture"), "avatars")
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("settings.index"))

    current_user.display_name = display_name
    current_user.username = username
    current_user.email = email
    current_user.bio = bio[:300] if bio else None

    if request.form.get("remove_avatar") == "1" and not new_avatar:
        delete_uploaded_image(current_user.profile_picture)
        current_user.profile_picture = None
    elif new_avatar:
        delete_uploaded_image(current_user.profile_picture)
        current_user.profile_picture = new_avatar

    db.session.commit()
    flash("Your profile has been updated.", "success")
    return redirect(url_for("settings.index"))


@settings_bp.route("/preferences", methods=["POST"])
@login_required
def update_preferences():
    seed_user_defaults(current_user.id)
    user_settings = current_user.settings

    theme_mode = request.form.get("theme_mode") or "light"
    accent_color = request.form.get("accent_color") or "dusty_rose"
    currency_symbol = (request.form.get("currency_symbol") or "$").strip()[:8] or "$"
    reminder_time = (request.form.get("reminder_time") or "20:00").strip()[:10] or "20:00"

    if theme_mode in UserSettings.THEME_MODES:
        user_settings.theme_mode = theme_mode
    if accent_color in ACCENT_OPTIONS:
        user_settings.accent_color = accent_color

    user_settings.currency_symbol = currency_symbol
    user_settings.daily_reminder_enabled = bool(request.form.get("daily_reminder_enabled"))
    user_settings.weekly_summary_enabled = bool(request.form.get("weekly_summary_enabled"))
    user_settings.reminder_time = reminder_time

    db.session.commit()
    flash("Theme & notification preferences saved!", "success")
    return redirect(url_for("settings.index"))


@settings_bp.route("/password", methods=["POST"])
@login_required
def change_password():
    current_pw = request.form.get("current_password") or ""
    new_pw = request.form.get("new_password") or ""
    confirm_pw = request.form.get("confirm_password") or ""

    if not current_user.check_password(current_pw):
        flash("Your current password is incorrect.", "error")
        return redirect(url_for("settings.index"))
    if len(new_pw) < 6:
        flash("New password must be at least 6 characters.", "error")
        return redirect(url_for("settings.index"))
    if new_pw != confirm_pw:
        flash("New passwords do not match.", "error")
        return redirect(url_for("settings.index"))

    current_user.set_password(new_pw)
    db.session.commit()
    flash("Password changed successfully.", "success")
    return redirect(url_for("settings.index"))


@settings_bp.route("/theme-toggle", methods=["POST"])
@login_required
def toggle_theme():
    seed_user_defaults(current_user.id)
    user_settings = current_user.settings
    user_settings.theme_mode = "dark" if user_settings.theme_mode == "light" else "light"
    db.session.commit()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({"ok": True, "theme_mode": user_settings.theme_mode})
    return redirect(request.referrer or url_for("main.dashboard"))
