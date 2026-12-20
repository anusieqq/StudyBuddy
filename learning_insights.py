"""Weekly study reports and topic mastery from recorded practice."""
import json
from datetime import date, timedelta

from flask import jsonify


def register_insights(app, db, rows):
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
