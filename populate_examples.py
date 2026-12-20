"""Add clearly labelled examples to the current StudyBuddy workspace.

Existing personal fields, entries and selections are preserved. Safe to run again.
"""
import io
import json
import os
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from app import create_app


def illustration(title, subtitle, size=(640, 400)):
    image = Image.new('RGB', size, '#dce8d4')
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype('arial.ttf', 34)
        small = ImageFont.truetype('arial.ttf', 19)
    except OSError:
        font = small = ImageFont.load_default()
    w, h = size
    draw.rounded_rectangle((14, 14, w-14, h-14), radius=20, fill='#f8efd9', outline='#55705d', width=3)
    draw.rounded_rectangle((30, 30, w-30, 85), radius=10, fill='#55705d')
    draw.text((45, 37), title, font=font, fill='#ffffff')
    draw.text((45, 100), subtitle, font=small, fill='#334b3d')
    for i, width in enumerate((0.72, 0.48, 0.85)):
        y = 155 + i * 58
        draw.rounded_rectangle((45, y, w-45, y+30), radius=8, fill='#e1d7bc')
        draw.rounded_rectangle((45, y, 45 + int((w-90)*width), y+30), radius=8, fill=('#779b83','#bd805c','#7b91a8')[i])
    buffer = io.BytesIO(); image.save(buffer, 'JPEG', quality=85)
    return buffer.getvalue()


def main():
    app = create_app()
    path = Path(app.config['DATABASE'])
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        student = db.execute('SELECT * FROM student_details WHERE id=1').fetchone()
        db.execute("UPDATE student_details SET email=CASE WHEN email='' THEN 'student@example.com' ELSE email END, "
                   "bio=CASE WHEN bio='' THEN ? ELSE bio END WHERE id=1",
                   ('Demo: Interesuję się tworzeniem projektów, pracą zespołową i nauką nowych technologii.',))
        if not student['photo']:
            initials = ((student['first_name'] or 'S')[0] + (student['last_name'] or '')[:1]).upper()
            image = Image.new('RGB', (512, 512), '#c9dcc5')
            draw = ImageDraw.Draw(image)
            draw.ellipse((35,35,477,477), fill='#779b83', outline='#55705d', width=6)
            try: font = ImageFont.truetype('arial.ttf', 150)
            except OSError: font = ImageFont.load_default(size=120)
            draw.text((256,256), initials, fill='#fff4dc', font=font, anchor='mm')
            buffer = io.BytesIO(); image.save(buffer, 'JPEG', quality=85)
            db.execute('UPDATE student_details SET photo=?,photo_version=photo_version+1 WHERE id=1', (buffer.getvalue(),))
        university = 'Northstar Demo University'
        if not db.execute('SELECT 1 FROM student_studies WHERE university=?', (university,)).fetchone():
            db.execute('INSERT INTO student_studies(university,major,degree,specialty,year,subjects) VALUES(?,?,?,?,?,?)',
                       (university, 'Digital Design [Demo]', 'Bachelor', 'Interaction design', 2, 'Typography, Prototyping'))
        for slug in ('scholarships', 'enrolment', 'exams'):
            if db.execute('SELECT 1 FROM sources WHERE url=?', ('/demo/' + slug,)).fetchone():
                db.execute('INSERT OR IGNORE INTO source_universities VALUES(?,?)', ('/demo/' + slug, university))
        for title, offset in [('Project presentation [Demo]', 3), ('Lab report [Demo]', 7), ('Exam preparation [Demo]', 14)]:
            if not db.execute('SELECT 1 FROM events WHERE title=?', (title,)).fetchone():
                db.execute('INSERT INTO events(title,day,source) VALUES(?,?,?)', (title,(date.today()+timedelta(days=offset)).isoformat(),'manual'))
        decks = [
            ('Data structures [Demo]', 'Basic', [
                ('What is a stack?', 'A last-in, first-out collection.'),
                ('What is a queue?', 'A first-in, first-out collection.'),
                ('What is a linked list?', 'A sequence of nodes connected by references.')]),
            ('Database design [Demo]', 'Intermediate', [
                ('What is a primary key?', 'A value or set of values that identifies a row.'),
                ('What is a foreign key?', 'A reference to a key in another table.'),
                ('What is normalization?', 'Organizing data to reduce redundancy.')]),
            ('Sorting complexity [Demo]', 'Advanced', [
                ('What is quicksort average complexity?', 'O(n log n).'),
                ('What is quicksort worst-case complexity?', 'O(n²).'),
                ('Why is merge sort stable?', 'A stable merge preserves the order of equal elements.')])]
        for topic, difficulty, cards in decks:
            if not db.execute('SELECT 1 FROM decks WHERE topic=?', (topic,)).fetchone():
                content = [{'question':q,'answer':a} for q,a in cards]
                db.execute('INSERT INTO decks(topic,origin,difficulty,cards) VALUES(?,?,?,?)',
                           (topic,'Topic overview',difficulty,json.dumps(content, ensure_ascii=False)))
        entries = [
            ('project','Campus Study Planner [Demo]','Student team','2025–2026','Built a study planner prototype with a calendar and flashcards.'),
            ('experience','Student Research Assistant [Demo]','Campus Lab','2025','Organized research notes and prepared experiment summaries.'),
            ('certificate','Python Fundamentals [Demo]','Example Learning Institute','2025','Completed a course covering Python fundamentals.'),
            ('achievement','Student Project Award [Demo]','Campus Showcase','2026','Recognized for a collaborative student prototype.')]
        ids = []
        for kind, title, org, period, description in entries:
            row = db.execute('SELECT id FROM career_entries WHERE title=? AND kind=?', (title,kind)).fetchone()
            ident = row['id'] if row else db.execute('INSERT INTO career_entries(kind,title,organization,period,description,url) VALUES(?,?,?,?,?,?)',
                                                      (kind,title,org,period,description,'')).lastrowid
            ids.append(ident)
        db.execute('INSERT OR IGNORE INTO career_images(entry_id,image) VALUES(?,?)',
                   (ids[0], illustration('Study Planner', 'Example project dashboard')))
        education = [r[0] for r in db.execute('SELECT id FROM student_studies')]
        for kind in ('cv', 'portfolio'):
            db.execute('INSERT OR IGNORE INTO career_drafts(kind,intro,entry_ids,style,language,education_ids,include_photo) VALUES(?,?,?,?,?,?,?)',
                       (kind,'Demo: Student interested in collaborative projects and practical learning.',json.dumps(ids),'classic','en',json.dumps(education),0))
        topic = 'Data structures [Demo]'
        if not db.execute("SELECT 1 FROM activity WHERE kind='quiz' AND topic=?", (topic,)).fetchone():
            db.execute("INSERT INTO activity(kind,topic,score) VALUES('quiz',?,?)", (topic, 0.67))
            db.execute('INSERT OR IGNORE INTO mistakes(topic,question,misses) VALUES(?,?,1)', (topic,'What is a queue?'))
            db.execute('INSERT INTO study_points(amount,reason) VALUES(?,?)', (15,'Duel: Data structures [Demo]'))
    print('Example data added to the current workspace. Existing entries were preserved.')


if __name__ == '__main__':
    main()
