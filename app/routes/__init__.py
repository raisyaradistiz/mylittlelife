from app.routes.auth import auth_bp
from app.routes.main import main_bp
from app.routes.wishlist import wishlist_bp
from app.routes.collections import collections_bp
from app.routes.journal import journal_bp
from app.routes.calendar import calendar_bp
from app.routes.mood import mood_bp
from app.routes.settings import settings_bp

__all__ = [
    "auth_bp",
    "main_bp",
    "wishlist_bp",
    "collections_bp",
    "journal_bp",
    "calendar_bp",
    "mood_bp",
    "settings_bp",
]
