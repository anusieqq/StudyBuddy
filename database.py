"""SQLite schema, migrations and initial demo records."""
import json
from datetime import date, timedelta

from demo_data import DEMO_PAGES
from exam_plans import infer_event_type
from study_hunger import initialize_study_xp


def initialize_database(db, rows):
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

