import calendar as pycal
import random
from datetime import date, datetime
from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from app.extensions import db
from app.models.journal import JournalEntry, JournalPhoto
from app.models.mood import MoodEntry
from app.utils.helpers import parse_date
from app.utils.uploads import delete_uploaded_image, save_uploaded_image

journal_bp = Blueprint("journal", __name__, url_prefix="/journal")


@journal_bp.route("/")
@login_required
def index():
    q = (request.args.get("q") or "").strip()
    mood = (request.args.get("mood") or "").strip()
    tag = (request.args.get("tag") or "").strip()
    date_from_raw = request.args.get("date_from")
    date_to_raw = request.args.get("date_to")
    favorites_only = request.args.get("favorites") == "1"
    view_mode = request.args.get("view", "scrapbook")
    if view_mode not in ("scrapbook", "timeline", "calendar"):
        view_mode = "scrapbook"

    date_from = parse_date(date_from_raw)
    date_to = parse_date(date_to_raw)

    query = JournalEntry.query.filter_by(user_id=current_user.id)
    if q:
        pat = f"%{q}%"
        query = query.filter(
            or_(
                JournalEntry.title.ilike(pat),
                JournalEntry.content.ilike(pat),
                JournalEntry.tags.ilike(pat),
                JournalEntry.location.ilike(pat),
            )
        )
    if mood:
        query = query.filter(JournalEntry.mood == mood)
    if tag:
        query = query.filter(JournalEntry.tags.ilike(f"%{tag}%"))
    if date_from:
        query = query.filter(JournalEntry.entry_date >= date_from)
    if date_to:
        query = query.filter(JournalEntry.entry_date <= date_to)
    if favorites_only:
        query = query.filter(JournalEntry.is_favorite == True)  # noqa: E712

    entries = query.order_by(
        JournalEntry.entry_date.desc(), JournalEntry.created_at.desc()
    ).all()

    # Collect unique tags across user's journal
    all_entries = JournalEntry.query.filter_by(user_id=current_user.id).all()
    tag_set = set()
    for entry in all_entries:
        for t in entry.tag_list:
            tag_set.add(t)
    all_tags = sorted(tag_set, key=str.lower)

    # Random throwback memory
    throwback = random.choice(all_entries) if all_entries else None

    # Calendar view metadata
    today = date.today()
    cal_year = request.args.get("year", type=int) or today.year
    cal_month = request.args.get("month", type=int) or today.month
    if cal_month < 1 or cal_month > 12:
        cal_month = today.month

    cal = pycal.Calendar(firstweekday=6)
    month_weeks = cal.monthdatescalendar(cal_year, cal_month)
    month_start = date(cal_year, cal_month, 1)
    month_end = date(cal_year, cal_month, pycal.monthrange(cal_year, cal_month)[1])

    entries_by_date: dict[date, list[JournalEntry]] = {}
    for entry in all_entries:
        if month_start <= entry.entry_date <= month_end:
            entries_by_date.setdefault(entry.entry_date, []).append(entry)

    prev_month = 12 if cal_month == 1 else cal_month - 1
    prev_year = cal_year - 1 if cal_month == 1 else cal_year
    next_month = 1 if cal_month == 12 else cal_month + 1
    next_year = cal_year + 1 if cal_month == 12 else cal_year

    return render_template(
        "journal/index.html",
        entries=entries,
        moods=JournalEntry.MOODS,
        mood_meta=MoodEntry.MOOD_META,
        all_tags=all_tags,
        throwback=throwback,
        total_memories=len(all_entries),
        filters={
            "q": q,
            "mood": mood,
            "tag": tag,
            "date_from": date_from_raw or "",
            "date_to": date_to_raw or "",
            "favorites": favorites_only,
            "view": view_mode,
        },
        calendar_data={
            "year": cal_year,
            "month": cal_month,
            "month_name": pycal.month_name[cal_month],
            "weeks": month_weeks,
            "entries_by_date": entries_by_date,
            "prev_year": prev_year,
            "prev_month": prev_month,
            "next_year": next_year,
            "next_month": next_month,
            "today": today,
        },
    )


