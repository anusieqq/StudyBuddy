"""Student profile and education routes."""
import io
import re
from flask import jsonify, request, send_file
from PIL import Image, ImageOps, UnidentifiedImageError


def register_student_routes(app, db, rows, set_active_study):
    @app.post("/api/profile")
    def profile():
        data = request.get_json()
        try:
            year = int(data.get("year", 0))
        except (ValueError, TypeError):
            return jsonify(error="Invalid year"), 400
        if not 1 <= year <= 10 or not data.get("major", "").strip() or not data.get("university", "").strip():
            return jsonify(error="Complete all profile fields."), 400
        db().execute("UPDATE profile SET major=?,year=?,university=?,subjects=? WHERE id=1", (data["major"].strip()[:120], year, data["university"].strip()[:120], str(data.get("subjects", ""))[:500]))
        db().execute('UPDATE student_studies SET major=?,year=?,university=?,subjects=? WHERE id=(SELECT active_study FROM student_details WHERE id=1)',
                     (data['major'].strip()[:120], year, data['university'].strip()[:120], str(data.get('subjects', ''))[:500]))
        db().commit()
        return jsonify(ok=True)

    @app.post('/api/student')
    def save_student():
        data = request.get_json(silent=True) or {}
        first, last = (str(data.get(k, '')).strip()[:80] for k in ('first_name', 'last_name'))
        email, bio = str(data.get('email', '')).strip()[:254], str(data.get('bio', '')).strip()[:500]
        interests = str(data.get('interests','')).strip()[:1000]
        studies, active = data.get('studies'), data.get('active_index')
        if not first or not last or (email and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email)):
            return jsonify(error='Enter your first and last name and a valid email if provided.'), 400
        if not isinstance(studies, list) or not 1 <= len(studies) <= 12 or type(active) is not int or not 0 <= active < len(studies):
            return jsonify(error='Add at least one study programme and select an active one.'), 400
        existing = {r['id'] for r in rows('SELECT id FROM student_studies')}
        seen, clean = set(), []
        for study in studies:
            if not isinstance(study, dict):
                return jsonify(error='Invalid study programme.'), 400
            ident = study.get('id')
            if ident is not None and (type(ident) is not int or ident not in existing or ident in seen):
                return jsonify(error='Invalid study programme.'), 400
            if ident is not None:
                seen.add(ident)
            university, major, specialty, subjects = (str(study.get(k, '')).strip()[:limit] for k, limit in
                (('university', 120), ('major', 120), ('specialty', 120), ('subjects', 500)))
            degree = study.get('degree')
            try:
                year = int(study.get('year', 0))
            except (TypeError, ValueError):
                year = 0
            if not university or not major or degree not in ('Bachelor', 'Engineer', 'Master', 'Doctorate', 'Other') or not 1 <= year <= 10:
                return jsonify(error='Complete the university, major, degree and year for each programme.'), 400
            clean.append((ident, university, major, degree, specialty, year, subjects))
        ids = []
        for ident, *values in clean:
            if ident is None:
                ident = db().execute('INSERT INTO student_studies(university,major,degree,specialty,year,subjects) VALUES(?,?,?,?,?,?)', values).lastrowid
            else:
                db().execute('UPDATE student_studies SET university=?,major=?,degree=?,specialty=?,year=?,subjects=? WHERE id=?', (*values, ident))
            ids.append(ident)
        for ident in existing - set(ids):
            db().execute('DELETE FROM student_studies WHERE id=?', (ident,))
        db().execute('UPDATE student_details SET first_name=?,last_name=?,email=?,bio=?,interests=? WHERE id=1', (first, last, email, bio, interests))
        set_active_study(ids[active])
        db().commit()
        return jsonify(ok=True)

    @app.post('/api/student/active')
    def active_student():
        ident = (request.get_json(silent=True) or {}).get('id')
        if type(ident) is not int or not set_active_study(ident):
            return jsonify(error='Study programme not found.'), 404
        db().commit()
        return jsonify(ok=True)

    @app.route('/api/student/photo', methods=['GET', 'POST', 'DELETE'])
    def student_photo():
        if request.method == 'GET':
            photo = db().execute('SELECT photo FROM student_details WHERE id=1').fetchone()[0]
            return send_file(io.BytesIO(photo), mimetype='image/jpeg') if photo else (jsonify(error='Photo not found.'), 404)
        if request.method == 'DELETE':
            db().execute('UPDATE student_details SET photo=NULL,photo_version=photo_version+1 WHERE id=1')
        else:
            upload = request.files.get('photo')
            if not upload:
                return jsonify(error='Choose a photo.'), 400
            try:
                with Image.open(upload.stream) as image:
                    image = ImageOps.exif_transpose(image).convert('RGB')
                    image = ImageOps.fit(image, (512, 512))
                    buffer = io.BytesIO()
                    image.save(buffer, 'JPEG', quality=85)
            except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
                return jsonify(error='Could not read the photo.'), 400
            db().execute('UPDATE student_details SET photo=?,photo_version=photo_version+1 WHERE id=1', (buffer.getvalue(),))
        db().commit()
        return jsonify(ok=True)
