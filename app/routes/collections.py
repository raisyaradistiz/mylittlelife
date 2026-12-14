from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from app.extensions import db
from app.models.collection import CollectionCategory, CollectionItem
from app.utils.helpers import sanitize_url, slugify
from app.utils.uploads import delete_uploaded_image, save_uploaded_image

collections_bp = Blueprint("collections", __name__, url_prefix="/collections")


@collections_bp.route("/")
@login_required
def index():
    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id", type=int)
    favorites_only = request.args.get("favorites") == "1"
    min_rating = request.args.get("min_rating", type=int)

    categories = (
        CollectionCategory.query.filter_by(user_id=current_user.id)
        .order_by(CollectionCategory.is_default.desc(), CollectionCategory.name.asc())
        .all()
    )

    counts_rows = (
        db.session.query(CollectionItem.category_id, func.count(CollectionItem.id))
        .filter(CollectionItem.user_id == current_user.id)
        .group_by(CollectionItem.category_id)
        .all()
    )
    category_counts = {cat_id: cnt for cat_id, cnt in counts_rows}

    query = CollectionItem.query.filter_by(user_id=current_user.id)
    if q:
        pat = f"%{q}%"
        query = query.filter(
            or_(
                CollectionItem.title.ilike(pat),
                CollectionItem.subtitle.ilike(pat),
                CollectionItem.description.ilike(pat),
                CollectionItem.personal_notes.ilike(pat),
            )
        )
    if category_id:
        query = query.filter(CollectionItem.category_id == category_id)
    if favorites_only:
        query = query.filter(CollectionItem.is_favorite == True)  # noqa: E712
    if min_rating:
        query = query.filter(CollectionItem.rating >= min_rating)

    items = query.order_by(CollectionItem.created_at.desc()).all()
    total_items = sum(category_counts.values())

    return render_template(
        "collections/index.html",
        items=items,
        categories=categories,
        category_counts=category_counts,
        total_items=total_items,
        filters={
            "q": q,
            "category_id": category_id,
            "favorites": favorites_only,
            "min_rating": min_rating,
        },
    )


@collections_bp.route("/add", methods=["POST"])
@login_required
def add_item():
    title = (request.form.get("title") or "").strip()
    category_id = request.form.get("category_id", type=int)
    subtitle = (request.form.get("subtitle") or "").strip() or None
    description = (request.form.get("description") or "").strip() or None
    personal_notes = (request.form.get("personal_notes") or "").strip() or None
    rating = request.form.get("rating", type=int)
    is_favorite = bool(request.form.get("is_favorite"))

    if not title or len(title) > 160:
        flash("Please provide a title (max 160 characters).", "error")
        return redirect(url_for("collections.index"))

    category = CollectionCategory.query.filter_by(
        id=category_id, user_id=current_user.id
    ).first()
    if not category:
        flash("Please choose a valid collection category.", "error")
        return redirect(url_for("collections.index"))

    if rating is not None and (rating < 1 or rating > 5):
        rating = None

    try:
        external_url = sanitize_url(request.form.get("external_url"))
        cover_image = save_uploaded_image(request.files.get("cover_image"), "collections")
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("collections.index"))

    item = CollectionItem(
        user_id=current_user.id,
        category_id=category.id,
        title=title,
        subtitle=subtitle[:160] if subtitle else None,
        description=description,
        personal_notes=personal_notes,
        rating=rating,
        cover_image=cover_image,
        external_url=external_url,
        is_favorite=is_favorite,
    )
    db.session.add(item)
    db.session.commit()
    flash(f'Added "{item.title}" to {category.name}.', "success")
    return redirect(url_for("collections.detail", item_id=item.id))


@collections_bp.route("/<int:item_id>")
@login_required
def detail(item_id: int):
    item = CollectionItem.query.filter_by(
        id=item_id, user_id=current_user.id
    ).first_or_404()
    categories = (
        CollectionCategory.query.filter_by(user_id=current_user.id)
        .order_by(CollectionCategory.is_default.desc(), CollectionCategory.name.asc())
        .all()
    )
    related_items = (
        CollectionItem.query.filter(
            CollectionItem.user_id == current_user.id,
            CollectionItem.category_id == item.category_id,
            CollectionItem.id != item.id,
        )
        .order_by(CollectionItem.created_at.desc())
        .limit(4)
        .all()
    )
    return render_template(
        "collections/detail.html",
        item=item,
        categories=categories,
        related_items=related_items,
    )


