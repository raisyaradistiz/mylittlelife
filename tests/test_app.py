import io
import os
from datetime import date

import pytest
from PIL import Image

from app import create_app
from app.extensions import db
from app.models import (
    CollectionCategory,
    CollectionItem,
    JournalEntry,
    JournalPhoto,
    MoodEntry,
    PersonalEvent,
    User,
    UserSettings,
    WishlistItem,
)


def make_test_image_bytes(color=(216, 166, 166)) -> io.BytesIO:
    buf = io.BytesIO()
    img = Image.new("RGB", (32, 32), color=color)
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


@pytest.fixture
def app(tmp_path):
    app = create_app("testing")
    app.config["UPLOAD_FOLDER"] = str(tmp_path / "uploads")
    for sub in ("avatars", "wishlist", "collections", "journal"):
        os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], sub), exist_ok=True)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register_and_login(client, username="clara", email="clara@example.com", password="password123"):
    res = client.post(
        "/auth/register",
        data={
            "username": username,
            "email": email,
            "display_name": username.title(),
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    return res


def test_auth_and_default_seeding(client, app):
    res = register_and_login(client)
    assert b"Good" in res.data
    assert b"Clara" in res.data

    with app.app_context():
        user = User.query.filter_by(username="clara").first()
        assert user is not None
        assert user.settings is not None
        cats = CollectionCategory.query.filter_by(user_id=user.id).all()
        assert len(cats) == 7

    # Logout and login again
    res = client.post("/auth/logout", follow_redirects=True)
    assert res.status_code == 200
    assert b"Welcome back" in res.data

    res = client.post(
        "/auth/login",
        data={"identifier": "clara@example.com", "password": "password123"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Clara" in res.data


def test_wishlist_crud_filters_and_upload(client, app):
    register_and_login(client)

    res = client.post(
        "/wishlist/add",
        data={
            "name": "Ceramic Matcha Set",
            "description": "Handmade cream glaze",
            "category": "Home & Cozy",
            "estimated_price": "80.00",
            "saved_amount": "20.00",
            "priority": "High",
            "status": "Saving",
            "target_date": "2026-12-25",
            "is_favorite": "1",
            "image_file": (make_test_image_bytes(), "matcha.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Ceramic Matcha Set" in res.data

    with app.app_context():
        item = WishlistItem.query.filter_by(name="Ceramic Matcha Set").first()
        assert item is not None
        assert item.progress_percent == 25
        item_id = item.id

    # Progress update -> auto mark Purchased when saved >= estimated_price
    res = client.post(
        f"/wishlist/{item_id}/progress",
        data={"action": "add_savings", "amount": "60.00"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    with app.app_context():
        item = db.session.get(WishlistItem, item_id)
        assert item.status == "Purchased"
        assert item.progress_percent == 100

    # Edit
    res = client.post(
        f"/wishlist/{item_id}/edit",
        data={
            "name": "Artisan Matcha Set",
            "category": "Home & Cozy",
            "estimated_price": "90.00",
            "saved_amount": "90.00",
            "priority": "Medium",
            "status": "Purchased",
        },
        follow_redirects=True,
    )
    assert b"Artisan Matcha Set" in res.data

    # Filter & List view
    res = client.get("/wishlist/?q=Artisan&status=Purchased&view=list")
    assert res.status_code == 200
    assert b"Artisan Matcha Set" in res.data

    # Toggle favorite
    res = client.post(
        f"/wishlist/{item_id}/favorite",
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert res.json["ok"] is True

    # Delete
    res = client.post(f"/wishlist/{item_id}/delete", follow_redirects=True)
    assert res.status_code == 200
    with app.app_context():
        assert db.session.get(WishlistItem, item_id) is None


def test_collections_and_custom_categories(client, app):
    register_and_login(client)

    # Create custom category
    res = client.post(
        "/collections/categories/add",
        data={"name": "Art & Museums", "icon": "palette", "color": "lavender"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Art &amp; Museums" in res.data or b"Art & Museums" in res.data

    with app.app_context():
        cat = CollectionCategory.query.filter_by(name="Art & Museums").first()
        assert cat is not None
        cat_id = cat.id

    # Add collection item
    res = client.post(
        "/collections/add",
        data={
            "title": "Sunflowers Study",
            "subtitle": "Cozy Gallery",
            "category_id": str(cat_id),
            "description": "Warm yellow oil painting",
            "personal_notes": "Loved the brushwork.",
            "rating": "5",
            "is_favorite": "1",
            "cover_image": (make_test_image_bytes(), "cover.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Sunflowers Study" in res.data
    assert b"Loved the brushwork." in res.data

    with app.app_context():
        item = CollectionItem.query.filter_by(title="Sunflowers Study").first()
        assert item is not None
        item_id = item.id

    # Edit item
    res = client.post(
        f"/collections/{item_id}/edit",
        data={
            "title": "Sunflowers Study II",
            "category_id": str(cat_id),
            "rating": "4",
        },
        follow_redirects=True,
    )
    assert b"Sunflowers Study II" in res.data

    # Delete item & custom category
    client.post(f"/collections/{item_id}/delete", follow_redirects=True)
    client.post(f"/collections/categories/{cat_id}/delete", follow_redirects=True)
    with app.app_context():
        assert db.session.get(CollectionItem, item_id) is None
        assert db.session.get(CollectionCategory, cat_id) is None


def test_journal_multi_photos_views_and_random(client, app):
    register_and_login(client)

    res = client.post(
        "/journal/new",
        data={
            "title": "Rainy Bakery Morning",
            "content": "Drank warm chamomile tea while listening to rain.",
            "entry_date": "2026-12-10",
            "mood": "Calm",
            "tags": "cozy, tea, rain",
            "location": "Corner Bakery",
            "is_favorite": "1",
            "photos": [
                (make_test_image_bytes(), "tea1.png"),
                (make_test_image_bytes((220, 229, 213)), "tea2.png"),
            ],
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Rainy Bakery Morning" in res.data

    with app.app_context():
        entry = JournalEntry.query.filter_by(title="Rainy Bakery Morning").first()
        assert entry is not None
        assert len(entry.photos) == 2
        entry_id = entry.id
        first_photo_id = entry.photos[0].id

    # Edit & remove 1 photo
    res = client.post(
        f"/journal/{entry_id}/edit",
        data={
            "title": "Rainy Bakery Morning (Updated)",
            "content": "Updated reflection.",
            "entry_date": "2026-12-10",
            "mood": "Grateful",
            "delete_photo_ids": [str(first_photo_id)],
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    with app.app_context():
        entry = db.session.get(JournalEntry, entry_id)
        assert len(entry.photos) == 1
        assert entry.mood == "Grateful"

    # Views & random endpoint
    for view in ("scrapbook", "timeline", "calendar"):
        assert client.get(f"/journal/?view={view}").status_code == 200

    rand_res = client.get("/journal/random?format=json")
    assert rand_res.status_code == 200
    assert rand_res.json["ok"] is True

    # Delete entry
    client.post(f"/journal/{entry_id}/delete", follow_redirects=True)
    with app.app_context():
        assert db.session.get(JournalEntry, entry_id) is None


def test_calendar_events_and_mood_and_settings_and_search(client, app):
    register_and_login(client)

    today_str = date.today().isoformat()
    # Add event
    res = client.post(
        "/calendar/events/add",
        data={
            "title": "Botanical Garden Walk",
            "event_date": today_str,
            "event_time": "10:30",
            "category": "Self-Care",
            "description": "Bring film camera",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Botanical Garden Walk" in res.data

    with app.app_context():
        ev = PersonalEvent.query.filter_by(title="Botanical Garden Walk").first()
        assert ev is not None
        ev_id = ev.id

    # Day JSON endpoint
    day_res = client.get(f"/calendar/day/{today_str}")
    assert day_res.status_code == 200
    assert len(day_res.json["events"]) == 1

    # Toggle complete & edit event
    client.post(f"/calendar/events/{ev_id}/toggle")
    with app.app_context():
        assert db.session.get(PersonalEvent, ev_id).is_completed is True

    # Log & upsert mood
    client.post(
        "/mood/log",
        data={"entry_date": today_str, "mood": "Happy", "intensity": "4", "note": "Sunny walk"},
        follow_redirects=True,
    )
    client.post(
        "/mood/log",
        data={"entry_date": today_str, "mood": "Grateful", "intensity": "5", "note": "Updated mood"},
        follow_redirects=True,
    )
    with app.app_context():
        moods = MoodEntry.query.all()
        assert len(moods) == 1
        assert moods[0].mood == "Grateful"

    # Global search
    search_res = client.get("/search?q=Botanical")
    assert search_res.status_code == 200
    assert b"Botanical Garden Walk" in search_res.data

    # Settings: preferences & profile
    client.post(
        "/settings/preferences",
        data={
            "theme_mode": "dark",
            "accent_color": "sage_green",
            "currency_symbol": "€",
            "reminder_time": "21:00",
            "daily_reminder_enabled": "1",
        },
        follow_redirects=True,
    )
    with app.app_context():
        settings = UserSettings.query.first()
        assert settings.theme_mode == "dark"
        assert settings.accent_color == "sage_green"
        assert settings.currency_symbol == "€"

    # Dashboard reflects real DB stats
    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert b"Grateful" in dash.data


def test_cross_user_isolation(client, app):
    register_and_login(client, username="alice", email="alice@example.com")
    client.post(
        "/wishlist/add",
        data={"name": "Alice Secret Item", "estimated_price": "50"},
        follow_redirects=True,
    )
    with app.app_context():
        item_id = WishlistItem.query.filter_by(name="Alice Secret Item").first().id

    client.post("/auth/logout")
    register_and_login(client, username="bob", email="bob@example.com")

    res = client.post(f"/wishlist/{item_id}/delete")
    assert res.status_code == 404
    with app.app_context():
        assert db.session.get(WishlistItem, item_id) is not None
