import os
import re
import sqlite3
from datetime import date
from pathlib import Path
from urllib.request import urlopen

from flask import Flask, g, jsonify, render_template
import pytesseract
from career import register_career
from exam_plans import register_exam_plans, infer_event_type
from organizer import register_organizer
from media import register_media
from companion import register_companion
from calendar_exchange import register_calendar_exchange
from learning_insights import register_insights
from deck_tools import register_deck_tools
from student_routes import register_student_routes
from campus_routes import register_campus_routes
from calendar_routes import register_calendar_routes
from deck_generation import register_deck_generation
from course_studio import register_course_studio
from study_ideas import register_study_ideas
from content_translation import register_content_translation
from cosmetic_catalog import COSMETIC_BY_ID
from demo_data import DEMO_PAGES
from database import initialize_database
from cosmo_routes import register_cosmo
from appearance_routes import register_appearance
from study_routes import register_study
from student_data import student_helpers
from campus_content import PageText, campus_helpers
from workspace_state import register_workspace_state
from ai_provider import call_model, register_ai
from ai_config import load_ai_settings

load_ai_settings()


def read_ocr(image):
    command = os.getenv("TESSERACT_CMD")
    if command:
        pytesseract.pytesseract.tesseract_cmd = command
    try:
        return pytesseract.image_to_string(image, lang=os.getenv("TESSERACT_LANG", "pol+eng"))
    except (pytesseract.TesseractNotFoundError, pytesseract.TesseractError) as exc:
        raise ValueError("OCR requires Tesseract and the selected language files. See README.") from exc


def model_text(messages, provider='api', model=None):
    return call_model(messages, provider, model, urlopen)


def create_app(database=None):
    app = Flask(__name__)
    app.config["DATABASE"] = str(database or os.environ.get("STUDYBUDDY_DB", Path(app.instance_path) / "studybuddy.sqlite"))
    app.config["MAX_CONTENT_LENGTH"] = 242 * 1024 * 1024
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    @app.errorhandler(413)
    def upload_too_large(_):
        return jsonify(error="The upload is too large. Choose up to 20 files, each under 12 MB."), 413

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    def rows(sql, args=()):
        return [dict(r) for r in db().execute(sql, args)]

    ai_available, generate_text = register_ai(app, db, rows, lambda *args, **kwargs: model_text(*args, **kwargs))

    @app.teardown_appcontext
    def close(_):
        if "db" in g:
            g.db.close()

    with app.app_context():
        initialize_database(db, rows)

    student_state, set_active_study = student_helpers(db, rows)

    passages, extract_events = campus_helpers(db)
    appearance_state = register_appearance(app, db, rows)
    pet_state, cosmetic_state = register_cosmo(app, db, rows)
    daily_plan = register_study(app, db, rows, lambda: date.today())

    @app.get("/")
    def index():
        appearance = appearance_state()
        equipped = cosmetic_state()['equipped']
        colors = {slot: COSMETIC_BY_ID[item]['color'] for slot, item in equipped.items() if item in COSMETIC_BY_ID}
        form = pet_state()['form'].split(' ')[0].lower()
        accent = appearance.get('accent')
        if accent and re.fullmatch(r'#[0-9a-fA-F]{6}', accent):
            rgb = [int(accent[i:i+2], 16) for i in (1, 3, 5)]
            brightness = (rgb[0]*299 + rgb[1]*587 + rgb[2]*114) / 1000
            appearance['accent_ink'] = '#202920' if brightness > 145 else '#ffffff'
        else:
            appearance['accent'] = None
        has_examples = bool(db().execute('SELECT 1 FROM example_seed LIMIT 1').fetchone())
        return render_template("index.html", appearance=appearance, equipped=equipped, cosmetic_colors=colors, cosmo_form=form, has_examples=has_examples)

    @app.get("/demo/<slug>")
    def demo_page(slug):
        if slug not in DEMO_PAGES:
            return "Not found", 404
        title, body = DEMO_PAGES[slug]
        dates = rows("SELECT title,day FROM events WHERE source=? ORDER BY day", ("/demo/" + slug,))
        return render_template("demo.html", title=title, body=body, dates=dates)

    register_workspace_state(app, db, rows, lambda: date.today(), student_state, appearance_state,
                             pet_state, cosmetic_state, daily_plan)
    register_career(app, db, rows, generate_text, ai_available)
    register_exam_plans(app, db, rows, generate_text, ai_available)
    register_organizer(app, db, rows)
    register_media(app, db, rows)
    register_companion(app, db, rows, generate_text, ai_available)
    register_calendar_exchange(app, db, rows)
    register_insights(app, db, rows)
    register_deck_tools(app, db, rows)
    register_student_routes(app, db, rows, set_active_study)
    register_campus_routes(app, db, rows, lambda *args, **kwargs: urlopen(*args, **kwargs), PageText,
                           extract_events, passages, ai_available, generate_text)
    register_calendar_routes(app, db, infer_event_type)
    register_deck_generation(app, db, rows, ai_available, generate_text, lambda image: read_ocr(image))
    register_course_studio(app, db, rows, generate_text, ai_available, lambda *args, **kwargs: urlopen(*args, **kwargs), PageText)
    register_study_ideas(app, db, rows, ai_available, generate_text)
    register_content_translation(app, db, ai_available, generate_text)
    return app


if __name__ == "__main__":
    create_app().run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)), debug=False)
