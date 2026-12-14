from app.extensions import db
from app.models.user import utc_now


class JournalEntry(db.Model):
    __tablename__ = "journal_entries"

    MOODS = ("Happy", "Excited", "Calm", "Grateful", "Sad", "Tired", "Anxious")

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(180), nullable=False)
    content = db.Column(db.Text, nullable=False)
    entry_date = db.Column(db.Date, nullable=False, index=True)
    mood = db.Column(db.String(24), nullable=False, default="Calm", index=True)
    tags = db.Column(db.String(255), nullable=True)
    location = db.Column(db.String(120), nullable=True)
    is_favorite = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="journal_entries")
    photos = db.relationship(
        "JournalPhoto",
        back_populates="entry",
        cascade="all, delete-orphan",
        order_by="JournalPhoto.sort_order.asc(), JournalPhoto.id.asc()",
    )

    @property
    def tag_list(self) -> list[str]:
        if not self.tags:
            return []
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    def __repr__(self) -> str:
        return f"<JournalEntry {self.title}>"


class JournalPhoto(db.Model):
    __tablename__ = "journal_photos"

    id = db.Column(db.Integer, primary_key=True)
    journal_id = db.Column(
        db.Integer,
        db.ForeignKey("journal_entries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_path = db.Column(db.String(255), nullable=False)
    caption = db.Column(db.String(200), nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    entry = db.relationship("JournalEntry", back_populates="photos")

    def __repr__(self) -> str:
        return f"<JournalPhoto {self.image_path}>"
