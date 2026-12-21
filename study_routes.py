"""Flashcard reviews, daily study tasks and duel results."""
import json
import uuid
from datetime import timedelta

from flask import jsonify, request
from study_hunger import record_study


def register_study(app, db, rows, get_today):
    @app.get("/api/decks/<int:deck_id>")
    def get_deck(deck_id):
        found = rows("SELECT * FROM decks WHERE id=?", (deck_id,))
        if not found:
            return jsonify(error="Deck not found."), 404
        found[0]["cards"] = json.loads(found[0]["cards"])
        found[0]["reviewed"] = bool(db().execute("SELECT 1 FROM reviewed_decks WHERE deck_id=?", (deck_id,)).fetchone())
        for table, key in [('deck_ratings','rating'),('shared_deck_ratings','shared_rating')]:
            rating = db().execute(f'SELECT rating FROM {table} WHERE deck_id=?', (deck_id,)).fetchone()
            found[0][key] = rating[0] if rating else None
        return jsonify(found[0])

    @app.delete("/api/decks/<int:deck_id>")
    def delete_deck(deck_id):
        cursor = db().execute("DELETE FROM decks WHERE id=?", (deck_id,))
        if not cursor.rowcount:
            return jsonify(error="Deck not found."), 404
        db().execute("DELETE FROM reviewed_decks WHERE deck_id=?", (deck_id,))
        db().execute('DELETE FROM card_schedule WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM card_review_log WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM tutor_difficulties WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM deck_ratings WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM shared_deck_ratings WHERE deck_id=?', (deck_id,))
        db().execute('DELETE FROM group_practice WHERE deck_id=?', (deck_id,))
        db().execute('UPDATE course_lessons SET deck_id=NULL WHERE deck_id=?', (deck_id,))
        db().execute('UPDATE study_courses SET deck_id=NULL WHERE deck_id=?', (deck_id,))
        db().commit()
        return jsonify(ok=True)

    def due_cards():
        today = get_today().isoformat()
        schedule = {(r['deck_id'], r['card_index']): r for r in rows('SELECT * FROM card_schedule')}
        mistakes = {(r['topic'], r['question']):r['misses'] for r in rows('SELECT * FROM mistakes')}
        due = []
        for deck in rows('SELECT id,topic,origin,generation_mode,cards FROM decks ORDER BY id'):
            for index, card in enumerate(json.loads(deck['cards'])):
                timing = schedule.get((deck['id'], index))
                if not timing or timing['due'] <= today:
                    due.append(dict(card, deck_id=deck['id'], index=index, topic=deck['topic'], origin=deck['origin'],
                                    generation_mode=deck['generation_mode'],
                                    due=timing['due'] if timing else today, new=not bool(timing)))
        return sorted(due, key=lambda c: (c['due'], c['new'], -mistakes.get((c['topic'], c['question']), 0), c['deck_id'], c['index']))

    def daily_plan():
        today = get_today().isoformat()
        due = len(due_cards())
        reviewed = db().execute('SELECT COUNT(*) FROM card_review_log WHERE day=?', (today,)).fetchone()[0]
        activity = {r['kind']:r['n'] for r in rows("SELECT kind,COUNT(*) AS n FROM activity WHERE date(created,'localtime')=? GROUP BY kind", (today,))}
        checked = bool(db().execute("SELECT 1 FROM quest_checks WHERE day=? AND quest='calendar'", (today,)).fetchone())
        has_decks = bool(db().execute('SELECT 1 FROM decks LIMIT 1').fetchone())
        tasks = []
        if due + reviewed:
            goal = min(5, due + reviewed)
            tasks.append({'id':'review','progress':min(reviewed, goal),'goal':goal})
        else:
            tasks.append({'id':'create','progress':min(activity.get('deck', 0), 1),'goal':1})
        if has_decks:
            tasks.append({'id':'duel','progress':min(activity.get('quiz', 0), 1),'goal':1})
        tasks.append({'id':'calendar','progress':int(checked),'goal':1})
        return {'day':today, 'due':due, 'reviewed':reviewed, 'tasks':tasks}

    @app.get('/api/reviews/due')
    def reviews_due():
        cards = due_cards()
        return jsonify(cards=cards[:50], total=len(cards))

    @app.get('/api/reviews/topic')
    def reviews_topic():
        topic = request.args.get('topic','')
        cards = []
        for deck in rows('SELECT id,topic,origin,generation_mode,cards FROM decks WHERE topic=? ORDER BY id',(topic,)):
            cards.extend(dict(card,deck_id=deck['id'],index=index,topic=deck['topic'],origin=deck['origin'],
                              generation_mode=deck['generation_mode'])
                         for index,card in enumerate(json.loads(deck['cards'])))
        return jsonify(cards=cards[:100],total=len(cards))

    @app.post('/api/reviews/<int:deck_id>/<int:card_index>')
    def rate_card(deck_id, card_index):
        data = request.get_json(silent=True) or {}
        rating = data.get('rating')
        if rating not in ('again','hard','good','easy'):
            return jsonify(error='Choose a valid review rating.'), 400
        deck = db().execute('SELECT cards FROM decks WHERE id=?', (deck_id,)).fetchone()
        if not deck or not 0 <= card_index < len(json.loads(deck['cards'])):
            return jsonify(error='Card not found.'), 404
        today = get_today()
        previous = db().execute('SELECT stage,due FROM card_schedule WHERE deck_id=? AND card_index=?', (deck_id,card_index)).fetchone()
        if previous and previous['due'] > today.isoformat() and data.get('practice') is not True:
            return jsonify(due=previous['due'], already_reviewed=True)
        stage = previous['stage'] if previous else 0
        if rating in ('again','hard'):
            stage, interval = 0, 1
        else:
            stage = min(4, stage + (2 if rating == 'easy' else 1))
            interval = (1, 3, 7, 14)[stage - 1]
        due = (today + timedelta(days=interval)).isoformat()
        db().execute('INSERT INTO card_schedule VALUES(?,?,?,?) ON CONFLICT(deck_id,card_index) DO UPDATE SET stage=excluded.stage,due=excluded.due',
                     (deck_id,card_index,stage,due))
        inserted = db().execute('INSERT OR IGNORE INTO card_review_log VALUES(?,?,?,?)', (deck_id,card_index,today.isoformat(),rating)).rowcount
        if inserted:
            db().execute('INSERT INTO study_points(amount,reason) VALUES(2,?)', ('Flashcard review',))
        if inserted or (data.get('practice') is True and data.get('review_session')):
            session = str(data.get('review_session') or f'{deck_id}:{card_index}')[:100]
            record_study(db(), 'review', session)
        db().commit()
        return jsonify(due=due, already_reviewed=not bool(inserted))

    @app.post('/api/quests/calendar')
    def check_calendar_quest():
        db().execute("INSERT OR IGNORE INTO quest_checks VALUES(?,'calendar')", (get_today().isoformat(),))
        db().commit()
        return jsonify(ok=True)

    @app.post("/api/decks/<int:deck_id>/review")
    def review_deck(deck_id):
        deck = db().execute("SELECT topic FROM decks WHERE id=?", (deck_id,)).fetchone()
        if not deck:
            return jsonify(error="Deck not found."), 404
        record_study(db(), 'review', f'deck-{deck_id}')
        inserted = db().execute("INSERT OR IGNORE INTO reviewed_decks(deck_id) VALUES(?)", (deck_id,)).rowcount
        if inserted:
            db().execute("INSERT INTO study_points(amount,reason) VALUES(10,?)", ("Reviewed: " + deck["topic"],))
        db().commit()
        return jsonify(earned=10 if inserted else 0)

    @app.post("/api/duel")
    def duel():
        data = request.get_json()
        topic = str(data.get("topic", "Study"))[:120]
        try:
            score = float(data.get("score", 0))
        except (TypeError, ValueError):
            return jsonify(error="Invalid score."), 400
        if not 0 <= score <= 1:
            return jsonify(error="Invalid score."), 400
        missed = data.get("missed", [])
        if not isinstance(missed, list):
            return jsonify(error="Invalid missed questions."), 400
        session_id = str(data.get("session_id") or "")[:100]
        comment = "Great work! Keep that momentum going." if score >= .8 else "Let's revisit this topic in the next round."
        if session_id:
            previous = db().execute("SELECT earned FROM duel_results WHERE session_id=?", (session_id,)).fetchone()
            if previous:
                return jsonify(ok=True, earned=previous["earned"], comment=comment)
            db().execute("INSERT INTO duel_results(session_id,earned) VALUES(?,?)", (session_id, 5 + round(score * 15)))
        db().execute("INSERT INTO activity(kind,topic,score) VALUES('quiz',?,?)", (topic, score))
        record_study(db(), 'duel', session_id or f'legacy-{uuid.uuid4()}')
        earned = 5 + round(score * 15)
        db().execute("INSERT INTO study_points(amount,reason) VALUES(?,?)", (earned, "Duel: " + topic))
        for question in missed[:20]:
            if isinstance(question, str):
                db().execute("INSERT INTO mistakes(topic,question) VALUES(?,?) ON CONFLICT(topic,question) DO UPDATE SET misses=misses+1", (topic, question[:1000]))
        deck_id = data.get('deck_id')
        if type(deck_id) is int and missed:
            deck = db().execute('SELECT cards FROM decks WHERE id=? AND topic=?', (deck_id, topic)).fetchone()
            if deck:
                for index, card in enumerate(json.loads(deck['cards'])):
                    if card.get('question') in missed:
                        db().execute('INSERT INTO card_schedule VALUES(?,?,0,?) ON CONFLICT(deck_id,card_index) DO UPDATE SET stage=0,due=excluded.due',
                                     (deck_id,index,get_today().isoformat()))
        db().commit()
        return jsonify(ok=True, earned=earned, comment=comment)

    return daily_plan
