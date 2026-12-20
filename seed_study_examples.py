"""Add a coherent, fictional student activity history without replacing existing data.

Run once with ``python seed_study_examples.py``. Re-running is a no-op.
"""
import io
import json
import sqlite3
from contextlib import closing
from datetime import date, timedelta

from PIL import Image, ImageDraw

from app import create_app


def project_preview():
    image = Image.new('RGB', (800, 480), '#d9e3ce')
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((35, 30, 765, 450), 14, fill='#f8f1df', outline='#69785f', width=3)
    draw.rectangle((38, 33, 225, 447), fill='#53674e')
    for y in (95, 140, 185, 230):
        draw.rounded_rectangle((58, y, 195, y+13), 4, fill='#a4b899')
    draw.text((260, 55), 'Campus Study Planner', fill='#303b30')
    for x in (260, 420, 580):
        draw.rounded_rectangle((x, 95, x+135, 155), 8, fill='#dce5b5', outline='#a8b389')
    draw.text((260, 185), 'Weekly schedule', fill='#303b30')
    for i in range(5):
        x = 260+i*95
        draw.rectangle((x, 215, x+80, 410), fill='#eee5cc', outline='#b6b398')
        for j in range((i % 3)+1):
            y = 232+j*48
            draw.rounded_rectangle((x+5, y, x+75, y+33), 4, fill=('#91ad72','#d99b76','#80b5c3')[j])
    out = io.BytesIO(); image.save(out, 'JPEG', quality=88)
    return out.getvalue()


def campus_background():
    image = Image.new('RGB', (1600, 1000), '#d9e3ce')
    draw = ImageDraw.Draw(image)
    draw.ellipse((1110, 95, 1290, 275), fill='#e9cd91')
    for points, color in [([(0,520),(200,370),(420,500),(680,320),(950,510),(1260,350),(1600,490)],'#a5bba4'),
                          ([(0,610),(250,490),(490,590),(760,460),(1040,590),(1350,470),(1600,560)],'#839d88'),
                          ([(0,720),(280,650),(540,690),(900,580),(1200,690),(1600,600)],'#6a856e')]:
        draw.polygon(points+[(1600,1000),(0,1000)], fill=color)
    out = io.BytesIO(); image.save(out, 'JPEG', quality=88)
    return out.getvalue()


