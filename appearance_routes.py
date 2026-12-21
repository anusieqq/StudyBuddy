"""Workspace appearance preferences and background images."""
import io
import re

from flask import jsonify, request, send_file
from PIL import Image, UnidentifiedImageError


def register_appearance(app, db, rows):
    def appearance_state():
        return rows("SELECT theme,background,accent,image_version,image IS NOT NULL AS has_image FROM appearance WHERE id=1")[0]

    @app.get("/api/appearance")
    def get_appearance():
        return jsonify(appearance_state())

    @app.post("/api/appearance")
    def save_appearance():
        data = request.get_json()
        theme, background = data.get("theme"), data.get("background")
        accent = data.get("accent") or None
        if theme not in ("classic", "ocean", "lavender", "peach", "forest"):
            return jsonify(error="Choose a valid color theme."), 400
        if background not in ("plain", "botanical", "stars", "dunes", "grid", "custom"):
            return jsonify(error="Choose a valid background."), 400
        if background == "custom" and not appearance_state()["has_image"]:
            return jsonify(error="Upload an image first."), 400
        if accent is not None and (not isinstance(accent, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", accent)):
            return jsonify(error="Choose a valid accent color."), 400
        db().execute("UPDATE appearance SET theme=?,background=?,accent=? WHERE id=1", (theme, background, accent))
        db().commit()
        return jsonify(appearance_state())

    @app.route("/api/appearance/image", methods=["GET", "POST", "DELETE"])
    def appearance_image():
        if request.method == "GET":
            image = db().execute("SELECT image FROM appearance WHERE id=1").fetchone()[0]
            return send_file(io.BytesIO(image), mimetype="image/jpeg") if image else (jsonify(error="Image not found."), 404)
        if request.method == "DELETE":
            db().execute("UPDATE appearance SET image=NULL,background=CASE WHEN background='custom' THEN 'plain' ELSE background END,image_version=image_version+1 WHERE id=1")
        else:
            upload = request.files.get("image")
            if not upload:
                return jsonify(error="Choose an image."), 400
            try:
                with Image.open(upload.stream) as image:
                    image.thumbnail((1920, 1200))
                    buffer = io.BytesIO()
                    image.convert("RGB").save(buffer, "JPEG", quality=85)
            except (UnidentifiedImageError, OSError, ValueError):
                return jsonify(error="Could not read the image."), 400
            db().execute("UPDATE appearance SET image=?,background='custom',image_version=image_version+1 WHERE id=1", (buffer.getvalue(),))
        db().commit()
        return jsonify(appearance_state())

    return appearance_state
