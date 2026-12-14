from decimal import Decimal
from app.extensions import db
from app.models.user import utc_now


class WishlistItem(db.Model):
    __tablename__ = "wishlist_items"

    PRIORITIES = ("Low", "Medium", "High")
    STATUSES = ("Want to Buy", "Saving", "Purchased")
    CATEGORIES = (
        "Fashion & Accessories",
        "Home & Cozy",
        "Books & Stationery",
        "Tech & Gadgets",
        "Beauty & Self-Care",
        "Experiences & Travel",
        "Lifestyle",
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(140), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(60), nullable=False, default="Lifestyle")
    estimated_price = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    saved_amount = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    priority = db.Column(db.String(16), nullable=False, default="Medium")
    status = db.Column(db.String(24), nullable=False, default="Want to Buy", index=True)
    target_date = db.Column(db.Date, nullable=True, index=True)
    image_path = db.Column(db.String(255), nullable=True)
    image_url = db.Column(db.String(500), nullable=True)
    product_link = db.Column(db.String(500), nullable=True)
    is_favorite = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="wishlist_items")

    @property
    def display_image(self) -> str | None:
        if self.image_path:
            return self.image_path
        if self.image_url:
            return self.image_url
        return None

    @property
    def progress_percent(self) -> int:
        price = float(self.estimated_price or 0)
        saved = float(self.saved_amount or 0)
        if self.status == "Purchased":
            return 100
        if price <= 0:
            return 0
        return min(100, max(0, int(round((saved / price) * 100))))

    @property
    def remaining_amount(self) -> float:
        price = float(self.estimated_price or 0)
        saved = float(self.saved_amount or 0)
        return max(0.0, price - saved)

    def __repr__(self) -> str:
        return f"<WishlistItem {self.name}>"
