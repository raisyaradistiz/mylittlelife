import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse

from app.extensions import db
from app.models.collection import CollectionCategory
from app.models.user import UserSettings


def slugify(text: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9\s-]", "", text or "").strip().lower()
    return re.sub(r"[\s_-]+", "-", value) or "category"


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_decimal(value: str | None, default: str = "0.00") -> Decimal:
    if value is None or str(value).strip() == "":
        return Decimal(default)
    try:
        amount = Decimal(str(value).strip())
        if amount < 0:
            raise ValueError("Amount cannot be negative.")
        return amount.quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Please enter a valid non-negative number.") from exc


def is_safe_http_url(url: str | None) -> bool:
    if not url:
        return True
    parsed = urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def sanitize_url(url: str | None) -> str | None:
    if not url or not url.strip():
        return None
    cleaned = url.strip()
    if not is_safe_http_url(cleaned):
        raise ValueError("URLs must start with http:// or https://.")
    return cleaned


def get_greeting(hour: int | None = None) -> str:
    if hour is None:
        hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def seed_user_defaults(user_id: int) -> None:
    """Create default settings and collection categories for a new user."""
    if not UserSettings.query.filter_by(user_id=user_id).first():
        db.session.add(UserSettings(user_id=user_id))

    existing_names = {
        c.name for c in CollectionCategory.query.filter_by(user_id=user_id).all()
    }
    for cat in CollectionCategory.DEFAULT_CATEGORIES:
        if cat["name"] not in existing_names:
            db.session.add(
                CollectionCategory(
                    user_id=user_id,
                    name=cat["name"],
                    slug=slugify(cat["name"]),
                    icon=cat["icon"],
                    color=cat["color"],
                    is_default=True,
                )
            )
    db.session.commit()
