from collections import Counter
from datetime import date, timedelta
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.mood import MoodEntry
from app.utils.helpers import parse_date

mood_bp = Blueprint("mood", __name__, url_prefix="/mood")


def _build_distribution(entries: list[MoodEntry]) -> list[dict]:
    total = len(entries)
    counts = Counter(e.mood for e in entries)
    result = []
    for mood_name, meta in MoodEntry.MOOD_META.items():
        count = counts.get(mood_name, 0)
        pct = round((count / total) * 100) if total > 0 else 0
        result.append(
            {
                "mood": mood_name,
                "emoji": meta["emoji"],
                "color": meta["color"],
                "count": count,
                "percent": pct,
            }
        )
    return result


@mood_bp.route("/")
@login_required
def index():
    today = date.today()
    week_start = today - timedelta(days=6)
    month_start = today - timedelta(days=29)

    today_entry = MoodEntry.query.filter_by(
        user_id=current_user.id, entry_date=today
    ).first()

    all_entries = (
        MoodEntry.query.filter_by(user_id=current_user.id)
        .order_by(MoodEntry.entry_date.desc())
        .all()
    )

    weekly_entries = [e for e in all_entries if week_start <= e.entry_date <= today]
    monthly_entries = [e for e in all_entries if month_start <= e.entry_date <= today]

    period = request.args.get("period", "month")
    if period not in ("week", "month", "all"):
        period = "month"

    if period == "week":
        dist_entries = weekly_entries
    elif period == "all":
        dist_entries = all_entries
    else:
        dist_entries = monthly_entries

    distribution = _build_distribution(dist_entries)

    # Weekly 7-day strip
    weekly_map = {e.entry_date: e for e in weekly_entries}
    weekly_days = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        weekly_days.append({"date": d, "entry": weekly_map.get(d)})

    top_weekly_mood = (
        Counter(e.mood for e in weekly_entries).most_common(1)[0][0]
        if weekly_entries
        else None
    )
    top_monthly_mood = (
        Counter(e.mood for e in monthly_entries).most_common(1)[0][0]
        if monthly_entries
        else None
    )

    return render_template(
        "mood/index.html",
        today=today,
        today_entry=today_entry,
        entries=all_entries,
        mood_meta=MoodEntry.MOOD_META,
        moods=MoodEntry.MOODS,
        weekly_days=weekly_days,
        weekly_count=len(weekly_entries),
        monthly_count=len(monthly_entries),
        top_weekly_mood=top_weekly_mood,
        top_monthly_mood=top_monthly_mood,
        distribution=distribution,
        period=period,
    )


@mood_bp.route("/log", methods=["POST"])
@login_required
def log_mood():
    entry_date = parse_date(request.form.get("entry_date")) or date.today()
    mood = request.form.get("mood") or ""
    intensity = request.form.get("intensity", type=int) or 3
    note = (request.form.get("note") or "").strip() or None

    if mood not in MoodEntry.MOODS:
        flash("Please select a valid mood.", "error")
        return redirect(url_for("mood.index"))

    intensity = max(1, min(5, intensity))

    existing = MoodEntry.query.filter_by(
        user_id=current_user.id, entry_date=entry_date
    ).first()
    if existing:
        existing.mood = mood
        existing.intensity = intensity
        existing.note = note
        flash(f"Updated mood check-in for {entry_date.strftime('%b %d, %Y')}.", "success")
    else:
        entry = MoodEntry(
            user_id=current_user.id,
            entry_date=entry_date,
            mood=mood,
            intensity=intensity,
            note=note,
        )
        db.session.add(entry)
        flash(f"Logged {mood} mood for {entry_date.strftime('%b %d, %Y')}!", "success")

    db.session.commit()
    return redirect(url_for("mood.index"))


@mood_bp.route("/<int:entry_id>/edit", methods=["POST"])
@login_required
def edit_mood(entry_id: int):
    entry = MoodEntry.query.filter_by(
        id=entry_id, user_id=current_user.id
    ).first_or_404()

    mood = request.form.get("mood") or entry.mood
    intensity = request.form.get("intensity", type=int) or entry.intensity
    note = (request.form.get("note") or "").strip() or None

    if mood not in MoodEntry.MOODS:
        flash("Invalid mood selected.", "error")
        return redirect(url_for("mood.index"))

    entry.mood = mood
    entry.intensity = max(1, min(5, intensity))
    entry.note = note
    db.session.commit()
    flash("Mood entry updated.", "success")
    return redirect(url_for("mood.index"))


@mood_bp.route("/<int:entry_id>/delete", methods=["POST"])
@login_required
def delete_mood(entry_id: int):
    entry = MoodEntry.query.filter_by(
        id=entry_id, user_id=current_user.id
    ).first_or_404()
    db.session.delete(entry)
    db.session.commit()
    flash("Mood entry removed.", "info")
    return redirect(url_for("mood.index"))
