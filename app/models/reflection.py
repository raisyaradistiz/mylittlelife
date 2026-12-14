from app.extensions import db
from app.models.user import utc_now


class MonthlyReflection(db.Model):
    __tablename__ = "monthly_reflections"
    __table_args__ = (
        db.UniqueConstraint("user_id", "month_key", name="uq_reflection_user_month"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    month_key = db.Column(db.String(7), nullable=False)
    reflection = db.Column(db.Text, nullable=False, default="")
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

