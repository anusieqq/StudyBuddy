"""Weekly study reports and topic mastery from recorded practice."""
import json
from datetime import date, timedelta

from flask import jsonify, request


def register_insights(app, db, rows):
    with app.app_context():
        db().execute('''CREATE TABLE IF NOT EXISTS world_rewards (
            topic TEXT NOT NULL, threshold INTEGER NOT NULL,
            claimed TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(topic, threshold))''')
        db().execute('''CREATE TABLE IF NOT EXISTS focus_sessions (
            id TEXT PRIMARY KEY, recalled INTEGER NOT NULL, total INTEGER NOT NULL,
            created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
        db().commit()

    def learning_worlds():
        schedule = {(r['deck_id'], r['card_index']): r['stage'] for r in rows('SELECT * FROM card_schedule')}
        topics = {}
        for deck in rows('SELECT id,topic,cards FROM decks ORDER BY topic,id'):
            world = topics.setdefault(deck['topic'], {'topic':deck['topic'],'total':0,'practiced':0})
            for index, _ in enumerate(json.loads(deck['cards'])):
                world['total'] += 1
                world['practiced'] += int(schedule.get((deck['id'],index),0) >= 1)
        claimed = {(r['topic'],r['threshold']) for r in rows('SELECT topic,threshold FROM world_rewards')}
        for world in topics.values():
            total = world['total']
            thresholds = sorted({1, (total+1)//2, total}) if total else []
            world['rewards'] = [{'threshold':n,'available':world['practiced'] >= n,
                                 'claimed':(world['topic'],n) in claimed} for n in thresholds]
        return list(topics.values())

    @app.get('/api/learning-worlds')
    def get_learning_worlds():
        return jsonify(worlds=learning_worlds())

    @app.post('/api/learning-worlds/claim')
    def claim_world_reward():
        data = request.get_json(silent=True) or {}
        topic, threshold = data.get('topic'), data.get('threshold')
        if not isinstance(topic,str) or type(threshold) is not int:
            return jsonify(error='Choose a world reward.'), 400
        world = next((w for w in learning_worlds() if w['topic'] == topic),None)
        reward = next((r for r in world['rewards'] if r['threshold'] == threshold),None) if world else None
        if not reward or not reward['available']:
            return jsonify(error='This reward is not available yet.'), 400
        inserted = db().execute('INSERT OR IGNORE INTO world_rewards(topic,threshold) VALUES(?,?)',
                                (topic,threshold)).rowcount
        if inserted:
            db().execute('INSERT INTO study_points(amount,reason) VALUES(5,?)',('Knowledge world: ' + topic,))
        db().commit()
        return jsonify(earned=5 if inserted else 0)

    @app.post('/api/focus-sessions')
    def finish_focus_session():
        data = request.get_json(silent=True) or {}
        ident, recalled, total = data.get('id'), data.get('recalled'), data.get('total')
        if (not isinstance(ident,str) or not 1 <= len(ident) <= 100 or
                type(recalled) is not int or type(total) is not int or
                not 1 <= total <= 3 or not 0 <= recalled <= total):
            return jsonify(error='Invalid session summary.'), 400
        previous = db().execute('SELECT recalled,total FROM focus_sessions WHERE id<>? ORDER BY rowid DESC LIMIT 1',
                                (ident,)).fetchone()
        db().execute('INSERT OR IGNORE INTO focus_sessions(id,recalled,total) VALUES(?,?,?)',(ident,recalled,total))
        db().commit()
        return jsonify(previous=dict(previous) if previous else None)

    @app.get('/api/insights')
    def insights():
        today = date.today()
        start, previous = (today-timedelta(days=6)).isoformat(), (today-timedelta(days=13)).isoformat()
        reviews = db().execute('SELECT COUNT(*) FROM card_review_log WHERE day>=? AND day<=?', (start,today.isoformat())).fetchone()[0]
        def average(begin, end):
            return db().execute("SELECT AVG(score) FROM activity WHERE kind='quiz' AND date(created,'localtime')>=? AND date(created,'localtime')<?",
                                (begin,end)).fetchone()[0]
        current = average(start,(today+timedelta(days=1)).isoformat())
        prior = average(previous,start)
        topics = {}
        schedule = {(r['deck_id'],r['card_index']):r for r in rows('SELECT * FROM card_schedule')}
        for deck in rows('SELECT id,topic,cards FROM decks'):
            topic = topics.setdefault(deck['topic'], {'topic':deck['topic'],'total':0,'mastered':0,'due':0})
            for index, _ in enumerate(json.loads(deck['cards'])):
                state = schedule.get((deck['id'],index))
                topic['total'] += 1
                topic['mastered'] += int(bool(state and state['stage'] >= 2))
                topic['due'] += int(not state or state['due'] <= today.isoformat())
        weak = rows("""SELECT d.deck_id,d.card_index,d.concept,d.due,d.misses,k.topic
                       FROM tutor_difficulties d JOIN decks k ON k.id=d.deck_id
                       ORDER BY d.due,d.misses DESC LIMIT 20""")
        due = [item for item in weak if item['due'] <= today.isoformat()]
        quiz_weak = rows("SELECT topic,AVG(score) AS score FROM activity WHERE kind='quiz' GROUP BY topic HAVING AVG(score)<0.8 ORDER BY AVG(score) LIMIT 5")
        return jsonify(start=start,end=today.isoformat(),reviews=reviews,score=current,previous_score=prior,
                       change=None if current is None or prior is None else current-prior,
                       topics=list(topics.values()),difficulties=weak,tutor_due=due,weak=quiz_weak)
