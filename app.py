import json
import io
import os
import re
import sqlite3
import uuid
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from flask import Flask, g, jsonify, render_template, request, send_file
from PIL import Image, UnidentifiedImageError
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
from ai_config import load_ai_settings
from study_hunger import record_study, hunger_state, study_xp, initialize_study_xp

load_ai_settings()


def read_ocr(image):
    command = os.getenv("TESSERACT_CMD")
    if command:
        pytesseract.pytesseract.tesseract_cmd = command
    try:
        return pytesseract.image_to_string(image, lang=os.getenv("TESSERACT_LANG", "pol+eng"))
    except (pytesseract.TesseractNotFoundError, pytesseract.TesseractError) as exc:
        raise ValueError("OCR requires Tesseract and the selected language files. See README.") from exc


class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.title = ""
        self.in_title = False
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav", "footer"):
            self.hidden += 1
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "footer") and self.hidden:
            self.hidden -= 1
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.parts.append(data.strip())
            if self.in_title:
                self.title += data.strip()

DEMO_PAGES = {
    "scholarships": ("Scholarships office", "Social scholarship applications require an application form, household income certificate and a statement of family members. Submit documents to the scholarships office."),
    "enrolment": ("Course enrolment", "Course enrolment takes place in the student portal. Students select available classes and confirm their registration before the deadline."),
    "exams": ("Examination guide", "The examination schedule is published by the dean's office. Retake registration is completed in the student portal."),
}

COSMETICS = [
    {"id": "sage", "slot": "paint", "name": "Sage", "cost": 0, "color": "#819a87"},
    {"id": "coral", "slot": "paint", "name": "Coral", "cost": 30, "color": "#c47b58"},
    {"id": "blue", "slot": "paint", "name": "Ocean blue", "cost": 40, "color": "#6886a6"},
    {"id": "lilac", "slot": "paint", "name": "Lilac", "cost": 50, "color": "#8b789d"},
    {"id": "cream", "slot": "paint", "name": "Buttercream", "cost": 60, "color": "#d2a266"},
    {"id": "auto", "slot": "hat", "name": "Level accessory", "cost": 0, "color": "#819a87"},
    {"id": "cap", "slot": "hat", "name": "Campus cap", "cost": 35, "color": "#6886a6"},
    {"id": "wizard", "slot": "hat", "name": "Stargazer hat", "cost": 70, "color": "#8b789d"},
    {"id": "crown", "slot": "hat", "name": "Little crown", "cost": 100, "color": "#c39850"},
    {"id": "mint", "slot": "visor", "name": "Mint display", "cost": 0, "color": "#e8e8b9"},
    {"id": "pink", "slot": "visor", "name": "Rose display", "cost": 25, "color": "#f0a6bc"},
    {"id": "ice", "slot": "visor", "name": "Ice display", "cost": 25, "color": "#a9e3ed"},
]

def add_cosmetics(slot, entries):
    for key, name, color in entries:
        COSMETICS.append({"id": key, "slot": slot, "name": name, "color": color, "cost": 0})


add_cosmetics("paint", [
    ("peach", "Peach", "#e7a58d"), ("navy", "Midnight navy", "#475777"),
    ("berry", "Berry", "#b56379"), ("mintpaint", "Mint cream", "#9acdb4"),
    ("sunflower", "Sunflower", "#d9b557"), ("silver", "Silver", "#a9b5b8"),
    ("lavender", "Lavender", "#b2a1ce"), ("espresso", "Espresso", "#866b58"),
    ("sky", "Sky glass", "#8dbbd0"), ("moss", "Forest moss", "#69805a"),
    ("rosewood", "Rosewood", "#a86e69"), ("plum", "Plum", "#795977"),
])
add_cosmetics("hat", [
    ("beret", "Artist beret", "#c56d67"), ("beanie", "Winter beanie", "#b59bc8"),
    ("halo", "Pixel halo", "#e5bd69"), ("ears", "Signal fins", "#84a9c5"),
    ("topper", "Tiny top hat", "#596379"), ("flower", "Flower pin", "#e99baf"),
    ("mushroom", "Mushroom cap", "#c7755e"), ("visorcap", "Explorer cap", "#7d9c75"),
])
add_cosmetics("visor", [
    ("amber", "Amber glow", "#f0c572"), ("violet", "Violet glow", "#c4a4ef"),
    ("lime", "Lime glow", "#c4e888"), ("pearl", "Pearl glow", "#edf0ed"),
    ("aqua", "Aqua glow", "#86d9c9"), ("sunset", "Sunset glow", "#f29b78"),
])
add_cosmetics("antenna", [
    ("antenna_default", "Classic signal", "#c47b58"), ("star", "Star signal", "#e3bb63"),
    ("heart", "Heart signal", "#e89cad"), ("orb", "Bubble signal", "#8fc6d7"),
    ("leaf", "Leaf signal", "#91ad72"), ("bolt", "Lightning signal", "#e4c659"),
])
add_cosmetics("chest", [
    ("chest_default", "Classic panel", "#a2b79a"), ("planet", "Planet badge", "#90a8d7"),
    ("book", "Book badge", "#d4a266"), ("moon", "Moon badge", "#b6a4d5"),
    ("heart_badge", "Heart badge", "#e79aab"), ("flower_badge", "Flower badge", "#db93bb"),
    ("spark", "Spark badge", "#e9c369"), ("music", "Music badge", "#89c6bd"),
])
add_cosmetics("wall", [
    ("wall_sage", "Sage studio", "#c6d29e"), ("wall_blush", "Blush studio", "#e0b7ad"),
    ("wall_sky", "Cloud blue", "#a9c8d6"), ("wall_lilac", "Lilac dusk", "#c4b5d6"),
    ("wall_sand", "Warm sand", "#dfc99e"), ("wall_mint", "Mint glass", "#a9d2bd"),
    ("wall_night", "Midnight room", "#62748b"), ("wall_peach", "Apricot room", "#e2b393"),
])
add_cosmetics("floor", [
    ("floor_sage", "Moss tiles", "#adbc89"), ("floor_wood", "Honey wood", "#c79d71"),
    ("floor_rose", "Rose tiles", "#c99b99"), ("floor_blue", "Blue tiles", "#8da9bc"),
    ("floor_lilac", "Lilac tiles", "#a99ab9"), ("floor_sand", "Sandstone", "#c8b487"),
])
add_cosmetics("window", [
    ("hills", "Hills at dawn", "#98b9ad"), ("stars", "Starry night", "#546787"),
    ("city", "City skyline", "#91aabc"), ("ocean", "Ocean view", "#80b5c3"),
    ("sunrise", "Peach sunrise", "#dba58e"), ("forest", "Pine forest", "#80a28b"),
])
add_cosmetics("shelf", [
    ("lamp", "Desk lamp", "#d2a266"), ("plant", "Potted plant", "#91ad72"),
    ("globe", "Study globe", "#6887a0"), ("trophy", "Little trophy", "#c39850"),
    ("shelf_mug", "Star mug", "#b9829f"), ("shelf_clock", "Pixel clock", "#8faac0"),
    ("shelf_crystal", "Crystal cluster", "#a99acb"), ("shelf_radio", "Retro radio", "#c47b58"),
    ("shelf_catpot", "Round cactus", "#84a57b"), ("shelf_rocket", "Toy rocket", "#d69675"),
])
add_cosmetics("rug", [
    ("rug_sage", "Sage cushion", "#a5a17d"), ("rug_rose", "Rose rug", "#c68991"),
    ("rug_blue", "Ocean rug", "#7899b8"), ("rug_lilac", "Lilac rug", "#a795bd"),
    ("rug_gold", "Golden rug", "#d0ad66"), ("rug_mint", "Mint rug", "#82b5a2"),
])
# The customization collection is free during testing.
for cosmetic in COSMETICS:
    cosmetic["cost"] = 0
