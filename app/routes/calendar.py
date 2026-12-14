import calendar as pycal
from datetime import date
from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.event import PersonalEvent
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.wishlist import WishlistItem
from app.utils.helpers import parse_date

calendar_bp = Blueprint("calendar", __name__, url_prefix="/calendar")


def _get_day_activities(user_id: int, target_date: date) -> dict:
    events = (
        PersonalEvent.query.filter_by(user_id=user_id, event_date=target_date)
        .order_by(PersonalEvent.event_time.asc(), PersonalEvent.created_at.asc())
        .all()
    )
    journals = (
        JournalEntry.query.filter_by(user_id=user_id, entry_date=target_date)
        .order_by(JournalEntry.created_at.desc())
        .all()
    )
    wishlists = (
        WishlistItem.query.filter_by(user_id=user_id, target_date=target_date)
        .order_by(WishlistItem.priority.asc())
        .all()
    )
    mood = MoodEntry.query.filter_by(user_id=user_id, entry_date=target_date).first()
    return {
        "events": events,
        "journals": journals,
        "wishlists": wishlists,
        "mood": mood,
    }


@calendar_bp.route("/")
@login_required
def index():
    today = date.today()
    year = request.args.get("year", type=int) or today.year
    month = request.args.get("month", type=int) or today.month
    if month < 1 or month > 12:
        month = today.month
    if year < 1970 or year > 2100:
        year = today.year

    selected_date = parse_date(request.args.get("selected"))
    if not selected_date:
        selected_date = today if (today.year == year and today.month == month) else date(year, month, 1)

    cal = pycal.Calendar(firstweekday=6)
    month_weeks = cal.monthdatescalendar(year, month)
    month_start = date(year, month, 1)
    month_end = date(year, month, pycal.monthrange(year, month)[1])

    events = (
        PersonalEvent.query.filter(
            PersonalEvent.user_id == current_user.id,
            PersonalEvent.event_date >= month_start,
            PersonalEvent.event_date <= month_end,
        )
        .order_by(PersonalEvent.event_time.asc())
        .all()
    )
    journals = JournalEntry.query.filter(
        JournalEntry.user_id == current_user.id,
        JournalEntry.entry_date >= month_start,
        JournalEntry.entry_date <= month_end,
    ).all()
    wishlists = WishlistItem.query.filter(
        WishlistItem.user_id == current_user.id,
        WishlistItem.target_date.isnot(None),
        WishlistItem.target_date >= month_start,
        WishlistItem.target_date <= month_end,
    ).all()
    moods = MoodEntry.query.filter(
        MoodEntry.user_id == current_user.id,
        MoodEntry.entry_date >= month_start,
        MoodEntry.entry_date <= month_end,
    ).all()

    events_map: dict[date, list[PersonalEvent]] = {}
    for ev in events:
        events_map.setdefault(ev.event_date, []).append(ev)

    journals_map: dict[date, list[JournalEntry]] = {}
    for j in journals:
        journals_map.setdefault(j.entry_date, []).append(j)

    wishlists_map: dict[date, list[WishlistItem]] = {}
    for w in wishlists:
        wishlists_map.setdefault(w.target_date, []).append(w)

    moods_map: dict[date, MoodEntry] = {m.entry_date: m for m in moods}

    selected_activities = _get_day_activities(current_user.id, selected_date)

    prev_month = 12 if month == 1 else month - 1
    prev_year = year - 1 if month == 1 else year
    next_month = 1 if month == 12 else month + 1
    next_year = year + 1 if month == 12 else year

    return render_template(
        "calendar/index.html",
        year=year,
        month=month,
        month_name=pycal.month_name[month],
        today=today,
        selected_date=selected_date,
        month_weeks=month_weeks,
        events_map=events_map,
        journals_map=journals_map,
        wishlists_map=wishlists_map,
        moods_map=moods_map,
        selected_activities=selected_activities,
        event_categories=PersonalEvent.CATEGORIES,
        color_tags=PersonalEvent.COLOR_TAGS,
        mood_meta=MoodEntry.MOOD_META,
        prev_year=prev_year,
        prev_month=prev_month,
        next_year=next_year,
        next_month=next_month,
    )


