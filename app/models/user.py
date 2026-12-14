from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(80), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    profile_picture = db.Column(db.String(255), nullable=True)
    bio = db.Column(db.String(300), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    settings = db.relationship(
        "UserSettings",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    wishlist_items = db.relationship(
        "WishlistItem", back_populates="user", cascade="all, delete-orphan"
    )
    collection_categories = db.relationship(
        "CollectionCategory", back_populates="user", cascade="all, delete-orphan"
    )
    collection_items = db.relationship(
        "CollectionItem", back_populates="user", cascade="all, delete-orphan"
    )
    journal_entries = db.relationship(
        "JournalEntry", back_populates="user", cascade="all, delete-orphan"
    )
    mood_entries = db.relationship(
        "MoodEntry", back_populates="user", cascade="all, delete-orphan"
    )
    personal_events = db.relationship(
        "PersonalEvent", back_populates="user", cascade="all, delete-orphan"
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.username}>"


class UserSettings(db.Model):
    __tablename__ = "user_settings"

    THEME_MODES = ("light", "dark")
    ACCENT_COLORS = (
        "dusty_rose",
        "sage_green",
        "lavender",
        "cocoa_brown",
        "soft_blush",
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    theme_mode = db.Column(db.String(16), nullable=False, default="light")
    accent_color = db.Column(db.String(32), nullable=False, default="dusty_rose")
    daily_reminder_enabled = db.Column(db.Boolean, nullable=False, default=True)
    reminder_time = db.Column(db.String(10), nullable=False, default="20:00")
    weekly_summary_enabled = db.Column(db.Boolean, nullable=False, default=True)
    currency_symbol = db.Column(db.String(8), nullable=False, default="$")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="settings")

    def __repr__(self) -> str:
        return f"<UserSettings user={self.user_id} theme={self.theme_mode}>"


@login_manager.user_loader
def load_user(user_id: str):
    if not user_id:
        return None
    return db.session.get(User, int(user_id))