@journal_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_entry():
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        content = (request.form.get("content") or "").strip()
        entry_date = parse_date(request.form.get("entry_date")) or date.today()
        mood = request.form.get("mood") or "Calm"
        tags = (request.form.get("tags") or "").strip() or None
        location = (request.form.get("location") or "").strip() or None
        is_favorite = bool(request.form.get("is_favorite"))

        if not title or len(title) > 180:
            flash("Please give your memory a title (max 180 characters).", "error")
            return render_template(
                "journal/form.html",
                entry=None,
                moods=JournalEntry.MOODS,
                mood_meta=MoodEntry.MOOD_META,
                today=date.today().isoformat(),
            ), 400
        if not content:
            flash("Please write something for your memory journal entry.", "error")
            return render_template(
                "journal/form.html",
                entry=None,
                moods=JournalEntry.MOODS,
                mood_meta=MoodEntry.MOOD_META,
                today=date.today().isoformat(),
            ), 400
        if mood not in JournalEntry.MOODS:
            mood = "Calm"

        files = request.files.getlist("photos")
        saved_paths: list[str] = []
        try:
            for file in files:
                if file and file.filename:
                    path = save_uploaded_image(file, "journal")
                    if path:
                        saved_paths.append(path)
        except ValueError as exc:
            for path in saved_paths:
                delete_uploaded_image(path)
            flash(str(exc), "error")
            return render_template(
                "journal/form.html",
                entry=None,
                moods=JournalEntry.MOODS,
                mood_meta=MoodEntry.MOOD_META,
                today=date.today().isoformat(),
            ), 400

        entry = JournalEntry(
            user_id=current_user.id,
            title=title,
            content=content,
            entry_date=entry_date,
            mood=mood,
            tags=tags[:255] if tags else None,
            location=location[:120] if location else None,
            is_favorite=is_favorite,
        )
        db.session.add(entry)
        db.session.flush()

        for idx, path in enumerate(saved_paths):
            db.session.add(
                JournalPhoto(
                    journal_id=entry.id,
                    user_id=current_user.id,
                    image_path=path,
                    sort_order=idx,
                )
            )

        db.session.commit()
        flash("Memory saved to your scrapbook!", "success")
        return redirect(url_for("journal.detail", entry_id=entry.id))

    default_date = request.args.get("date") or date.today().isoformat()
    return render_template(
        "journal/form.html",
        entry=None,
        moods=JournalEntry.MOODS,
        mood_meta=MoodEntry.MOOD_META,
        today=default_date,
    )


@journal_bp.route("/<int:entry_id>")
@login_required
def detail(entry_id: int):
    entry = JournalEntry.query.filter_by(
        id=entry_id, user_id=current_user.id
    ).first_or_404()
    return render_template(
        "journal/detail.html",
        entry=entry,
        mood_meta=MoodEntry.MOOD_META,
    )


