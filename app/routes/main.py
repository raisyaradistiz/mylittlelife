import calendar as pycal
import random
from datetime import date, datetime, timedelta
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from app.extensions import db
from app.models.collection import CollectionCategory, CollectionItem
from app.models.event import PersonalEvent
from app.models.journal import JournalEntry, JournalPhoto
from app.models.mood import MoodEntry
from app.models.reflection import MonthlyReflection
from app.models.quest import QuestBadge
from app.models.wishlist import WishlistItem
from app.utils.helpers import get_greeting

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    if not current_user.is_authenticated:
        return render_template("landing.html")
    return redirect(url_for("main.dashboard"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    today = date.today()
    now = datetime.now()
    greeting = get_greeting(now.hour)

    # Small weekly quests use activities the user already records.
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    mood_quest_count = MoodEntry.query.filter(
        MoodEntry.user_id == current_user.id,
        MoodEntry.entry_date >= week_start,
        MoodEntry.entry_date <= week_end,
    ).count()
    memory_quest_count = JournalEntry.query.filter(
        JournalEntry.user_id == current_user.id,
        JournalEntry.entry_date >= week_start,
        JournalEntry.entry_date <= week_end,
    ).count()
    quests = [
        {"key": "mood_three", "title": "Check in with yourself", "detail": "Log your mood on 3 days", "progress": min(mood_quest_count, 3), "goal": 3, "badge": "Gentle Check-in", "href": url_for("mood.index")},
        {"key": "memory_one", "title": "Keep a little moment", "detail": "Save one journal memory", "progress": min(memory_quest_count, 1), "goal": 1, "badge": "Memory Keeper", "href": url_for("journal.create_entry")},
    ]
    for quest in quests:
        if quest["progress"] >= quest["goal"] and not QuestBadge.query.filter_by(
            user_id=current_user.id, quest_key=quest["key"], week_start=week_start
        ).first():
            db.session.add(QuestBadge(
                user_id=current_user.id, quest_key=quest["key"], week_start=week_start,
                title=quest["badge"],
            ))
    db.session.commit()
    for quest in quests:
        quest["complete"] = quest["progress"] >= quest["goal"]
    recent_badges = QuestBadge.query.filter_by(user_id=current_user.id).order_by(
        QuestBadge.earned_at.desc()
    ).limit(4).all()

    month_start = date(today.year, today.month, 1)
    next_month_start = (
        date(today.year + 1, 1, 1)
        if today.month == 12
        else date(today.year, today.month + 1, 1)
    )
    month_end = next_month_start - timedelta(days=1)
    month_key = today.strftime("%Y-%m")
    monthly_reflection = MonthlyReflection.query.filter_by(
        user_id=current_user.id, month_key=month_key
    ).first()
    month_recap = {
        "memories": JournalEntry.query.filter(
            JournalEntry.user_id == current_user.id,
            JournalEntry.entry_date >= month_start,
            JournalEntry.entry_date <= month_end,
        ).count(),
        "plans": PersonalEvent.query.filter(
            PersonalEvent.user_id == current_user.id,
            PersonalEvent.event_date >= month_start,
            PersonalEvent.event_date <= month_end,
        ).count(),
        "moods": MoodEntry.query.filter(
            MoodEntry.user_id == current_user.id,
            MoodEntry.entry_date >= month_start,
            MoodEntry.entry_date <= month_end,
        ).count(),
        "wishes_reached": WishlistItem.query.filter_by(
            user_id=current_user.id, status="Purchased"
        ).count(),
    }

    # Wishlist summary
    wishlist_all = (
        WishlistItem.query.filter_by(user_id=current_user.id)
        .order_by(WishlistItem.created_at.desc())
        .all()
    )
    wishlist_total = len(wishlist_all)
    wishlist_purchased = sum(1 for w in wishlist_all if w.status == "Purchased")
    wishlist_saving = sum(1 for w in wishlist_all if w.status == "Saving")
    wishlist_want = sum(1 for w in wishlist_all if w.status == "Want to Buy")
    total_estimated = sum(float(w.estimated_price or 0) for w in wishlist_all if w.status != "Purchased")
    total_saved = sum(float(w.saved_amount or 0) for w in wishlist_all if w.status != "Purchased")
    wishlist_progress_pct = (
        min(100, int(round((total_saved / total_estimated) * 100)))
        if total_estimated > 0
        else (100 if wishlist_purchased > 0 and wishlist_total == wishlist_purchased else 0)
    )

    # Collections summary
    collections_count = CollectionItem.query.filter_by(user_id=current_user.id).count()
    categories_count = CollectionCategory.query.filter_by(user_id=current_user.id).count()
    recent_collections = (
        CollectionItem.query.filter_by(user_id=current_user.id)
        .order_by(CollectionItem.created_at.desc())
        .limit(4)
        .all()
    )

    # Journal & memories summary
    memories_count = JournalEntry.query.filter_by(user_id=current_user.id).count()
    photos_count = JournalPhoto.query.filter_by(user_id=current_user.id).count()
    recent_memories = (
        JournalEntry.query.filter_by(user_id=current_user.id)
        .order_by(JournalEntry.entry_date.desc(), JournalEntry.created_at.desc())
        .limit(3)
        .all()
    )

    # Random memory throwback
    all_memory_ids = [
        row[0]
        for row in JournalEntry.query.with_entities(JournalEntry.id)
        .filter_by(user_id=current_user.id)
        .all()
    ]
    throwback_memory = None
    if all_memory_ids:
        chosen_id = random.choice(all_memory_ids)
        throwback_memory = JournalEntry.query.filter_by(
            id=chosen_id, user_id=current_user.id
        ).first()

    # Recent wishlist items
    recent_wishlist = wishlist_all[:4]

    # Today's mood & recent mood
    today_mood = MoodEntry.query.filter_by(
        user_id=current_user.id, entry_date=today
    ).first()

    # Mini calendar for current month
    cal = pycal.Calendar(firstweekday=6)  # Sunday first
    month_weeks = cal.monthdatescalendar(today.year, today.month)
    month_start = date(today.year, today.month, 1)
    last_day = pycal.monthrange(today.year, today.month)[1]
    month_end = date(today.year, today.month, last_day)

    month_journal_dates = {
        e.entry_date
        for e in JournalEntry.query.filter(
            JournalEntry.user_id == current_user.id,
            JournalEntry.entry_date >= month_start,
            JournalEntry.entry_date <= month_end,
        ).all()
    }
    month_event_dates = {
        ev.event_date
        for ev in PersonalEvent.query.filter(
            PersonalEvent.user_id == current_user.id,
            PersonalEvent.event_date >= month_start,
            PersonalEvent.event_date <= month_end,
        ).all()
    }
    month_target_dates = {
        w.target_date
        for w in wishlist_all
        if w.target_date and month_start <= w.target_date <= month_end
    }
    active_dates = month_journal_dates | month_event_dates | month_target_dates

    upcoming_events = (
        PersonalEvent.query.filter(
            PersonalEvent.user_id == current_user.id,
            PersonalEvent.event_date >= today,
            PersonalEvent.is_completed == False,  # noqa: E712
        )
        .order_by(PersonalEvent.event_date.asc(), PersonalEvent.event_time.asc())
        .limit(4)
        .all()
    )

    return render_template(
        "dashboard/index.html",
        greeting=greeting,
        today=today,
        stats={
            "wishlist_total": wishlist_total,
            "wishlist_purchased": wishlist_purchased,
            "wishlist_saving": wishlist_saving,
            "wishlist_want": wishlist_want,
            "total_estimated": total_estimated,
            "total_saved": total_saved,
            "wishlist_progress_pct": wishlist_progress_pct,
            "collections_count": collections_count,
            "categories_count": categories_count,
            "memories_count": memories_count,
            "photos_count": photos_count,
        },
        recent_wishlist=recent_wishlist,
        recent_collections=recent_collections,
        recent_memories=recent_memories,
        throwback_memory=throwback_memory,
        today_mood=today_mood,
        mood_meta=MoodEntry.MOOD_META,
        month_weeks=month_weeks,
        active_dates=active_dates,
        upcoming_events=upcoming_events,
        month_recap=month_recap,
        monthly_reflection=monthly_reflection,
        weekly_quests=quests,
        week_start=week_start,
        week_end=week_end,
        recent_badges=recent_badges,
    )


@main_bp.route("/dashboard/recap", methods=["POST"])
@login_required
def save_monthly_reflection():
    month_key = date.today().strftime("%Y-%m")
    reflection_text = (request.form.get("reflection") or "").strip()[:1500]
    if not reflection_text:
        flash("Add a few words to save your reflection.", "info")
        return redirect(url_for("main.dashboard", _anchor="little-life-recap"))

    reflection = MonthlyReflection.query.filter_by(
        user_id=current_user.id, month_key=month_key
    ).first()
    if reflection is None:
        reflection = MonthlyReflection(user_id=current_user.id, month_key=month_key)
        db.session.add(reflection)
    reflection.reflection = reflection_text
    db.session.commit()
    flash("Your little reflection has been saved.", "success")
    return redirect(url_for("main.dashboard", _anchor="little-life-recap"))


@main_bp.route("/search")
@login_required
def global_search():
    query = (request.args.get("q") or "").strip()
    wishlist_results = []
    collection_results = []
    journal_results = []
    event_results = []

    if query:
        like_pat = f"%{query}%"
        wishlist_results = (
            WishlistItem.query.filter(
                WishlistItem.user_id == current_user.id,
                or_(
                    WishlistItem.name.ilike(like_pat),
                    WishlistItem.description.ilike(like_pat),
                    WishlistItem.category.ilike(like_pat),
                ),
            )
            .order_by(WishlistItem.created_at.desc())
            .all()
        )
        collection_results = (
            CollectionItem.query.filter(
                CollectionItem.user_id == current_user.id,
                or_(
                    CollectionItem.title.ilike(like_pat),
                    CollectionItem.subtitle.ilike(like_pat),
                    CollectionItem.description.ilike(like_pat),
                    CollectionItem.personal_notes.ilike(like_pat),
                ),
            )
            .order_by(CollectionItem.created_at.desc())
            .all()
        )
        journal_results = (
            JournalEntry.query.filter(
                JournalEntry.user_id == current_user.id,
                or_(
                    JournalEntry.title.ilike(like_pat),
                    JournalEntry.content.ilike(like_pat),
                    JournalEntry.tags.ilike(like_pat),
                    JournalEntry.location.ilike(like_pat),
                ),
            )
            .order_by(JournalEntry.entry_date.desc())
            .all()
        )
        event_results = (
            PersonalEvent.query.filter(
                PersonalEvent.user_id == current_user.id,
                or_(
                    PersonalEvent.title.ilike(like_pat),
                    PersonalEvent.description.ilike(like_pat),
                    PersonalEvent.category.ilike(like_pat),
                ),
            )
            .order_by(PersonalEvent.event_date.desc())
            .all()
        )

    total_hits = (
        len(wishlist_results)
        + len(collection_results)
        + len(journal_results)
        + len(event_results)
    )

    return render_template(
        "search/results.html",
        query=query,
        total_hits=total_hits,
        wishlist_results=wishlist_results,
        collection_results=collection_results,
        journal_results=journal_results,
        event_results=event_results,
    )
