from app.extensions import db
from app.models.user import utc_now


class QuestBadge(db.Model):
    __tablename__ = "quest_badges"
    __table_args__ = (
        db.UniqueConstraint("user_id", "quest_key", "week_start", name="uq_badge_user_quest_week"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    quest_key = db.Column(db.String(40), nullable=False)
    week_start = db.Column(db.Date, nullable=False)
    title = db.Column(db.String(80), nullable=False)
    earned_at = db.Column(db.DateTime, nullable=False, default=utc_now)
