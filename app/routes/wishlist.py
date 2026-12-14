from decimal import Decimal
from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import case, or_

from app.extensions import db
from app.models.wishlist import WishlistItem
from app.utils.helpers import parse_date, parse_decimal, sanitize_url
from app.utils.uploads import delete_uploaded_image, save_uploaded_image

wishlist_bp = Blueprint("wishlist", __name__, url_prefix="/wishlist")


@wishlist_bp.route("/")
@login_required
def index():
    q = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()
    status = (request.args.get("status") or "").strip()
    priority = (request.args.get("priority") or "").strip()
    favorites_only = request.args.get("favorites") == "1"
    sort = (request.args.get("sort") or "newest").strip()
    view_mode = request.args.get("view", "grid")
    if view_mode not in ("grid", "list"):
        view_mode = "grid"

    query = WishlistItem.query.filter_by(user_id=current_user.id)

    if q:
        pat = f"%{q}%"
        query = query.filter(
            or_(
                WishlistItem.name.ilike(pat),
                WishlistItem.description.ilike(pat),
                WishlistItem.category.ilike(pat),
            )
        )
    if category:
        query = query.filter(WishlistItem.category == category)
    if status:
        query = query.filter(WishlistItem.status == status)
    if priority:
        query = query.filter(WishlistItem.priority == priority)
    if favorites_only:
        query = query.filter(WishlistItem.is_favorite == True)  # noqa: E712

    if sort == "price_asc":
        query = query.order_by(WishlistItem.estimated_price.asc())
    elif sort == "price_desc":
        query = query.order_by(WishlistItem.estimated_price.desc())
    elif sort == "priority":
        priority_order = case(
            (WishlistItem.priority == "High", 1),
            (WishlistItem.priority == "Medium", 2),
            else_=3,
        )
        query = query.order_by(priority_order.asc(), WishlistItem.created_at.desc())
    elif sort == "target_date":
        query = query.order_by(
            case((WishlistItem.target_date.is_(None), 1), else_=0),
            WishlistItem.target_date.asc(),
        )
    else:
        query = query.order_by(WishlistItem.created_at.desc())

    items = query.all()

    # Overall statistics across all user items
    all_items = WishlistItem.query.filter_by(user_id=current_user.id).all()
    total_count = len(all_items)
    purchased_count = sum(1 for item in all_items if item.status == "Purchased")
    saving_count = sum(1 for item in all_items if item.status == "Saving")
    want_count = sum(1 for item in all_items if item.status == "Want to Buy")
    active_items = [item for item in all_items if item.status != "Purchased"]
    total_estimated = sum(float(item.estimated_price or 0) for item in active_items)
    total_saved = sum(float(item.saved_amount or 0) for item in active_items)
    overall_progress = (
        min(100, int(round((total_saved / total_estimated) * 100)))
        if total_estimated > 0
        else (100 if total_count > 0 and purchased_count == total_count else 0)
    )

    user_categories = sorted(
        set(WishlistItem.CATEGORIES) | {item.category for item in all_items if item.category}
    )

    return render_template(
        "wishlist/index.html",
        items=items,
        categories=user_categories,
        priorities=WishlistItem.PRIORITIES,
        statuses=WishlistItem.STATUSES,
        filters={
            "q": q,
            "category": category,
            "status": status,
            "priority": priority,
            "favorites": favorites_only,
            "sort": sort,
            "view": view_mode,
        },
        stats={
            "total_count": total_count,
            "purchased_count": purchased_count,
            "saving_count": saving_count,
            "want_count": want_count,
            "total_estimated": total_estimated,
            "total_saved": total_saved,
            "overall_progress": overall_progress,
        },
    )


@wishlist_bp.route("/add", methods=["POST"])
@login_required
def add_item():
    name = (request.form.get("name") or "").strip()
    description = (request.form.get("description") or "").strip() or None
    category = (request.form.get("category") or "Lifestyle").strip()
    priority = request.form.get("priority") or "Medium"
    status = request.form.get("status") or "Want to Buy"
    target_date_raw = request.form.get("target_date")
    is_favorite = bool(request.form.get("is_favorite"))

    if not name or len(name) > 140:
        flash("Please enter a wishlist item name (max 140 characters).", "error")
        return redirect(url_for("wishlist.index"))

    if priority not in WishlistItem.PRIORITIES:
        priority = "Medium"
    if status not in WishlistItem.STATUSES:
        status = "Want to Buy"

    try:
        estimated_price = parse_decimal(request.form.get("estimated_price"), "0.00")
        saved_amount = parse_decimal(request.form.get("saved_amount"), "0.00")
        image_url = sanitize_url(request.form.get("image_url"))
        product_link = sanitize_url(request.form.get("product_link"))
        image_file = request.files.get("image_file")
        image_path = save_uploaded_image(image_file, "wishlist")
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("wishlist.index"))

    if status == "Purchased" and estimated_price > 0 and saved_amount < estimated_price:
        saved_amount = estimated_price

    target_date = parse_date(target_date_raw)

    item = WishlistItem(
        user_id=current_user.id,
        name=name,
        description=description,
        category=category[:60],
        estimated_price=estimated_price,
        saved_amount=saved_amount,
        priority=priority,
        status=status,
        target_date=target_date,
        image_path=image_path,
        image_url=image_url,
        product_link=product_link,
        is_favorite=is_favorite,
    )
    db.session.add(item)
    db.session.commit()
    flash(f'"{item.name}" was added to your wishlist!', "success")
    return redirect(url_for("wishlist.index"))