@journal_bp.route("/<int:entry_id>/edit", methods=["GET", "POST"])
@login_required
def edit_entry(entry_id: int):
    entry = JournalEntry.query.filter_by(
        id=entry_id, user_id=current_user.id
    ).first_or_404()

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        content = (request.form.get("content") or "").strip()
        entry_date = parse_date(request.form.get("entry_date")) or entry.entry_date
        mood = request.form.get("mood") or entry.mood
        tags = (request.form.get("tags") or "").strip() or None
        location = (request.form.get("location") or "").strip() or None
        is_favorite = bool(request.form.get("is_favorite"))

        if not title or len(title) > 180 or not content:
            flash("Both title and memory content are required.", "error")
            return render_template(
                "journal/form.html",
                entry=entry,
                moods=JournalEntry.MOODS,
                mood_meta=MoodEntry.MOOD_META,
                today=entry.entry_date.isoformat(),
            ), 400

        if mood not in JournalEntry.MOODS:
            mood = entry.mood

        files = request.files.getlist("photos")
        new_paths: list[str] = []
        try:
            for file in files:
                if file and file.filename:
                    path = save_uploaded_image(file, "journal")
                    if path:
                        new_paths.append(path)
        except ValueError as exc:
            for path in new_paths:
                delete_uploaded_image(path)
            flash(str(exc), "error")
            return render_template(
                "journal/form.html",
                entry=entry,
                moods=JournalEntry.MOODS,
                mood_meta=MoodEntry.MOOD_META,
                today=entry.entry_date.isoformat(),
            ), 400

        # Delete selected existing photos
        delete_photo_ids = request.form.getlist("delete_photo_ids")
        if delete_photo_ids:
            for pid_raw in delete_photo_ids:
                try:
                    pid = int(pid_raw)
                except ValueError:
                    continue
                photo = JournalPhoto.query.filter_by(
                    id=pid, journal_id=entry.id, user_id=current_user.id
                ).first()
                if photo:
                    delete_uploaded_image(photo.image_path)
                    db.session.delete(photo)

        entry.title = title
        entry.content = content
        entry.entry_date = entry_date
        entry.mood = mood
        entry.tags = tags[:255] if tags else None
        entry.location = location[:120] if location else None
        entry.is_favorite = is_favorite

        next_order = len(entry.photos)
        for idx, path in enumerate(new_paths):
            db.session.add(
                JournalPhoto(
                    journal_id=entry.id,
                    user_id=current_user.id,
                    image_path=path,
                    sort_order=next_order + idx,
                )
            )

        db.session.commit()
        flash("Your memory was updated.", "success")
        return redirect(url_for("journal.detail", entry_id=entry.id))

    return render_template(
        "journal/form.html",
        entry=entry,
        moods=JournalEntry.MOODS,
        mood_meta=MoodEntry.MOOD_META,
        today=entry.entry_date.isoformat(),
    )


@journal_bp.route("/<int:entry_id>/delete", methods=["POST"])
@login_required
def delete_entry(entry_id: int):
    entry = JournalEntry.query.filter_by(
        id=entry_id, user_id=current_user.id
    ).first_or_404()
    for photo in entry.photos:
        delete_uploaded_image(photo.image_path)
    title = entry.title
    db.session.delete(entry)
    db.session.commit()
    flash(f'Deleted memory "{title}".', "info")
    return redirect(url_for("journal.index"))


@journal_bp.route("/<int:entry_id>/favorite", methods=["POST"])
@login_required
def toggle_favorite(entry_id: int):
    entry = JournalEntry.query.filter_by(
        id=entry_id, user_id=current_user.id
    ).first_or_404()
    entry.is_favorite = not entry.is_favorite
    db.session.commit()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({"ok": True, "is_favorite": entry.is_favorite})
    return redirect(request.referrer or url_for("journal.detail", entry_id=entry.id))


@journal_bp.route("/random")
@login_required
def random_memory():
    entries = JournalEntry.query.filter_by(user_id=current_user.id).all()
    if not entries:
        if request.args.get("format") == "json":
            return jsonify({"ok": False, "message": "No memories yet."}), 404
        flash("Write your first memory to unlock Memory Throwback!", "info")
        return redirect(url_for("journal.index"))

    chosen = random.choice(entries)
    if request.args.get("format") == "json":
        return jsonify({
            "ok": True,
            "id": chosen.id,
            "title": chosen.title,
            "entry_date": chosen.entry_date.strftime("%b %d, %Y"),
            "mood": chosen.mood,
            "excerpt": chosen.content[:140] + ("..." if len(chosen.content) > 140 else ""),
            "url": url_for("journal.detail", entry_id=chosen.id),
        })
    return redirect(url_for("journal.detail", entry_id=chosen.id))
