import json
import base64
import io
import os
from urllib.error import URLError

from flask import jsonify, render_template, request, send_file
from PIL import Image, UnidentifiedImageError
import pymupdf


KINDS = {
    "project": "Projects",
    "experience": "Experience",
    "certificate": "Certificates",
    "achievement": "Achievements",
}
KINDS_PL = {"project": "Projekty", "experience": "Doświadczenie", "certificate": "Certyfikaty", "achievement": "Osiągnięcia"}
STYLES = ("classic", "modern", "academic", "technical")
TAG_LEVELS = {'language': ('A1','A2','B1','B2','C1','C2','Native'),
              'skill': ('','Beginner','Intermediate','Advanced'), 'interest': ('',)}


def register_career(app, db, rows, model_text, ai_available):
    def profile():
        saved = rows("SELECT * FROM career_profile WHERE id=1")[0]
        automatic = student_defaults()
        return {key: saved[key] or automatic.get(key, '') for key in ('name','headline','email','location')}

    def student_defaults():
        student = rows('SELECT first_name,last_name,email,bio,active_study,photo_version,photo IS NOT NULL AS has_photo FROM student_details WHERE id=1')[0]
        education = rows('SELECT id,university,major,degree,specialty,year,subjects FROM student_studies ORDER BY id')
        active = next((s for s in education if s['id'] == student['active_study']), None)
        headline = (active or {}).get('major', '')
        return {'name':' '.join(v for v in (student['first_name'], student['last_name']) if v),
                'email':student['email'], 'headline':headline, 'bio':student['bio'],
                'education':education, 'has_photo':bool(student['has_photo']), 'photo_version':student['photo_version']}

    def entries():
        return rows("SELECT e.*, EXISTS(SELECT 1 FROM career_images i WHERE i.entry_id=e.id) AS has_image FROM career_entries e ORDER BY id DESC")

    def clean_entry(data):
        kind = data.get("kind", "")
        title = str(data.get("title", "")).strip()[:160]
        url = str(data.get("url", "")).strip()[:500]
        if kind not in KINDS or not title:
            return None, "Choose a category and enter a title."
        if url and not url.startswith(("https://", "http://")):
            return None, "Use an HTTP or HTTPS link."
        return (kind, title, str(data.get("organization", "")).strip()[:160],
                str(data.get("period", "")).strip()[:100],
                str(data.get("description", "")).strip()[:5000], url), None

    @app.get("/api/career")
    def career_state():
        drafts = {}
        for draft in rows("SELECT * FROM career_drafts"):
            drafts[draft["kind"]] = {"intro": draft["intro"], "entry_ids": json.loads(draft["entry_ids"]), "style": draft["style"], "language": draft["language"],
                                    'education_ids':json.loads(draft['education_ids'] or '[]'), 'include_photo':bool(draft['include_photo']),
                                    'tag_ids':json.loads(draft['tag_ids'] or '[]')}
        return jsonify(profile=profile(), student=student_defaults(), entries=entries(), tags=rows('SELECT * FROM career_tags ORDER BY kind,label'),
                       drafts=drafts, kinds=KINDS, ai_available=ai_available())

    @app.route('/api/career/tags', methods=['POST'])
    @app.route('/api/career/tags/<int:tag_id>', methods=['POST', 'DELETE'])
    def career_tag(tag_id=None):
        if tag_id is not None and not db().execute('SELECT 1 FROM career_tags WHERE id=?', (tag_id,)).fetchone():
            return jsonify(error='Entry not found.'), 404
        if request.method == 'DELETE':
            db().execute('DELETE FROM career_tags WHERE id=?', (tag_id,))
            for draft in rows('SELECT kind,tag_ids FROM career_drafts'):
                ids = [i for i in json.loads(draft['tag_ids'] or '[]') if i != tag_id]
                db().execute('UPDATE career_drafts SET tag_ids=? WHERE kind=?', (json.dumps(ids), draft['kind']))
            db().commit()
            return jsonify(ok=True)
        data = request.get_json(silent=True) or {}
        kind, label, level = data.get('kind'), str(data.get('label', '')).strip()[:100], data.get('level', '')
        if kind not in TAG_LEVELS or not label or level not in TAG_LEVELS[kind]:
            return jsonify(error='Enter a name and a valid level.'), 400
        if tag_id is None:
            tag_id = db().execute('INSERT INTO career_tags(kind,label,level) VALUES(?,?,?)', (kind,label,level)).lastrowid
        else:
            db().execute('UPDATE career_tags SET kind=?,label=?,level=? WHERE id=?', (kind,label,level,tag_id))
        db().commit()
        return jsonify(id=tag_id, kind=kind, label=label, level=level)

    @app.post("/api/career/profile")
    def career_profile():
        data = request.get_json()
        automatic = student_defaults()
        values = []
        for key in ('name','headline','email','location'):
            value = str(data.get(key, '')).strip()[:160]
            values.append('' if key in automatic and value == automatic[key] else value)
        db().execute("UPDATE career_profile SET name=?,headline=?,email=?,location=? WHERE id=1", values)
        db().commit()
        return jsonify(ok=True)

    @app.post("/api/career/entries")
    def career_add():
        values, error = clean_entry(request.get_json())
        if error:
            return jsonify(error=error), 400
        cursor = db().execute("INSERT INTO career_entries(kind,title,organization,period,description,url) VALUES(?,?,?,?,?,?)", values)
        db().commit()
        return jsonify(id=cursor.lastrowid)

    @app.post("/api/career/entries/<int:entry_id>")
    def career_edit(entry_id):
        values, error = clean_entry(request.get_json())
        if error:
            return jsonify(error=error), 400
        cursor = db().execute("UPDATE career_entries SET kind=?,title=?,organization=?,period=?,description=?,url=? WHERE id=?", (*values, entry_id))
        db().commit()
        return jsonify(ok=True) if cursor.rowcount else (jsonify(error="Entry not found."), 404)

    @app.delete("/api/career/entries/<int:entry_id>")
    def career_delete(entry_id):
        cursor = db().execute("DELETE FROM career_entries WHERE id=?", (entry_id,))
        if cursor.rowcount:
            db().execute("DELETE FROM career_images WHERE entry_id=?", (entry_id,))
            db().execute("DELETE FROM media_images WHERE kind='career' AND owner_id=?", (entry_id,))
            for draft in rows("SELECT kind,entry_ids FROM career_drafts"):
                ids = [i for i in json.loads(draft["entry_ids"]) if i != entry_id]
                db().execute("UPDATE career_drafts SET entry_ids=? WHERE kind=?", (json.dumps(ids), draft["kind"]))
        db().commit()
        return jsonify(ok=True) if cursor.rowcount else (jsonify(error="Entry not found."), 404)

    @app.route("/api/career/entries/<int:entry_id>/image", methods=["GET", "POST", "DELETE"])
    def career_image(entry_id):
        if not db().execute("SELECT 1 FROM career_entries WHERE id=?", (entry_id,)).fetchone():
            return jsonify(error="Entry not found."), 404
        if request.method == "GET":
            image = db().execute("SELECT image FROM career_images WHERE entry_id=?", (entry_id,)).fetchone()
            return send_file(io.BytesIO(image["image"]), mimetype="image/jpeg") if image else (jsonify(error="Image not found."), 404)
        if request.method == "DELETE":
            db().execute("DELETE FROM career_images WHERE entry_id=?", (entry_id,))
        else:
            upload = request.files.get("image")
            if not upload:
                return jsonify(error="Choose an image."), 400
            try:
                with Image.open(upload.stream) as image:
                    image.thumbnail((1600, 1200))
                    buffer = io.BytesIO()
                    image.convert("RGB").save(buffer, "JPEG", quality=85)
            except (UnidentifiedImageError, OSError, ValueError):
                return jsonify(error="Could not read the image."), 400
            db().execute("INSERT INTO career_images(entry_id,image) VALUES(?,?) ON CONFLICT(entry_id) DO UPDATE SET image=excluded.image", (entry_id, buffer.getvalue()))
        db().commit()
        return jsonify(ok=True)

    @app.post("/api/career/intro")
    def career_intro():
        if not ai_available():
            return jsonify(error="Configure an API key to use AI writing."), 503
        data = request.get_json()
        ids = data.get("entry_ids", [])
        if data.get("kind") not in ("cv", "portfolio") or not isinstance(ids, list):
            return jsonify(error="Choose a document and entries."), 400
        selected = [{k: entry[k] for k in ("kind","title","organization","period","description")} for entry in entries() if entry["id"] in ids]
        if not selected:
            return jsonify(error="Select at least one entry first."), 400
        language = "Polish" if data.get("language") == "pl" else "English"
        try:
            intro = model_text([
                {"role":"system","content":"Write a short professional introduction using only the supplied facts. Do not invent qualifications or results. Return plain text."},
                {"role":"user","content":f"Document: {data['kind']}. Language: {language}. Entries: " + json.dumps(selected, ensure_ascii=False)}
            ])
        except (URLError, OSError, KeyError, ValueError, IndexError, TypeError):
            return jsonify(error="The configured model is unavailable."), 502
        return jsonify(intro=intro[:5000])

    @app.post("/api/career/render")
    def career_render():
        data = request.get_json()
        kind = data.get("kind")
        style = data.get("style", "classic")
        language = data.get("language", "en")
        selected = data.get("entry_ids", [])
        education_ids = data.get('education_ids', [])
        tag_ids = data.get('tag_ids', [])
        include_photo = data.get('include_photo', False) is True
        if kind not in ("cv", "portfolio") or style not in STYLES or language not in ("en", "pl") or not isinstance(selected, list) or not all(type(i) is int for i in selected):
            return jsonify(error="Choose a document and valid entries."), 400
        if not isinstance(education_ids, list) or not all(type(i) is int for i in education_ids):
            return jsonify(error='Choose valid education entries.'), 400
        if not isinstance(tag_ids, list) or not all(type(i) is int for i in tag_ids):
            return jsonify(error='Choose valid skills and interests.'), 400
        person = profile()
        if not person["name"]:
            return jsonify(error="Enter your name in the career profile first."), 400
        available = {entry["id"]: entry for entry in entries()}
        selected = list(dict.fromkeys(i for i in selected if i in available))
        intro = str(data.get("intro", "")).strip()[:5000]
        if kind == "portfolio":
            for entry_id in selected:
                images = rows("SELECT image FROM media_images WHERE kind='career' AND owner_id=? ORDER BY id", (entry_id,))
                if not images:
                    images = rows("SELECT image FROM career_images WHERE entry_id=?", (entry_id,))
                available[entry_id]['image_data_list'] = [base64.b64encode(image['image']).decode('ascii') for image in images]
        labels = KINDS_PL if language == "pl" else KINDS
        groups = [{"title": label, "entries": [available[i] for i in selected if available[i]["kind"] == key]}
                  for key, label in labels.items()]
        groups = [group for group in groups if group["entries"]]
        student = student_defaults()
        education = [s for s in student['education'] if s['id'] in education_ids]
        tags = [t for t in rows('SELECT * FROM career_tags ORDER BY kind,label') if t['id'] in tag_ids]
        photo = None
        if include_photo and student['has_photo']:
            image = db().execute('SELECT photo FROM student_details WHERE id=1').fetchone()[0]
            photo = base64.b64encode(image).decode('ascii')
        html = render_template("career_document.html", kind=kind, person=person, intro=intro, groups=groups, style=style, language=language, education=education, photo=photo, tags=tags)
        db().execute("INSERT INTO career_drafts(kind,intro,entry_ids,style,language,education_ids,include_photo,tag_ids) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(kind) DO UPDATE SET intro=excluded.intro,entry_ids=excluded.entry_ids,style=excluded.style,language=excluded.language,education_ids=excluded.education_ids,include_photo=excluded.include_photo,tag_ids=excluded.tag_ids",
                     (kind, intro, json.dumps(selected), style, language, json.dumps([s['id'] for s in education]), int(include_photo), json.dumps([t['id'] for t in tags])))
        db().commit()
        return jsonify(html=html, filename=kind + ".html")

    @app.post("/api/career/pdf")
    def career_pdf():
        result = career_render()
        if isinstance(result, tuple):
            return result
        html = result.get_json()["html"]
        try:
            with pymupdf.open("html", html.encode("utf-8")) as document:
                document.layout(width=595, height=842, fontsize=11)
                pdf = document.convert_to_pdf()
        except (ValueError, RuntimeError):
            return jsonify(error="Could not create the PDF. Try Print / Save PDF."), 500
        return send_file(io.BytesIO(pdf), mimetype="application/pdf", as_attachment=True,
                         download_name=request.get_json()["kind"] + ".pdf")
