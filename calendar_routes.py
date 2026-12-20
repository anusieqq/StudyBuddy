"""Calendar event editing routes."""
import sqlite3
from datetime import date
from flask import jsonify, request
from calendar_exchange import TYPES as EVENT_TYPES


def register_calendar_routes(app, db, infer_event_type):
    @app.post("/api/events")
    def add_event():
        data = request.get_json()
        try:
            day = date.fromisoformat(data.get("day", "")).isoformat()
        except (TypeError, ValueError):
            return jsonify(error="Choose a valid date."), 400
        title = data.get("title", "").strip()
        if not title:
            return jsonify(error="Enter a title."), 400
        event_type = data.get('type') or infer_event_type(title)
        if event_type not in EVENT_TYPES:
            return jsonify(error='Choose a valid deadline type.'), 400
        cursor = db().execute("INSERT OR IGNORE INTO events(title,day,source,type) VALUES(?,?,?,?)", (title[:140], day, "manual", event_type))
        db().commit()
        return jsonify(ok=True, duplicate=not bool(cursor.rowcount))

    @app.route("/api/events/<int:event_id>", methods=["POST", "DELETE"])
    def manage_event(event_id):
        event = db().execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
        if not event:
            return jsonify(error="Deadline not found."), 404
        if request.method == "DELETE":
            plan = db().execute('SELECT id FROM exam_plans WHERE event_id=?', (event_id,)).fetchone()
            if plan:
                db().execute('DELETE FROM exam_tasks WHERE plan_id=?', (plan['id'],))
                db().execute('DELETE FROM exam_plans WHERE id=?', (plan['id'],))
            db().execute("DELETE FROM events WHERE id=?", (event_id,))
        else:
            if event["source"] != "manual":
                return jsonify(error="Only manually added deadlines can be edited."), 400
            data = request.get_json()
            title = str(data.get("title", "")).strip()[:140]
            try:
                day = date.fromisoformat(data.get("day", "")).isoformat()
            except (TypeError, ValueError):
                return jsonify(error="Choose a valid date."), 400
            if not title:
                return jsonify(error="Enter a title."), 400
            try:
                event_type = data.get('type') or event['type']
                if event_type not in EVENT_TYPES:
                    return jsonify(error='Choose a valid deadline type.'), 400
                db().execute("UPDATE events SET title=?,day=?,type=? WHERE id=?", (title, day, event_type, event_id))
            except sqlite3.IntegrityError:
                return jsonify(error="A deadline with this title and date already exists."), 409
        db().commit()
        return jsonify(ok=True)