@collections_bp.route("/<int:item_id>/edit", methods=["POST"])
@login_required
def edit_item(item_id: int):
    item = CollectionItem.query.filter_by(
        id=item_id, user_id=current_user.id
    ).first_or_404()

    title = (request.form.get("title") or "").strip()
    category_id = request.form.get("category_id", type=int)
    if not title or len(title) > 160:
        flash("Title is required (max 160 characters).", "error")
        return redirect(url_for("collections.detail", item_id=item.id))

    category = CollectionCategory.query.filter_by(
        id=category_id, user_id=current_user.id
    ).first()
    if not category:
        flash("Please choose a valid category.", "error")
        return redirect(url_for("collections.detail", item_id=item.id))

    rating = request.form.get("rating", type=int)
    if rating is not None and (rating < 1 or rating > 5):
        rating = None

    try:
        external_url = sanitize_url(request.form.get("external_url"))
        new_cover = save_uploaded_image(request.files.get("cover_image"), "collections")
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("collections.detail", item_id=item.id))

    item.title = title
    item.category_id = category.id
    subtitle = (request.form.get("subtitle") or "").strip() or None
    item.subtitle = subtitle[:160] if subtitle else None
    item.description = (request.form.get("description") or "").strip() or None
    item.personal_notes = (request.form.get("personal_notes") or "").strip() or None
    item.rating = rating
    item.external_url = external_url
    item.is_favorite = bool(request.form.get("is_favorite"))

    if request.form.get("remove_cover") == "1" and not new_cover:
        delete_uploaded_image(item.cover_image)
        item.cover_image = None
    elif new_cover:
        delete_uploaded_image(item.cover_image)
        item.cover_image = new_cover

    db.session.commit()
    flash(f'Updated "{item.title}".', "success")
    return redirect(url_for("collections.detail", item_id=item.id))


@collections_bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_item(item_id: int):
    item = CollectionItem.query.filter_by(
        id=item_id, user_id=current_user.id
    ).first_or_404()
    title = item.title
    delete_uploaded_image(item.cover_image)
    db.session.delete(item)
    db.session.commit()
    flash(f'Deleted "{title}" from your collections.', "info")
    return redirect(url_for("collections.index"))


@collections_bp.route("/<int:item_id>/favorite", methods=["POST"])
@login_required
def toggle_favorite(item_id: int):
    item = CollectionItem.query.filter_by(
        id=item_id, user_id=current_user.id
    ).first_or_404()
    item.is_favorite = not item.is_favorite
    db.session.commit()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({"ok": True, "is_favorite": item.is_favorite})
    return redirect(request.referrer or url_for("collections.detail", item_id=item.id))


@collections_bp.route("/categories/add", methods=["POST"])
@login_required
def add_category():
    name = (request.form.get("name") or "").strip()
    icon = (request.form.get("icon") or "sparkles").strip()[:40]
    color = (request.form.get("color") or "soft_pink").strip()[:32]

    if not name or len(name) > 80:
        flash("Category name is required (max 80 characters).", "error")
        return redirect(url_for("collections.index"))

    existing = CollectionCategory.query.filter(
        CollectionCategory.user_id == current_user.id,
        func.lower(CollectionCategory.name) == name.lower(),
    ).first()
    if existing:
        flash("You already have a collection category with that name.", "error")
        return redirect(url_for("collections.index"))

    category = CollectionCategory(
        user_id=current_user.id,
        name=name,
        slug=slugify(name),
        icon=icon,
        color=color,
        is_default=False,
    )
    db.session.add(category)
    db.session.commit()
    flash(f'Created custom category "{category.name}".', "success")
    return redirect(url_for("collections.index", category_id=category.id))


@collections_bp.route("/categories/<int:cat_id>/delete", methods=["POST"])
@login_required
def delete_category(cat_id: int):
    category = CollectionCategory.query.filter_by(
        id=cat_id, user_id=current_user.id
    ).first_or_404()
    if category.is_default:
        flash("Default collection categories cannot be deleted.", "error")
        return redirect(url_for("collections.index"))

    for item in category.items:
        delete_uploaded_image(item.cover_image)

    name = category.name
    db.session.delete(category)
    db.session.commit()
    flash(f'Deleted category "{name}".', "info")
    return redirect(url_for("collections.index"))
