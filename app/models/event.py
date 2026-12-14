from app.extensions import db
from app.models.user import utc_now


class PersonalEvent(db.Model):
    __tablename__ = "personal_events"

    CATEGORIES = ("Personal", "Self-Care", "Social", "Reminder", "Goal")
    COLOR_TAGS = ("dusty_rose", "sage_green", "lavender", "soft_pink", "cocoa_brown")

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=True)
    event_date = db.Column(db.Date, nullable=False, index=True)
    event_time = db.Column(db.String(10), nullable=True)
    category = db.Column(db.String(32), nullable=False, default="Personal")
    color_tag = db.Column(db.String(32), nullable=False, default="lavender")
    is_completed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="personal_events")

    def __repr__(self) -> str:
        return f"<PersonalEvent {self.title} on {self.event_date}>"