@wishlist_bp.route("/<int:item_id>/edit", methods=["POST"])
@login_required
def edit_item(item_id: int):
    item = WishlistItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()

    name = (request.form.get("name") or "").strip()
    if not name or len(name) > 140:
        flash("Item name is required (max 140 characters).", "error")
        return redirect(url_for("wishlist.index"))

    priority = request.form.get("priority") or item.priority
    status = request.form.get("status") or item.status
    if priority not in WishlistItem.PRIORITIES:
        priority = item.priority
    if status not in WishlistItem.STATUSES:
        status = item.status

    try:
        estimated_price = parse_decimal(request.form.get("estimated_price"), "0.00")
        saved_amount = parse_decimal(request.form.get("saved_amount"), "0.00")
        image_url = sanitize_url(request.form.get("image_url"))
        product_link = sanitize_url(request.form.get("product_link"))
        new_image_file = request.files.get("image_file")
        new_image_path = save_uploaded_image(new_image_file, "wishlist")
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("wishlist.index"))

    item.name = name
    item.description = (request.form.get("description") or "").strip() or None
    item.category = ((request.form.get("category") or "Lifestyle").strip())[:60]
    item.estimated_price = estimated_price
    item.saved_amount = saved_amount
    item.priority = priority
    item.status = status
    item.target_date = parse_date(request.form.get("target_date"))
    item.image_url = image_url
    item.product_link = product_link
    item.is_favorite = bool(request.form.get("is_favorite"))

    if request.form.get("remove_image") == "1" and not new_image_path:
        delete_uploaded_image(item.image_path)
        item.image_path = None
    elif new_image_path:
        delete_uploaded_image(item.image_path)
        item.image_path = new_image_path

    if item.status == "Purchased" and item.estimated_price > Decimal("0.00"):
        item.saved_amount = max(item.saved_amount, item.estimated_price)

    db.session.commit()
    flash(f'Updated "{item.name}".', "success")
    return redirect(url_for("wishlist.index"))


@wishlist_bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_item(item_id: int):
    item = WishlistItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    name = item.name
    delete_uploaded_image(item.image_path)
    db.session.delete(item)
    db.session.commit()
    flash(f'Removed "{name}" from your wishlist.', "info")
    return redirect(url_for("wishlist.index"))


@wishlist_bp.route("/<int:item_id>/favorite", methods=["POST"])
@login_required
def toggle_favorite(item_id: int):
    item = WishlistItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    item.is_favorite = not item.is_favorite
    db.session.commit()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({"ok": True, "is_favorite": item.is_favorite})
    return redirect(request.referrer or url_for("wishlist.index"))


@wishlist_bp.route("/<int:item_id>/progress", methods=["POST"])
@login_required
def update_progress(item_id: int):
    item = WishlistItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    action = request.form.get("action") or (request.json.get("action") if request.is_json else "add_savings")

    if action == "mark_purchased":
        item.status = "Purchased"
        if item.estimated_price > Decimal("0.00"):
            item.saved_amount = item.estimated_price
    else:
        raw_amount = request.form.get("amount") or (request.json.get("amount") if request.is_json else "0")
        try:
            add_amount = parse_decimal(str(raw_amount), "0.00")
        except ValueError as exc:
            if request.is_json:
                return jsonify({"ok": False, "error": str(exc)}), 400
            flash(str(exc), "error")
            return redirect(url_for("wishlist.index"))

        item.saved_amount = Decimal(item.saved_amount or 0) + add_amount
        if item.estimated_price > Decimal("0.00") and item.saved_amount >= item.estimated_price:
            item.status = "Purchased"
        elif item.saved_amount > Decimal("0.00") and item.status == "Want to Buy":
            item.status = "Saving"

    db.session.commit()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({
            "ok": True,
            "saved_amount": float(item.saved_amount),
            "progress_percent": item.progress_percent,
            "status": item.status,
        })
    flash(f'Saved progress updated for "{item.name}".', "success")
    return redirect(url_for("wishlist.index"))
