"""Personal tasks and study notes stored in the workspace database."""
from datetime import date

from flask import jsonify, request


def register_organizer(app, db, rows):
    @app.get('/api/organizer')
    def organizer_state():
        return jsonify(todos=rows('SELECT * FROM todo_items ORDER BY done, CASE priority WHEN \'high\' THEN 0 WHEN \'normal\' THEN 1 ELSE 2 END, due, id DESC'),
                       notes=rows('SELECT * FROM study_notes ORDER BY pinned DESC, updated DESC, id DESC'))

    @app.route('/api/organizer/todos', methods=['POST'])
    @app.route('/api/organizer/todos/<int:item_id>', methods=['POST','DELETE'])
    def organizer_todo(item_id=None):
        if item_id is not None and not db().execute('SELECT 1 FROM todo_items WHERE id=?', (item_id,)).fetchone():
            return jsonify(error='Task not found.'), 404
        if request.method == 'DELETE':
            db().execute('DELETE FROM todo_items WHERE id=?', (item_id,)); db().commit()
            return jsonify(ok=True)
        data = request.get_json(silent=True) or {}
        title = str(data.get('title','')).strip()[:160]
        detail = str(data.get('detail','')).strip()[:2000]
        due = str(data.get('due','')).strip()
        priority = data.get('priority','normal')
        done = data.get('done',False)
        if not title or priority not in ('low','normal','high') or type(done) is not bool:
            return jsonify(error='Enter a task title and valid priority.'), 400
        if due:
            try: due = date.fromisoformat(due).isoformat()
            except ValueError: return jsonify(error='Choose a valid due date.'), 400
        values = (title,detail,due,priority,int(done))
        if item_id is None:
            item_id = db().execute('INSERT INTO todo_items(title,detail,due,priority,done) VALUES(?,?,?,?,?)', values).lastrowid
        else:
            db().execute('UPDATE todo_items SET title=?,detail=?,due=?,priority=?,done=? WHERE id=?', (*values,item_id))
        db().commit(); return jsonify(id=item_id)

    @app.route('/api/organizer/notes', methods=['POST'])
    @app.route('/api/organizer/notes/<int:note_id>', methods=['POST','DELETE'])
    def organizer_note(note_id=None):
        if note_id is not None and not db().execute('SELECT 1 FROM study_notes WHERE id=?', (note_id,)).fetchone():
            return jsonify(error='Note not found.'), 404
        if request.method == 'DELETE':
            db().execute('DELETE FROM study_notes WHERE id=?', (note_id,)); db().commit()
            return jsonify(ok=True)
        data = request.get_json(silent=True) or {}
        title = str(data.get('title','')).strip()[:160]
        subject = str(data.get('subject','')).strip()[:120]
        body = str(data.get('body','')).strip()[:30000]
        pinned = data.get('pinned',False)
        if not title or type(pinned) is not bool:
            return jsonify(error='Enter a note title.'), 400
        values = (title,subject,body,int(pinned))
        if note_id is None:
            note_id = db().execute('INSERT INTO study_notes(title,subject,body,pinned) VALUES(?,?,?,?)', values).lastrowid
        else:
            db().execute('UPDATE study_notes SET title=?,subject=?,body=?,pinned=?,updated=CURRENT_TIMESTAMP WHERE id=?', (*values,note_id))
        db().commit(); return jsonify(id=note_id)
