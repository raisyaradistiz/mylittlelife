from app.extensions import db
from app.models.user import utc_now


class MoodEntry(db.Model):
    __tablename__ = "mood_entries"
    __table_args__ = (
        db.UniqueConstraint("user_id", "entry_date", name="uq_mood_user_date"),
    )

    MOOD_META = {
        "Happy": {"emoji": "😊", "icon": "smile", "color": "#F3D6B6", "badge": "bg-amber-soft"},
        "Excited": {"emoji": "✨", "icon": "sparkles", "color": "#EFDADA", "badge": "bg-pink-soft"},
        "Calm": {"emoji": "🌿", "icon": "leaf", "color": "#DCE5D5", "badge": "bg-sage-soft"},
        "Grateful": {"emoji": "🤍", "icon": "heart", "color": "#E7DFF0", "badge": "bg-lavender-soft"},
        "Sad": {"emoji": "🌧️", "icon": "cloud-rain", "color": "#D9E2EC", "badge": "bg-slate-soft"},
        "Tired": {"emoji": "🌙", "icon": "moon", "color": "#E6DDD6", "badge": "bg-cream-soft"},
        "Anxious": {"emoji": "🫧", "icon": "wind", "color": "#EED6D3", "badge": "bg-rose-soft"},
    }
    MOODS = tuple(MOOD_META.keys())

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    entry_date = db.Column(db.Date, nullable=False, index=True)
    mood = db.Column(db.String(24), nullable=False)
    intensity = db.Column(db.Integer, nullable=False, default=3)
    note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="mood_entries")

    @property
    def emoji(self) -> str:
        return self.MOOD_META.get(self.mood, {}).get("emoji", "🌿")

    def __repr__(self) -> str:
        return f"<MoodEntry {self.entry_date} {self.mood}>"