def seed(database=None):
    app = create_app(database)
    with closing(sqlite3.connect(app.config['DATABASE'])) as db, db:
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE IF NOT EXISTS example_seed (name TEXT PRIMARY KEY)')
        if db.execute("SELECT 1 FROM example_seed WHERE name='student-life-v1'").fetchone():
            return False
        today = date.today()
        day = lambda offset: (today + timedelta(days=offset)).isoformat()
        student = db.execute('SELECT * FROM student_details WHERE id=1').fetchone()
        if not student['first_name'] and not student['last_name']:
            db.execute("UPDATE student_details SET first_name='Zofia',last_name='Nowak', "
                       "email=CASE WHEN email='' THEN 'zofia.nowak@example.com' ELSE email END, "
                       "bio=CASE WHEN bio='' THEN ? ELSE bio END WHERE id=1",
                       ('Computer science student interested in databases, accessible interfaces and student projects.',))
            db.execute("UPDATE student_studies SET specialty='Software engineering' WHERE university='Cosmos University' AND major='Computer Science' AND specialty=''")
        for title, offset, kind in [('Database systems · midterm', 9, 'exam'), ('Algorithms · practice quiz', 5, 'quiz'),
                                    ('Campus planner · project review', 12, 'other')]:
            db.execute('INSERT OR IGNORE INTO events(title,day,source,type) VALUES(?,?,?,?)', (title,day(offset),'manual',kind))
        notes = [
            ('Database lecture 04 · normalization','Database systems','First normal form requires atomic values. Second normal form removes partial dependencies on a composite key. Third normal form removes transitive dependencies on non-key attributes.',1),
            ('Algorithms · sorting comparison','Algorithms','Merge sort splits and merges sorted halves in O(n log n). Quicksort partitions around a pivot. Its average time is O(n log n), with O(n²) worst case.',0),
            ('Project review · meeting notes','Software engineering','Agreed to demo the weekly calendar and the flashcard editor. Next steps are keyboard navigation, empty states and a short usability test.',0),
        ]
        db.executemany('INSERT INTO study_notes(title,subject,body,pinned) VALUES(?,?,?,?)', notes)
        db.executemany('INSERT INTO todo_items(title,detail,due,priority,done) VALUES(?,?,?,?,?)', [
            ('Review normalization notes','Check 2NF and 3NF examples.',day(1),'high',0),
            ('Finish planner prototype','Prepare the calendar screen for the project review.',day(4),'normal',0),
            ('Read algorithms chapter','Compare merge sort and quicksort.',day(3),'normal',0),
            ('Submit database lab','Upload the completed lab worksheet.',day(-1),'normal',1),
        ])
        decks = [
            ('Database systems · normalization','Intermediate',[
                ('What does first normal form require?','Each attribute contains atomic values.'),
                ('What is a partial dependency?','A non-key attribute depends on part of a composite key.'),
                ('What does third normal form remove?','Transitive dependencies of non-key attributes on a key.'),
                ('What is a candidate key?','A minimal set of attributes that uniquely identifies a row.'),
                ('Why normalize a database?','To reduce redundancy and update anomalies.')]),
            ('Algorithms · sorting practice','Intermediate',[
                ('How does quicksort partition a list?','It divides elements around a chosen pivot.'),
                ('What is merge sort complexity?','O(n log n) in the worst case.'),
                ('What makes a sort stable?','Equal elements retain their original relative order.'),
                ('When does quicksort reach its worst case?','Repeatedly choosing a pivot at one extreme gives O(n²).')]),
        ]
        deck_ids = []
        for topic, difficulty, cards in decks:
            content = [{'question':q,'answer':a} for q,a in cards]
            ident = db.execute('INSERT INTO decks(topic,origin,difficulty,cards) VALUES(?,?,?,?)',
                               (topic,'Lecture material',difficulty,json.dumps(content,ensure_ascii=False))).lastrowid
            deck_ids.append(ident)
        for offset, index, rating in [(-3,0,'good'),(-2,1,'hard'),(-1,2,'good')]:
            db.execute('INSERT INTO card_review_log VALUES(?,?,?,?)', (deck_ids[0],index,day(offset),rating))
            db.execute('INSERT INTO card_schedule VALUES(?,?,?,?)', (deck_ids[0],index,0 if rating=='hard' else 1,day(0)))
        db.execute("INSERT INTO activity(kind,topic,score) VALUES('quiz',?,?)", (decks[0][0],0.6))
        db.execute('INSERT OR IGNORE INTO mistakes(topic,question,misses) VALUES(?,?,1)', (decks[0][0],decks[0][2][1][0]))
        db.execute('INSERT INTO learning_sessions(token,kind,topic,payload,started,finished,score,created) VALUES(?,?,?,?,?,1,?,?)',
                   ('example-student-life-v1','memory',decks[0][0],'{}',0,2/3,day(-1)+' 15:30:00'))
        db.execute('INSERT INTO study_points(amount,reason) VALUES(?,?)', (12,'Example study session'))
        event = db.execute("SELECT id FROM events WHERE title='Database systems · midterm' AND day=?", (day(9),)).fetchone()
        if event and not db.execute('SELECT 1 FROM exam_plans WHERE event_id=?', (event['id'],)).fetchone():
            topics = ['Normal forms','Keys and dependencies','SQL joins']
            plan = db.execute('INSERT INTO exam_plans(event_id,minutes,topics,difficulty,mode) VALUES(?,?,?,?,?)',
                              (event['id'],35,json.dumps(topics),'Functional dependencies','demo')).lastrowid
            for i in range(9):
                db.execute('INSERT INTO exam_tasks(plan_id,day,topic,activity,minutes,done) VALUES(?,?,?,?,?,?)',
                           (plan,day(i),topics[i%3],('Review notes','Practice questions','Recall and review')[i%3],35,0))
            db.execute("INSERT INTO exam_plan_context(plan_id,source,scope,material_labels) VALUES(?,'materials',?,?)",
                       (plan,'Normalization and database fundamentals',json.dumps([notes[0][0]])))
        entries = [
            ('project','Campus Study Planner','Software Engineering course','2026','Designed a responsive study dashboard with a calendar, flashcards and keyboard navigation.'),
            ('experience','Student Lab Assistant','Cosmos University','Spring 2026','Prepared database lab materials and helped students review SQL queries.'),
            ('certificate','SQL Fundamentals','Campus Learning Centre','2026','Completed practical exercises in joins, aggregation and relational design.'),
            ('achievement','Student Project Showcase','Campus Computing Club','2026','Presented the study planner prototype and collected feedback from students.'),
        ]
        ids = []
        for entry in entries:
            ids.append(db.execute('INSERT INTO career_entries(kind,title,organization,period,description,url) VALUES(?,?,?,?,?,?)', (*entry,'')).lastrowid)
        db.execute('INSERT INTO career_images(entry_id,image) VALUES(?,?)', (ids[0],project_preview()))
        for kind, label, level in [('language','Polish','Native'),('language','English','C1'),('skill','Python','Intermediate'),
                                   ('skill','SQL','Intermediate'),('interest','Accessible design',''),('interest','Board games','')]:
            if not db.execute('SELECT 1 FROM career_tags WHERE kind=? AND label=?', (kind,label)).fetchone():
                db.execute('INSERT INTO career_tags(kind,label,level) VALUES(?,?,?)', (kind,label,level))
        # Existing CV and portfolio selections are kept intact.
        education = [r[0] for r in db.execute('SELECT id FROM student_studies WHERE university=?', ('Cosmos University',))]
        tags = [r[0] for r in db.execute('SELECT id FROM career_tags')]
        for kind in ('cv','portfolio'):
            db.execute('INSERT OR IGNORE INTO career_drafts(kind,intro,entry_ids,style,language,education_ids,tag_ids,include_photo) VALUES(?,?,?,?,?,?,?,0)',
                       (kind,'Computer science student focused on practical software projects and database design.',json.dumps(ids),'classic','en',json.dumps(education),json.dumps(tags)))
        if not db.execute("SELECT 1 FROM media_images WHERE kind='background' AND name='Study planner preview' ").fetchone():
            db.execute("INSERT INTO media_images(kind,owner_id,name,image) VALUES('background',1,?,?)", ('Study planner preview',campus_background()))
        db.execute("INSERT INTO example_seed VALUES('student-life-v1')")
    return True


if __name__ == '__main__':
    print('Example student activity added.' if seed() else 'Example student activity already added.')
