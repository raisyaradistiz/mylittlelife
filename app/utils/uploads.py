import os
import uuid
from io import BytesIO
from flask import current_app
from flask_login import current_user
from PIL import Image, UnidentifiedImageError
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


def allowed_file(filename: str) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config.get("ALLOWED_IMAGE_EXTENSIONS", {"png", "jpg", "jpeg", "gif", "webp"})


def save_uploaded_image(file_storage: FileStorage | None, subfolder: str) -> str | None:
    """Validate and save an uploaded image, returning its path relative to static/."""
    if not file_storage or not file_storage.filename:
        return None

    if not allowed_file(file_storage.filename):
        raise ValueError("Unsupported image format. Please upload PNG, JPG, GIF, or WEBP.")

    raw_bytes = file_storage.read()
    file_storage.seek(0)
    if not raw_bytes:
        return None

    try:
        img = Image.open(BytesIO(raw_bytes))
        img.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError("The uploaded file is not a valid image.") from exc

    original = secure_filename(file_storage.filename)
    ext = original.rsplit(".", 1)[1].lower() if "." in original else "png"
    unique_name = f"{uuid.uuid4().hex}.{ext}"

    if os.environ.get("VERCEL"):
        from vercel.blob import sync as blob

        blob_path = f"users/{current_user.id}/{subfolder}/{unique_name}"
        blob.put_blob(
            blob_path,
            raw_bytes,
            access="private",
            content_type=Image.MIME.get(img.format, "application/octet-stream"),
        )
        return blob_path

    upload_root = current_app.config["UPLOAD_FOLDER"]
    target_dir = os.path.join(upload_root, subfolder)
    os.makedirs(target_dir, exist_ok=True)

    target_path = os.path.join(target_dir, unique_name)
    with open(target_path, "wb") as fh:
        fh.write(raw_bytes)

    return f"uploads/{subfolder}/{unique_name}"


def delete_uploaded_image(relative_path: str | None) -> None:
    """Delete an uploaded file from local storage or Vercel Blob."""
    if relative_path and relative_path.startswith("users/") and os.environ.get("VERCEL"):
        try:
            from vercel.blob import sync as blob

            blob.delete_blob(relative_path)
        except Exception:
            current_app.logger.exception("Unable to delete private image from Blob storage")
        return

    if not relative_path or not relative_path.startswith("uploads/"):
        return

    sub_rel = relative_path.removeprefix("uploads/").replace("/", os.sep)
    upload_root = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    target_path = os.path.abspath(os.path.join(upload_root, sub_rel))

    if target_path.startswith(upload_root + os.sep) and os.path.isfile(target_path):
        try:
            os.remove(target_path)
        except OSError:
            pass
