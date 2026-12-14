from app.extensions import db
from app.models.user import utc_now


class CollectionCategory(db.Model):
    __tablename__ = "collection_categories"
    __table_args__ = (
        db.UniqueConstraint("user_id", "name", name="uq_collection_category_user_name"),
    )

    DEFAULT_CATEGORIES = [
        {"name": "Books", "icon": "book-open", "color": "soft_pink"},
        {"name": "Movies & Series", "icon": "clapperboard", "color": "lavender"},
        {"name": "Music", "icon": "music", "color": "sage_green"},
        {"name": "Places to Visit", "icon": "map-pin", "color": "dusty_rose"},
        {"name": "Favorite Cafes", "icon": "coffee", "color": "cocoa_brown"},
        {"name": "Recipes", "icon": "utensils", "color": "sage_green"},
        {"name": "Other Favorites", "icon": "sparkles", "color": "lavender"},
    ]

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(80), nullable=False)
    slug = db.Column(db.String(90), nullable=False)
    icon = db.Column(db.String(40), nullable=False, default="sparkles")
    color = db.Column(db.String(32), nullable=False, default="soft_pink")
    is_default = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="collection_categories")
    items = db.relationship(
        "CollectionItem",
        back_populates="category",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<CollectionCategory {self.name}>"


class CollectionItem(db.Model):
    __tablename__ = "collection_items"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("collection_categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(160), nullable=False)
    subtitle = db.Column(db.String(160), nullable=True)
    description = db.Column(db.Text, nullable=True)
    personal_notes = db.Column(db.Text, nullable=True)
    rating = db.Column(db.Integer, nullable=True)
    cover_image = db.Column(db.String(255), nullable=True)
    external_url = db.Column(db.String(500), nullable=True)
    is_favorite = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="collection_items")
    category = db.relationship("CollectionCategory", back_populates="items")

    def __repr__(self) -> str:
        return f"<CollectionItem {self.title}>"
