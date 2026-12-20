import json

from flask import jsonify, render_template, request


KINDS = {
    "project": "Projects",
    "experience": "Experience",
    "certificate": "Certificates",
    "achievement": "Achievements",
}


def register_career(app, db, rows):
    def profile():
        return rows("SELECT * FROM career_profile WHERE id=1")[0]

    def entries():
        return rows("SELECT * FROM career_entries ORDER BY id DESC")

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
            drafts[draft["kind"]] = {"intro": draft["intro"], "entry_ids": json.loads(draft["entry_ids"])}
        return jsonify(profile=profile(), entries=entries(), drafts=drafts, kinds=KINDS)

    @app.post("/api/career/profile")
    def career_profile():
        data = request.get_json()
        values = tuple(str(data.get(key, "")).strip()[:160] for key in ("name", "headline", "email", "location"))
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
            for draft in rows("SELECT kind,entry_ids FROM career_drafts"):
                ids = [i for i in json.loads(draft["entry_ids"]) if i != entry_id]
                db().execute("UPDATE career_drafts SET entry_ids=? WHERE kind=?", (json.dumps(ids), draft["kind"]))
        db().commit()
        return jsonify(ok=True) if cursor.rowcount else (jsonify(error="Entry not found."), 404)

    @app.post("/api/career/render")
    def career_render():
        data = request.get_json()
        kind = data.get("kind")
        selected = data.get("entry_ids", [])
        if kind not in ("cv", "portfolio") or not isinstance(selected, list) or not all(type(i) is int for i in selected):
            return jsonify(error="Choose a document and valid entries."), 400
        person = profile()
        if not person["name"]:
            return jsonify(error="Enter your name in the career profile first."), 400
        available = {entry["id"]: entry for entry in entries()}
        selected = list(dict.fromkeys(i for i in selected if i in available))
        intro = str(data.get("intro", "")).strip()[:5000]
        groups = [{"title": label, "entries": [available[i] for i in selected if available[i]["kind"] == key]}
                  for key, label in KINDS.items()]
        groups = [group for group in groups if group["entries"]]
        html = render_template("career_document.html", kind=kind, person=person, intro=intro, groups=groups)
        db().execute("INSERT INTO career_drafts(kind,intro,entry_ids) VALUES(?,?,?) ON CONFLICT(kind) DO UPDATE SET intro=excluded.intro,entry_ids=excluded.entry_ids",
                     (kind, intro, json.dumps(selected)
                     ))
        db().commit()
        return jsonify(html=html, filename=kind + ".html")
