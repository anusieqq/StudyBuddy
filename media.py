"""Image galleries for profile photos, backgrounds and career entries."""
import io

from flask import jsonify, request, send_file
from PIL import Image, ImageOps, UnidentifiedImageError


def register_media(app, db, rows):
    def active_image(kind, owner):
        if kind == 'student' and owner == 1:
            row = db().execute('SELECT photo FROM student_details WHERE id=1').fetchone()
        elif kind == 'background' and owner == 1:
            row = db().execute('SELECT image FROM appearance WHERE id=1').fetchone()
        elif kind == 'career' and db().execute('SELECT 1 FROM career_entries WHERE id=?', (owner,)).fetchone():
            row = db().execute('SELECT image FROM career_images WHERE entry_id=?', (owner,)).fetchone()
        else:
            raise ValueError('Gallery not found.')
        return row[0] if row else None

    def activate(kind, owner, image):
        if kind == 'student':
            db().execute('UPDATE student_details SET photo=?,photo_version=photo_version+1 WHERE id=1', (image,))
        elif kind == 'background':
            db().execute("UPDATE appearance SET image=?,image_version=image_version+1,background=CASE WHEN ? IS NOT NULL THEN 'custom' WHEN background='custom' THEN 'plain' ELSE background END WHERE id=1", (image,image))
        elif image is None:
            db().execute('DELETE FROM career_images WHERE entry_id=?', (owner,))
        else:
            db().execute('INSERT INTO career_images(entry_id,image) VALUES(?,?) ON CONFLICT(entry_id) DO UPDATE SET image=excluded.image', (owner,image))

    def seed(kind, owner, current):
        if current and not db().execute('SELECT 1 FROM media_images WHERE kind=? AND owner_id=? AND image=?', (kind,owner,current)).fetchone():
            db().execute('INSERT INTO media_images(kind,owner_id,name,image) VALUES(?,?,?,?)', (kind,owner,'Current image',current))

    def listing(kind, owner):
        current = active_image(kind, owner)
        return [dict(id=r['id'], name=r['name'], active=bool(r['active']))
                for r in rows('SELECT id,name,image=? AS active FROM media_images WHERE kind=? AND owner_id=? ORDER BY id DESC', (current,kind,owner))]

    @app.route('/api/media/<kind>/<int:owner>', methods=['GET','POST'])
    def media_gallery(kind, owner):
        try:
            current = active_image(kind, owner)
        except ValueError as exc:
            return jsonify(error=str(exc)), 404
        if request.method == 'GET':
            seed(kind, owner, current); db().commit()
            return jsonify(images=listing(kind, owner))
        files = [f for f in request.files.getlist('images') if f.filename]
        if not 1 <= len(files) <= 20:
            return jsonify(error='Choose between 1 and 20 images.'), 400
        prepared = []
        for upload in files:
            data = upload.read(12*1024*1024+1)
            if len(data) > 12*1024*1024:
                return jsonify(error='Each image must be under 12 MB.'), 400
            try:
                with Image.open(io.BytesIO(data)) as original:
                    image = ImageOps.exif_transpose(original).convert('RGB')
                    if kind == 'student':
                        image = ImageOps.fit(image, (512,512))
                    else:
                        image.thumbnail((1920,1200) if kind == 'background' else (1600,1200))
                    out = io.BytesIO(); image.save(out, 'JPEG', quality=85)
                    prepared.append((upload.filename[:160], out.getvalue()))
            except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
                return jsonify(error='Could not read one of the images.'), 400
        seed(kind, owner, current)
        for name, image in prepared:
            db().execute('INSERT INTO media_images(kind,owner_id,name,image) VALUES(?,?,?,?)', (kind,owner,name,image))
        activate(kind, owner, prepared[0][1]); db().commit()
        return jsonify(images=listing(kind, owner))

    @app.route('/api/media/<kind>/<int:owner>/<int:image_id>', methods=['GET','DELETE'])
    def media_item(kind, owner, image_id):
        try:
            current = active_image(kind, owner)
        except ValueError as exc:
            return jsonify(error=str(exc)), 404
        row = db().execute('SELECT image FROM media_images WHERE id=? AND kind=? AND owner_id=?', (image_id,kind,owner)).fetchone()
        if not row:
            return jsonify(error='Image not found.'), 404
        if request.method == 'GET':
            return send_file(io.BytesIO(row['image']), mimetype='image/jpeg')
        db().execute('DELETE FROM media_images WHERE id=?', (image_id,))
        if row['image'] == current:
            other = db().execute('SELECT image FROM media_images WHERE kind=? AND owner_id=? ORDER BY id DESC LIMIT 1', (kind,owner)).fetchone()
            activate(kind, owner, other['image'] if other else None)
        db().commit()
        return jsonify(images=listing(kind, owner))

    @app.post('/api/media/<kind>/<int:owner>/<int:image_id>/use')
    def media_use(kind, owner, image_id):
        try:
            active_image(kind, owner)
        except ValueError as exc:
            return jsonify(error=str(exc)), 404
        row = db().execute('SELECT image FROM media_images WHERE id=? AND kind=? AND owner_id=?', (image_id,kind,owner)).fetchone()
        if not row:
            return jsonify(error='Image not found.'), 404
        activate(kind, owner, row['image']); db().commit()
        return jsonify(images=listing(kind, owner))