@calendar_bp.route("/day/<date_str>")
@login_required
def day_details(date_str: str):
    target_date = parse_date(date_str)
    if not target_date:
        return jsonify({"ok": False, "error": "Invalid date format."}), 400

    activities = _get_day_activities(current_user.id, target_date)
    return jsonify({
        "ok": True,
        "date": target_date.isoformat(),
        "formatted_date": target_date.strftime("%A, %B %d, %Y"),
        "events": [
            {
                "id": ev.id,
                "title": ev.title,
                "description": ev.description or "",
                "event_date": ev.event_date.isoformat(),
                "event_time": ev.event_time or "",
                "category": ev.category,
                "color_tag": ev.color_tag,
                "is_completed": ev.is_completed,
            }
            for ev in activities["events"]
        ],
        "journals": [
            {
                "id": j.id,
                "title": j.title,
                "mood": j.mood,
                "excerpt": j.content[:110] + ("..." if len(j.content) > 110 else ""),
                "url": url_for("journal.detail", entry_id=j.id),
            }
            for j in activities["journals"]
        ],
        "wishlists": [
            {
                "id": w.id,
                "name": w.name,
                "status": w.status,
                "priority": w.priority,
                "estimated_price": float(w.estimated_price or 0),
                "url": url_for("wishlist.index"),
            }
            for w in activities["wishlists"]
        ],
        "mood": (
            {
                "mood": activities["mood"].mood,
                "emoji": activities["mood"].emoji,
                "intensity": activities["mood"].intensity,
                "note": activities["mood"].note or "",
            }
            if activities["mood"]
            else None
        ),
    })


@calendar_bp.route("/events/add", methods=["POST"])
@login_required
def add_event():
    title = (request.form.get("title") or "").strip()
    description = (request.form.get("description") or "").strip() or None
    event_date = parse_date(request.form.get("event_date"))
    event_time = (request.form.get("event_time") or "").strip()[:10] or None
    category = request.form.get("category") or "Personal"
    color_tag = request.form.get("color_tag") or "lavender"

    if not title or len(title) > 160:
        flash("Please enter an event title (max 160 characters).", "error")
        return redirect(url_for("calendar.index"))
    if not event_date:
        flash("Please choose a valid date for the event.", "error")
        return redirect(url_for("calendar.index"))
    if category not in PersonalEvent.CATEGORIES:
        category = "Personal"
    if color_tag not in PersonalEvent.COLOR_TAGS:
        color_tag = "lavender"

    ev = PersonalEvent(
        user_id=current_user.id,
        title=title,
        description=description,
        event_date=event_date,
        event_time=event_time,
        category=category,
        color_tag=color_tag,
    )
    db.session.add(ev)
    db.session.commit()
    flash(f'Event "{ev.title}" added to your calendar!', "success")
    return redirect(
        url_for(
            "calendar.index",
            year=event_date.year,
            month=event_date.month,
            selected=event_date.isoformat(),
        )
    )


@calendar_bp.route("/events/<int:event_id>/edit", methods=["POST"])
@login_required
def edit_event(event_id: int):
    ev = PersonalEvent.query.filter_by(
        id=event_id, user_id=current_user.id
    ).first_or_404()

    title = (request.form.get("title") or "").strip()
    event_date = parse_date(request.form.get("event_date")) or ev.event_date
    category = request.form.get("category") or ev.category
    color_tag = request.form.get("color_tag") or ev.color_tag

    if not title or len(title) > 160:
        flash("Event title is required.", "error")
        return redirect(url_for("calendar.index", year=ev.event_date.year, month=ev.event_date.month, selected=ev.event_date.isoformat()))

    ev.title = title
    ev.description = (request.form.get("description") or "").strip() or None
    ev.event_date = event_date
    ev.event_time = (request.form.get("event_time") or "").strip()[:10] or None
    ev.category = category if category in PersonalEvent.CATEGORIES else ev.category
    ev.color_tag = color_tag if color_tag in PersonalEvent.COLOR_TAGS else ev.color_tag
    ev.is_completed = bool(request.form.get("is_completed"))

    db.session.commit()
    flash(f'Updated "{ev.title}".', "success")
    return redirect(
        url_for(
            "calendar.index",
            year=ev.event_date.year,
            month=ev.event_date.month,
            selected=ev.event_date.isoformat(),
        )
    )


@calendar_bp.route("/events/<int:event_id>/toggle", methods=["POST"])
@login_required
def toggle_event(event_id: int):
    ev = PersonalEvent.query.filter_by(
        id=event_id, user_id=current_user.id
    ).first_or_404()
    ev.is_completed = not ev.is_completed
    db.session.commit()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({"ok": True, "is_completed": ev.is_completed})
    return redirect(
        url_for(
            "calendar.index",
            year=ev.event_date.year,
            month=ev.event_date.month,
            selected=ev.event_date.isoformat(),
        )
    )


@calendar_bp.route("/events/<int:event_id>/delete", methods=["POST"])
@login_required
def delete_event(event_id: int):
    ev = PersonalEvent.query.filter_by(
        id=event_id, user_id=current_user.id
    ).first_or_404()
    ev_date = ev.event_date
    title = ev.title
    db.session.delete(ev)
    db.session.commit()
    flash(f'Deleted event "{title}".', "info")
    return redirect(
        url_for(
            "calendar.index",
            year=ev_date.year,
            month=ev_date.month,
            selected=ev_date.isoformat(),
        )
    )