COSMETIC_BY_ID = {item["id"]: item for item in COSMETICS}
ROOM_SLOTS = ("wall", "floor", "window", "shelf", "rug")


def model_text(messages, provider='api', model=None):
    local = provider == 'ollama'
    payload = {"model": model or os.getenv("OPENAI_MODEL", "gpt-4o-mini"), "messages": messages, "temperature": 0}
    headers = {'Content-Type': 'application/json'}
    if provider == 'gemini':
        base = 'https://generativelanguage.googleapis.com/v1beta/openai'
        payload['model'] = os.getenv('GEMINI_MODEL', 'gemini-3.5-flash-lite')
        payload.pop('temperature')
        headers['Authorization'] = 'Bearer ' + os.environ['GEMINI_API_KEY']
    elif local:
        base = os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434/v1')
    else:
        base = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')
        headers['Authorization'] = 'Bearer ' + os.environ['OPENAI_API_KEY']
    req = Request(base.rstrip('/') + '/chat/completions', data=json.dumps(payload).encode(), headers=headers)
    with urlopen(req, timeout=180 if local else 45 if provider == 'gemini' else 25) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def create_app(database=None):
    app = Flask(__name__)
    app.config["DATABASE"] = str(database or os.environ.get("STUDYBUDDY_DB", Path(app.instance_path) / "studybuddy.sqlite"))
    app.config["MAX_CONTENT_LENGTH"] = 242 * 1024 * 1024
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    def ai_settings():
        return rows('SELECT provider, model FROM ai_preferences WHERE id=1')[0]

    def ai_available():
        provider = ai_settings()['provider']
        if provider == 'ollama':
            return True
        return bool(os.getenv('GEMINI_API_KEY' if provider == 'gemini' else 'OPENAI_API_KEY'))

    def generate_text(messages):
        settings = ai_settings()
        if settings['provider'] == 'ollama':
            return model_text(messages, provider='ollama', model=settings['model'])
        if settings['provider'] == 'gemini':
            return model_text(messages, provider='gemini')
        return model_text(messages)

    @app.get('/api/ai/status')
    def ai_status():
        settings = ai_settings()
        model = (settings['model'] if settings['provider'] == 'ollama' else
                 os.getenv('GEMINI_MODEL', 'gemini-3.5-flash-lite') if settings['provider'] == 'gemini' else
                 os.getenv('OPENAI_MODEL', 'gpt-4o-mini'))
        return jsonify(configured=ai_available(), provider=settings['provider'], ollama_model=settings['model'], model=model)

    @app.post('/api/ai/provider')
    def ai_provider():
        data = request.get_json(silent=True) or {}
        provider, model = data.get('provider'), str(data.get('model', '')).strip()
        if provider not in ('api', 'ollama', 'gemini') or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}', model):
            return jsonify(error='Choose a provider and a valid model name.'), 400
        db().execute('UPDATE ai_preferences SET provider=?, model=? WHERE id=1', (provider, model))
        db().commit()
        return jsonify(ok=True)

    @app.post('/api/ai/test')
    def ai_test():
        if not ai_available():
            if ai_settings()['provider'] == 'gemini':
                return jsonify(error='Run python configure_gemini.py and restart StudyBuddy.'), 400
            return jsonify(error='AI is not configured. Run python configure_ai.py and restart StudyBuddy.'), 400
        try:
            reply = generate_text([{'role': 'user', 'content': 'Reply with OK.'}])
            if not isinstance(reply, str) or not reply.strip():
                raise ValueError('Empty response')
        except HTTPError as exc:
            code = exc.code
            exc.close()
            if ai_settings()['provider'] == 'ollama' and code == 404:
                return jsonify(error='Ollama model or endpoint not found. Check the installed model name.'), 502
            return jsonify(error=f'AI provider returned HTTP {code}.'), 502
        except URLError:
            if ai_settings()['provider'] == 'ollama':
                return jsonify(error='Could not connect to Ollama. Start Ollama and try again.'), 502
            return jsonify(error='Could not connect to the AI provider.'), 502
        except (OSError, KeyError, ValueError, IndexError, TypeError):
            return jsonify(error='Could not reach the AI model. Check the key, model and provider limits.'), 502
        return jsonify(ok=True)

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

    @app.teardown_appcontext
    def close(_):
        if "db" in g:
            g.db.close()

    with app.app_context():
        had_source_links = bool(db().execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='source_universities'").fetchone())
        db().executescript("""
        CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY, major TEXT, year INTEGER, university TEXT, subjects TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS student_details (
          id INTEGER PRIMARY KEY, first_name TEXT DEFAULT '', last_name TEXT DEFAULT '', email TEXT DEFAULT '',
          bio TEXT DEFAULT '', photo BLOB, photo_version INTEGER DEFAULT 0, active_study INTEGER, interests TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS study_ideas (
          id INTEGER PRIMARY KEY, topic TEXT NOT NULL, interest TEXT NOT NULL, description TEXT DEFAULT '',
          mode TEXT NOT NULL, batch INTEGER NOT NULL, saved INTEGER NOT NULL DEFAULT 0, category TEXT DEFAULT 'interest'
        );
        CREATE TABLE IF NOT EXISTS study_idea_batches (
          batch INTEGER PRIMARY KEY, interests TEXT NOT NULL, language TEXT NOT NULL, major TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS content_translations (
          source TEXT NOT NULL, target TEXT NOT NULL, translation TEXT NOT NULL, PRIMARY KEY(source,target)
        );
        CREATE TABLE IF NOT EXISTS student_studies (
          id INTEGER PRIMARY KEY, university TEXT NOT NULL, major TEXT NOT NULL, degree TEXT NOT NULL,
          specialty TEXT DEFAULT '', year INTEGER NOT NULL, subjects TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS ai_preferences (id INTEGER PRIMARY KEY, provider TEXT NOT NULL, model TEXT NOT NULL);
        INSERT OR IGNORE INTO ai_preferences VALUES(1, 'api', 'qwen3:4b');
        CREATE TABLE IF NOT EXISTS appearance (
          id INTEGER PRIMARY KEY, theme TEXT NOT NULL DEFAULT 'classic',
          background TEXT NOT NULL DEFAULT 'plain', image BLOB, image_version INTEGER NOT NULL DEFAULT 0,
          accent TEXT
        );
        INSERT OR IGNORE INTO appearance(id) VALUES(1);
        CREATE TABLE IF NOT EXISTS sources (id INTEGER PRIMARY KEY, title TEXT, url TEXT UNIQUE, body TEXT, demo INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS source_universities (
          source_url TEXT NOT NULL, university TEXT NOT NULL COLLATE NOCASE,
          PRIMARY KEY(source_url, university)
        );
        CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, title TEXT, day TEXT, source TEXT, UNIQUE(title, day));
        CREATE TABLE IF NOT EXISTS activity (id INTEGER PRIMARY KEY, kind TEXT, topic TEXT, score REAL, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS decks (id INTEGER PRIMARY KEY, topic TEXT, origin TEXT, difficulty TEXT, cards TEXT);
        CREATE TABLE IF NOT EXISTS mistakes (topic TEXT, question TEXT, misses INTEGER DEFAULT 1, PRIMARY KEY(topic,question));
        CREATE TABLE IF NOT EXISTS duel_results (session_id TEXT PRIMARY KEY, earned INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS learning_sessions (
          token TEXT PRIMARY KEY, kind TEXT NOT NULL, topic TEXT NOT NULL, payload TEXT NOT NULL,
          started REAL NOT NULL, finished INTEGER NOT NULL DEFAULT 0, score REAL NOT NULL DEFAULT 0,
          created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS learning_awards (name TEXT PRIMARY KEY, earned TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS tutor_difficulties (
          deck_id INTEGER NOT NULL, card_index INTEGER NOT NULL, concept TEXT NOT NULL,
          due TEXT NOT NULL, misses INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(deck_id,card_index,concept)
        );
        CREATE TABLE IF NOT EXISTS deck_ratings (deck_id INTEGER PRIMARY KEY, rating INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS shared_deck_ratings (deck_id INTEGER PRIMARY KEY, rating INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS group_practice (
          id INTEGER PRIMARY KEY, deck_id INTEGER NOT NULL, results TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS study_courses (
          id INTEGER PRIMARY KEY, topic TEXT NOT NULL, level TEXT NOT NULL, scope TEXT DEFAULT '',
          mode TEXT NOT NULL, language TEXT NOT NULL, sources TEXT NOT NULL, deck_id INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS course_modules (
          id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL, position INTEGER NOT NULL, title TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS course_lessons (
          id INTEGER PRIMARY KEY, module_id INTEGER NOT NULL, position INTEGER NOT NULL, title TEXT NOT NULL,
          body TEXT NOT NULL, quiz TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0, score REAL, deck_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS example_seed (name TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS pet (id INTEGER PRIMARY KEY, interactions INTEGER DEFAULT 0, decoration TEXT DEFAULT 'lamp', last_interaction TEXT DEFAULT '');
        INSERT OR IGNORE INTO pet(id) VALUES(1);
        CREATE TABLE IF NOT EXISTS study_points (id INTEGER PRIMARY KEY, amount INTEGER NOT NULL, reason TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS study_hunger_events (
          day TEXT NOT NULL, kind TEXT NOT NULL, reference TEXT NOT NULL,
          PRIMARY KEY(day,kind,reference)
        );
        CREATE TABLE IF NOT EXISTS study_xp_baseline (id INTEGER PRIMARY KEY, amount INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS owned_cosmetics (item TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS equipped_cosmetics (slot TEXT PRIMARY KEY, item TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reviewed_decks (deck_id INTEGER PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS card_schedule (
          deck_id INTEGER NOT NULL, card_index INTEGER NOT NULL, stage INTEGER NOT NULL DEFAULT 0,
          due TEXT NOT NULL, PRIMARY KEY(deck_id,card_index)
        );
        CREATE TABLE IF NOT EXISTS card_review_log (
          deck_id INTEGER NOT NULL, card_index INTEGER NOT NULL, day TEXT NOT NULL, rating TEXT NOT NULL,
          PRIMARY KEY(deck_id,card_index,day)
        );
        CREATE TABLE IF NOT EXISTS quest_checks (day TEXT NOT NULL, quest TEXT NOT NULL, PRIMARY KEY(day,quest));
        CREATE TABLE IF NOT EXISTS todo_items (
          id INTEGER PRIMARY KEY, title TEXT NOT NULL, detail TEXT DEFAULT '', due TEXT DEFAULT '',
          priority TEXT NOT NULL DEFAULT 'normal', done INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS study_notes (
          id INTEGER PRIMARY KEY, title TEXT NOT NULL, subject TEXT DEFAULT '', body TEXT DEFAULT '',
          pinned INTEGER NOT NULL DEFAULT 0, updated TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS career_profile (
          id INTEGER PRIMARY KEY, name TEXT DEFAULT '', headline TEXT DEFAULT '',
          email TEXT DEFAULT '', location TEXT DEFAULT ''
        );
        INSERT OR IGNORE INTO career_profile(id) VALUES(1);
        CREATE TABLE IF NOT EXISTS career_entries (
          id INTEGER PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL,
          organization TEXT DEFAULT '', period TEXT DEFAULT '', description TEXT DEFAULT '', url TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS career_drafts (
          kind TEXT PRIMARY KEY, intro TEXT DEFAULT '', entry_ids TEXT DEFAULT '[]'
        );
        CREATE TABLE IF NOT EXISTS career_images (entry_id INTEGER PRIMARY KEY, image BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS media_images (
          id INTEGER PRIMARY KEY, kind TEXT NOT NULL, owner_id INTEGER NOT NULL,
          name TEXT NOT NULL, image BLOB NOT NULL
        );
        CREATE INDEX IF NOT EXISTS media_owner ON media_images(kind,owner_id);
        CREATE TABLE IF NOT EXISTS career_tags (
          id INTEGER PRIMARY KEY, kind TEXT NOT NULL, label TEXT NOT NULL, level TEXT DEFAULT ''
        );
        INSERT OR IGNORE INTO equipped_cosmetics VALUES('paint','sage'),('hat','auto'),('visor','mint');
        INSERT OR IGNORE INTO equipped_cosmetics VALUES
          ('antenna','antenna_default'),('chest','chest_default'),('wall','wall_sage'),
          ('floor','floor_sage'),('window','hills'),('rug','rug_sage');
        INSERT OR IGNORE INTO equipped_cosmetics(slot,item) SELECT 'shelf',decoration FROM pet WHERE id=1;
        """)
        if "accent" not in {r["name"] for r in rows("PRAGMA table_info(appearance)")}:
            db().execute("ALTER TABLE appearance ADD COLUMN accent TEXT")
        if 'generation_mode' not in {r['name'] for r in rows('PRAGMA table_info(decks)')}:
            db().execute("ALTER TABLE decks ADD COLUMN generation_mode TEXT NOT NULL DEFAULT 'unknown'")
        if 'deck_id' not in {r['name'] for r in rows('PRAGMA table_info(study_courses)')}:
            db().execute('ALTER TABLE study_courses ADD COLUMN deck_id INTEGER')
        if 'interests' not in {r['name'] for r in rows('PRAGMA table_info(student_details)')}:
            db().execute("ALTER TABLE student_details ADD COLUMN interests TEXT DEFAULT ''")
        if 'category' not in {r['name'] for r in rows('PRAGMA table_info(study_ideas)')}:
            db().execute("ALTER TABLE study_ideas ADD COLUMN category TEXT DEFAULT 'interest'")
        if 'major' not in {r['name'] for r in rows('PRAGMA table_info(study_idea_batches)')}:
            db().execute("ALTER TABLE study_idea_batches ADD COLUMN major TEXT DEFAULT ''")
        if "subjects" not in {r["name"] for r in rows("PRAGMA table_info(profile)")}:
            db().execute("ALTER TABLE profile ADD COLUMN subjects TEXT DEFAULT ''")
        if 'type' not in {r['name'] for r in rows('PRAGMA table_info(events)')}:
            db().execute("ALTER TABLE events ADD COLUMN type TEXT NOT NULL DEFAULT 'other'")
            for event in rows('SELECT id,title FROM events'):
                db().execute('UPDATE events SET type=? WHERE id=?', (infer_event_type(event['title']), event['id']))
        db().executescript("""
        CREATE TABLE IF NOT EXISTS exam_plans (
          id INTEGER PRIMARY KEY, event_id INTEGER UNIQUE NOT NULL, minutes INTEGER NOT NULL,
          topics TEXT NOT NULL, difficulty TEXT DEFAULT '', mode TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS exam_tasks (
          id INTEGER PRIMARY KEY, plan_id INTEGER NOT NULL, day TEXT NOT NULL, topic TEXT NOT NULL,
          activity TEXT NOT NULL, minutes INTEGER NOT NULL, done INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS exam_plan_context (
          plan_id INTEGER PRIMARY KEY, source TEXT NOT NULL, scope TEXT DEFAULT '',
          material_labels TEXT NOT NULL DEFAULT '[]'
        );
        CREATE TABLE IF NOT EXISTS exam_day_content (
          plan_id INTEGER NOT NULL, day TEXT NOT NULL, focus TEXT NOT NULL,
          quiz TEXT NOT NULL, score REAL, PRIMARY KEY(plan_id, day)
        );
        CREATE TRIGGER IF NOT EXISTS remove_exam_plan AFTER DELETE ON events BEGIN
          DELETE FROM exam_plan_context WHERE plan_id IN (SELECT id FROM exam_plans WHERE event_id=OLD.id);
          DELETE FROM exam_tasks WHERE plan_id IN (SELECT id FROM exam_plans WHERE event_id=OLD.id);
          DELETE FROM exam_plans WHERE event_id=OLD.id;
        END;
        CREATE TRIGGER IF NOT EXISTS remove_exam_context AFTER DELETE ON exam_plans BEGIN
          DELETE FROM exam_plan_context WHERE plan_id=OLD.id;
        END;
        CREATE TRIGGER IF NOT EXISTS remove_exam_day_content AFTER DELETE ON exam_plans BEGIN
          DELETE FROM exam_day_content WHERE plan_id=OLD.id;
        END;
        """)
        context_columns = {r['name'] for r in rows('PRAGMA table_info(exam_plan_context)')}
        if 'language' not in context_columns:
            db().execute("ALTER TABLE exam_plan_context ADD COLUMN language TEXT DEFAULT 'en'")
        draft_columns = {r["name"] for r in rows("PRAGMA table_info(career_drafts)")}
        if "style" not in draft_columns:
            db().execute("ALTER TABLE career_drafts ADD COLUMN style TEXT DEFAULT 'classic'")
        if "language" not in draft_columns:
            db().execute("ALTER TABLE career_drafts ADD COLUMN language TEXT DEFAULT 'en'")
        if 'education_ids' not in draft_columns:
            db().execute("ALTER TABLE career_drafts ADD COLUMN education_ids TEXT DEFAULT '[]'")
        if 'include_photo' not in draft_columns:
            db().execute('ALTER TABLE career_drafts ADD COLUMN include_photo INTEGER DEFAULT 0')
        if 'tag_ids' not in draft_columns:
            db().execute("ALTER TABLE career_drafts ADD COLUMN tag_ids TEXT DEFAULT '[]'")
        if not db().execute("SELECT 1 FROM profile").fetchone():
            db().execute("INSERT INTO profile(id,major,year,university,subjects) VALUES (1, 'Computer Science', 2, 'Cosmos University', 'Algorithms, Databases')")
            for slug, (title, body) in DEMO_PAGES.items():
                db().execute("INSERT INTO sources(title,url,body,demo) VALUES(?,?,?,1)", (title, "/demo/" + slug, body))
            for title, offset, slug in [("Social scholarship application", 5, "scholarships"), ("Course enrolment closes", 9, "enrolment"), ("Exam session begins", 18, "exams")]:
                db().execute("INSERT INTO events(title,day,source,type) VALUES(?,?,?,?)", (title, (date.today() + timedelta(days=offset)).isoformat(), "/demo/" + slug, infer_event_type(title)))
            db().execute("INSERT INTO activity(kind,topic,score) VALUES('quiz','Sorting algorithms',0.5)")
            cards = [
                {"question": "What does quicksort do?", "answer": "It partitions items around a pivot and recursively sorts the partitions."},
                {"question": "What is merge sort?", "answer": "A divide-and-conquer algorithm that merges sorted sublists."},
                {"question": "What is quicksort's average time complexity?", "answer": "O(n log n)."},
                {"question": "What is quicksort's worst-case time complexity?", "answer": "O(n²)."},
            ]
            db().execute("INSERT INTO decks(topic,origin,difficulty,cards) VALUES(?,?,?,?)", ("Sorting algorithms", "Topic overview", "Intermediate", json.dumps(cards)))
            db().commit()
        if not had_source_links:
            university = db().execute("SELECT university FROM profile WHERE id=1").fetchone()[0]
            db().execute("INSERT OR IGNORE INTO source_universities SELECT url, CASE WHEN demo=1 THEN 'Cosmos University' ELSE ? END FROM sources", (university,))
            db().commit()
        if not db().execute('SELECT 1 FROM student_details WHERE id=1').fetchone():
            old = db().execute('SELECT university,major,year,subjects FROM profile WHERE id=1').fetchone()
            study = db().execute('INSERT INTO student_studies(university,major,degree,year,subjects) VALUES(?,?,?,?,?)',
                                 (old['university'], old['major'], 'Other', old['year'], old['subjects']))
            db().execute('INSERT INTO student_details(id,active_study) VALUES(1,?)', (study.lastrowid,))
        initialize_study_xp(db())
        db().commit()

    def student_state():
        details = rows('SELECT first_name,last_name,email,bio,interests,photo_version,photo IS NOT NULL AS has_photo,active_study FROM student_details WHERE id=1')[0]
        details['studies'] = rows('SELECT * FROM student_studies ORDER BY id')
        return details

    def set_active_study(study_id):
        study = db().execute('SELECT * FROM student_studies WHERE id=?', (study_id,)).fetchone()
        if not study:
            return False
        db().execute('UPDATE student_details SET active_study=? WHERE id=1', (study_id,))
        db().execute('UPDATE profile SET university=?,major=?,year=?,subjects=? WHERE id=1',
                     (study['university'], study['major'], study['year'], study['subjects']))
        return True

    def passages(source):
        parts = re.split(r"(?<=[.!?])\s+|\n+", source["body"])
        return [p.strip() for p in parts if len(p.strip()) > 20]

    def extract_events(body, url):
        found = set()
        for line in re.split(r"\n|(?<=[.!?])\s+", body):
            match = re.search(r"\b(20\d\d-\d\d-\d\d)\b", line)
            if match:
                try:
                    date.fromisoformat(match.group(1))
                except ValueError:
                    continue
                title, day = line[:140].strip(), match.group(1)
                found.add((title, day))
                db().execute("INSERT OR IGNORE INTO events(title,day,source,type) VALUES(?,?,?,?)", (title, day, url, infer_event_type(line)))
        return found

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

    def pet_state():
        pet = rows("SELECT * FROM pet WHERE id=1")[0]
        xp = study_xp(db())
        level = 1 + xp // 50
        pet.update(xp=xp, level=level, form="Mini Cosmo" if level < 5 else "Student Cosmo" if level < 10 else "Scholar Cosmo" if level < 20 else "Master Cosmo",
                   unlocked=["lamp", "plant", "globe", "trophy"])
        return pet

    @app.get("/api/state")
    def state():
        profile = rows("SELECT * FROM profile")[0]
        university = profile["university"]
        pet = pet_state()
        return jsonify(profile=profile, student=student_state(), appearance=appearance_state(), sources=rows("SELECT id,title,url,demo FROM sources WHERE url IN (SELECT source_url FROM source_universities WHERE university=?)", (university,)),
                       events=rows("SELECT events.*, (SELECT substr(body,1,240) FROM sources WHERE url=events.source) AS source_excerpt FROM events WHERE source='manual' OR source IS NULL OR source IN (SELECT source_url FROM source_universities WHERE university=?) ORDER BY day", (university,)), activity=rows("SELECT * FROM activity ORDER BY id DESC LIMIT 12"),
                       decks=rows("SELECT id,topic,origin,difficulty,generation_mode FROM decks ORDER BY id DESC"),
                       pet=pet, hunger=hunger_state(db()), cosmetics=cosmetic_state(), daily=dict(daily_plan(), todos=rows("SELECT * FROM todo_items WHERE done=0 AND (due='' OR due<=?) ORDER BY CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END,id LIMIT 10", (date.today().isoformat(),)), exam_tasks=rows('SELECT t.*,p.event_id,e.title AS exam_title FROM exam_tasks t JOIN exam_plans p ON p.id=t.plan_id JOIN events e ON e.id=p.event_id WHERE t.day=? ORDER BY t.id', (date.today().isoformat(),)),
                       missed_plans=rows('SELECT e.id,e.title FROM exam_plans p JOIN events e ON e.id=p.event_id WHERE e.day>? AND EXISTS(SELECT 1 FROM exam_tasks t WHERE t.plan_id=p.id AND t.day<? AND t.done=0)', (date.today().isoformat(),date.today().isoformat()))), mistakes=rows("SELECT * FROM mistakes ORDER BY misses DESC"),
                       weak=rows("SELECT topic,AVG(score) AS score FROM activity WHERE kind='quiz' GROUP BY topic HAVING AVG(score)<0.8 ORDER BY AVG(score)"))

    def cosmetic_state():
        balance = db().execute("SELECT COALESCE(SUM(amount),0) FROM study_points").fetchone()[0]
        owned = {r["item"] for r in rows("SELECT item FROM owned_cosmetics")}
        equipped = {r["slot"]: r["item"] for r in rows("SELECT * FROM equipped_cosmetics")}
        return {"balance": balance, "free_testing": True, "equipped": equipped,
                "items": [dict(item, owned=item["cost"] == 0 or item["id"] in owned) for item in COSMETICS]}

    @app.post("/api/cosmetics")
    def customize():
        data = request.get_json()
        item = COSMETIC_BY_ID.get(data.get("item"))
        if not item or data.get("action") not in ("buy", "equip"):
            return jsonify(error="Unknown customization."), 400
        db().execute("BEGIN IMMEDIATE")
        owned = item["cost"] == 0 or db().execute("SELECT 1 FROM owned_cosmetics WHERE item=?", (item["id"],)).fetchone()
        if not owned:
            if data["action"] != "buy":
                return jsonify(error="Unlock this item first."), 400
            balance = db().execute("SELECT COALESCE(SUM(amount),0) FROM study_points").fetchone()[0]
            if balance < item["cost"]:
                return jsonify(error="Not enough study points."), 400
            db().execute("INSERT INTO owned_cosmetics(item) VALUES(?)", (item["id"],))
            db().execute("INSERT INTO study_points(amount,reason) VALUES(?,?)", (-item["cost"], "Cosmetic: " + item["id"]))
        db().execute("UPDATE equipped_cosmetics SET item=? WHERE slot=?", (item["id"], item["slot"]))
        if item["slot"] == "shelf":
            db().execute("UPDATE pet SET decoration=? WHERE id=1", (item["id"],))
        db().commit()
        return jsonify(ok=True)

    @app.post("/api/pet")
    def pet_action():
        data = request.get_json()
        if data.get("action") == "interact":
            # Track interactions for reactions without awarding study XP.
            db().execute("UPDATE pet SET interactions=interactions+1,last_interaction=CURRENT_TIMESTAMP WHERE id=1 AND (last_interaction='' OR julianday('now')-julianday(last_interaction)>=5.0/86400)")
        elif data.get("action") == "decorate":
            decoration = data.get("decoration")
            if decoration not in COSMETIC_BY_ID or COSMETIC_BY_ID[decoration]["slot"] != "shelf":
                return jsonify(error="Unknown decoration."), 400
            db().execute("UPDATE pet SET decoration=? WHERE id=1", (decoration,))
            db().execute("UPDATE equipped_cosmetics SET item=? WHERE slot='shelf'", (decoration,))
        else:
            return jsonify(error="Unknown action."), 400
        db().commit()
        return jsonify(ok=True)





    @app.get("/api/decks/<int:deck_id>")
    def get_deck(deck_id):
        found = rows("SELECT * FROM decks WHERE id=?", (deck_id,))
        if not found:
            return jsonify(error="Deck not found."), 404
        found[0]["cards"] = json.loads(found[0]["cards"])
        found[0]["reviewed"] = bool(db().execute("SELECT 1 FROM reviewed_decks WHERE deck_id=?", (deck_id,)).fetchone())
        for table, key in [('deck_ratings','rating'),('shared_deck_ratings','shared_rating')]:
            rating = db().execute(f'SELECT rating FROM {table} WHERE deck_id=?', (deck_id,)).fetchone()
            found[0][key] = rating[0] if rating else None
        return jsonify(found[0])

    @app.delete("/api/decks/<int:deck_id>")
    def delete_deck(deck_id):
        cursor = db().execute("DELETE FROM decks WHERE id=?", (deck_id,))
        if not cursor.rowcount:
            return jsonify(error="Deck not found."), 404
        db().execute("DELETE FROM reviewed_decks WHERE deck_id=?", (deck_id,))
        db().execute('DELETE FROM card_schedule WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM card_review_log WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM tutor_difficulties WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM deck_ratings WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM shared_deck_ratings WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM group_practice WHERE deck_id=?', (deck_id,))
        db().execute('UPDATE course_lessons SET deck_id=NULL WHERE deck_id=?', (deck_id,))
        db().execute('UPDATE study_courses SET deck_id=NULL WHERE deck_id=?', (deck_id,))
        db().commit()
        return jsonify(ok=True)

    def due_cards():
        today = date.today().isoformat()
        schedule = {(r['deck_id'], r['card_index']): r for r in rows('SELECT * FROM card_schedule')}
        mistakes = {(r['topic'], r['question']):r['misses'] for r in rows('SELECT * FROM mistakes')}
        due = []
        for deck in rows('SELECT id,topic,origin,generation_mode,cards FROM decks ORDER BY id'):
            for index, card in enumerate(json.loads(deck['cards'])):
                timing = schedule.get((deck['id'], index))
                if not timing or timing['due'] <= today:
                    due.append(dict(card, deck_id=deck['id'], index=index, topic=deck['topic'], origin=deck['origin'],
                                    generation_mode=deck['generation_mode'],
                                    due=timing['due'] if timing else today, new=not bool(timing)))
        return sorted(due, key=lambda c: (c['due'], c['new'], -mistakes.get((c['topic'], c['question']), 0), c['deck_id'], c['index']))

    def daily_plan():
        today = date.today().isoformat()
        due = len(due_cards())
        reviewed = db().execute('SELECT COUNT(*) FROM card_review_log WHERE day=?', (today,)).fetchone()[0]
        activity = {r['kind']:r['n'] for r in rows("SELECT kind,COUNT(*) AS n FROM activity WHERE date(created,'localtime')=? GROUP BY kind", (today,))}
        checked = bool(db().execute("SELECT 1 FROM quest_checks WHERE day=? AND quest='calendar'", (today,)).fetchone())
        has_decks = bool(db().execute('SELECT 1 FROM decks LIMIT 1').fetchone())
        tasks = []
        if due + reviewed:
            goal = min(5, due + reviewed)
            tasks.append({'id':'review','progress':min(reviewed, goal),'goal':goal})
        else:
            tasks.append({'id':'create','progress':min(activity.get('deck', 0), 1),'goal':1})
        if has_decks:
            tasks.append({'id':'duel','progress':min(activity.get('quiz', 0), 1),'goal':1})
        tasks.append({'id':'calendar','progress':int(checked),'goal':1})
        return {'day':today, 'due':due, 'reviewed':reviewed, 'tasks':tasks}

    @app.get('/api/reviews/due')
    def reviews_due():
        cards = due_cards()
        return jsonify(cards=cards[:50], total=len(cards))

    @app.get('/api/reviews/topic')
    def reviews_topic():
        topic = request.args.get('topic','')
        cards = []
        for deck in rows('SELECT id,topic,origin,generation_mode,cards FROM decks WHERE topic=? ORDER BY id',(topic,)):
            cards.extend(dict(card,deck_id=deck['id'],index=index,topic=deck['topic'],origin=deck['origin'],
                              generation_mode=deck['generation_mode'])
                         for index,card in enumerate(json.loads(deck['cards'])))
        return jsonify(cards=cards[:100],total=len(cards))

    @app.post('/api/reviews/<int:deck_id>/<int:card_index>')
    def rate_card(deck_id, card_index):
        data = request.get_json(silent=True) or {}
        rating = data.get('rating')
        if rating not in ('again','hard','good','easy'):
            return jsonify(error='Choose a valid review rating.'), 400
        deck = db().execute('SELECT cards FROM decks WHERE id=?', (deck_id,)).fetchone()
        if not deck or not 0 <= card_index < len(json.loads(deck['cards'])):
            return jsonify(error='Card not found.'), 404
        today = date.today()
        previous = db().execute('SELECT stage,due FROM card_schedule WHERE deck_id=? AND card_index=?', (deck_id,card_index)).fetchone()
        if previous and previous['due'] > today.isoformat() and data.get('practice') is not True:
            return jsonify(due=previous['due'], already_reviewed=True)
        stage = previous['stage'] if previous else 0
        if rating in ('again','hard'):
            stage, interval = 0, 1
        else:
            stage = min(4, stage + (2 if rating == 'easy' else 1))
            interval = (1, 3, 7, 14)[stage - 1]
        due = (today + timedelta(days=interval)).isoformat()
        db().execute('INSERT INTO card_schedule VALUES(?,?,?,?) ON CONFLICT(deck_id,card_index) DO UPDATE SET stage=excluded.stage,due=excluded.due',
                     (deck_id,card_index,stage,due))
        inserted = db().execute('INSERT OR IGNORE INTO card_review_log VALUES(?,?,?,?)', (deck_id,card_index,today.isoformat(),rating)).rowcount
        if inserted:
            db().execute('INSERT INTO study_points(amount,reason) VALUES(2,?)', ('Flashcard review',))
        if inserted or (data.get('practice') is True and data.get('review_session')):
            session = str(data.get('review_session') or f'{deck_id}:{card_index}')[:100]
            record_study(db(), 'review', session)
        db().commit()
        return jsonify(due=due, already_reviewed=not bool(inserted))

    @app.post('/api/quests/calendar')
    def check_calendar_quest():
        db().execute("INSERT OR IGNORE INTO quest_checks VALUES(?,'calendar')", (date.today().isoformat(),))
        db().commit()
        return jsonify(ok=True)

    @app.post("/api/decks/<int:deck_id>/review")
    def review_deck(deck_id):
        deck = db().execute("SELECT topic FROM decks WHERE id=?", (deck_id,)).fetchone()
        if not deck:
            return jsonify(error="Deck not found."), 404
        record_study(db(), 'review', f'deck-{deck_id}')
        inserted = db().execute("INSERT OR IGNORE INTO reviewed_decks(deck_id) VALUES(?)", (deck_id,)).rowcount
        if inserted:
            db().execute("INSERT INTO study_points(amount,reason) VALUES(10,?)", ("Reviewed: " + deck["topic"],))
        db().commit()
        return jsonify(earned=10 if inserted else 0)

    @app.post("/api/duel")
    def duel():
        data = request.get_json()
        topic = str(data.get("topic", "Study"))[:120]
        try:
            score = float(data.get("score", 0))
        except (TypeError, ValueError):
            return jsonify(error="Invalid score."), 400
        if not 0 <= score <= 1:
            return jsonify(error="Invalid score."), 400
        missed = data.get("missed", [])
        if not isinstance(missed, list):
            return jsonify(error="Invalid missed questions."), 400
        session_id = str(data.get("session_id") or "")[:100]
        comment = "Great work! Keep that momentum going." if score >= .8 else "Let's revisit this topic in the next round."
        if session_id:
            previous = db().execute("SELECT earned FROM duel_results WHERE session_id=?", (session_id,)).fetchone()
            if previous:
                return jsonify(ok=True, earned=previous["earned"], comment=comment)
            db().execute("INSERT INTO duel_results(session_id,earned) VALUES(?,?)", (session_id, 5 + round(score * 15)))
        db().execute("INSERT INTO activity(kind,topic,score) VALUES('quiz',?,?)", (topic, score))
        record_study(db(), 'duel', session_id or f'legacy-{uuid.uuid4()}')
        earned = 5 + round(score * 15)
        db().execute("INSERT INTO study_points(amount,reason) VALUES(?,?)", (earned, "Duel: " + topic))
        for question in missed[:20]:
            if isinstance(question, str):
                db().execute("INSERT INTO mistakes(topic,question) VALUES(?,?) ON CONFLICT(topic,question) DO UPDATE SET misses=misses+1", (topic, question[:1000]))
        deck_id = data.get('deck_id')
        if type(deck_id) is int and missed:
            deck = db().execute('SELECT cards FROM decks WHERE id=? AND topic=?', (deck_id, topic)).fetchone()
            if deck:
                for index, card in enumerate(json.loads(deck['cards'])):
                    if card.get('question') in missed:
                        db().execute('INSERT INTO card_schedule VALUES(?,?,0,?) ON CONFLICT(deck_id,card_index) DO UPDATE SET stage=0,due=excluded.due',
                                     (deck_id,index,date.today().isoformat()))
        db().commit()
        return jsonify(ok=True, earned=earned, comment=comment)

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
