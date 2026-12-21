"""Editable flashcard drafts and portable study decks."""
import json
from collections import defaultdict, deque

from flask import Response, jsonify, request


def clean_deck(data):
    topic = str(data.get('topic','')).strip()[:120]
    difficulty = data.get('difficulty','Basic')
    cards = data.get('cards')
    if not topic or difficulty not in ('Basic','Intermediate','Advanced') or not isinstance(cards,list) or not 1 <= len(cards) <= 100:
        raise ValueError('Enter a topic and between 1 and 100 cards.')
    cleaned = []
    for card in cards:
        if not isinstance(card,dict):
            raise ValueError('Each card needs a question and answer.')
        q, a = str(card.get('question','')).strip()[:2000], str(card.get('answer','')).strip()[:5000]
        if not q or not a:
            raise ValueError('Each card needs a question and answer.')
        cleaned.append({'question':q,'answer':a})
    return topic, difficulty, cleaned


def register_deck_tools(app, db, rows):
    @app.post('/api/decks/save')
    def save_draft():
        data = request.get_json(silent=True) or {}
        try:
            topic, difficulty, cards = clean_deck(data)
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        origin = data.get('origin') if data.get('origin') in ('Lecture material','Topic overview','General knowledge','Course material') else 'Topic overview'
        mode = data.get('mode') if data.get('mode') in ('ai','offline') else 'unknown'
        ident = db().execute('INSERT INTO decks(topic,origin,difficulty,cards,generation_mode) VALUES(?,?,?,?,?)',
                             (topic,origin,difficulty,json.dumps(cards,ensure_ascii=False),mode)).lastrowid
        db().execute("INSERT INTO activity(kind,topic) VALUES('deck',?)", (topic,))
        db().commit()
        return jsonify(id=ident,topic=topic,origin=origin,difficulty=difficulty,cards=cards)

    @app.post('/api/decks/<int:deck_id>/edit')
    def edit_deck(deck_id):
        old = db().execute('SELECT cards FROM decks WHERE id=?', (deck_id,)).fetchone()
        if not old:
            return jsonify(error='Deck not found.'), 404
        try:
            topic, difficulty, cards = clean_deck(request.get_json(silent=True) or {})
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        if json.loads(old['cards']) != cards:
            previous = json.loads(old['cards'])
            positions = defaultdict(deque)
            for index, card in enumerate(previous):
                positions[(card.get('question'),card.get('answer'))].append(index)
            remap = {}
            for index, card in enumerate(cards):
                matches = positions[(card['question'],card['answer'])]
                if matches:
                    remap[matches.popleft()] = index
            for table in ('card_schedule','card_review_log','tutor_difficulties'):
                history = rows(f'SELECT * FROM {table} WHERE deck_id=?', (deck_id,))
                db().execute(f'DELETE FROM {table} WHERE deck_id=?', (deck_id,))
                for entry in history:
                    if entry['card_index'] not in remap:
                        continue
                    entry['card_index'] = remap[entry['card_index']]
                    columns = ','.join(entry)
                    placeholders = ','.join('?' for _ in entry)
                    db().execute(f'INSERT INTO {table}({columns}) VALUES({placeholders})', tuple(entry.values()))
            for session in rows('SELECT token,payload FROM learning_sessions WHERE finished=0'):
                payload = json.loads(session['payload'])
                if any(c.get('deck_id') == deck_id for c in payload.get('cards',[])):
                    db().execute('DELETE FROM learning_sessions WHERE token=?', (session['token'],))
            db().execute('DELETE FROM reviewed_decks WHERE deck_id=?', (deck_id,))
        db().execute('UPDATE decks SET topic=?,difficulty=?,cards=? WHERE id=?', (topic,difficulty,json.dumps(cards,ensure_ascii=False),deck_id))
        db().commit()
        return jsonify(id=deck_id,topic=topic,difficulty=difficulty,cards=cards)

    @app.get('/api/decks/<int:deck_id>/export')
    def export_deck(deck_id):
        deck = db().execute('SELECT * FROM decks WHERE id=?', (deck_id,)).fetchone()
        if not deck:
            return jsonify(error='Deck not found.'), 404
        rating = db().execute('SELECT rating FROM deck_ratings WHERE deck_id=?', (deck_id,)).fetchone()
        if not rating:
            rating = db().execute('SELECT rating FROM shared_deck_ratings WHERE deck_id=?', (deck_id,)).fetchone()
        data = dict(format='studybuddy-deck-v1',topic=deck['topic'],difficulty=deck['difficulty'],
                    cards=json.loads(deck['cards']),rating=rating[0] if rating else None)
        response = Response(json.dumps(data,ensure_ascii=False,indent=2),mimetype='application/json')
        response.headers['Content-Disposition'] = f'attachment; filename=studybuddy-deck-{deck_id}.json'
        return response

    @app.post('/api/decks/import')
    def import_deck():
        upload = request.files.get('deck')
        if not upload:
            return jsonify(error='Choose a deck file.'), 400
        raw = upload.read(1024*1024+1)
        try:
            if len(raw) > 1024*1024:
                raise ValueError('Deck files must be under 1 MB.')
            data = json.loads(raw.decode('utf-8-sig'))
            if not isinstance(data,dict) or data.get('format') != 'studybuddy-deck-v1':
                raise ValueError('Choose a StudyBuddy deck file.')
            topic, difficulty, cards = clean_deck(data)
        except (ValueError, UnicodeError) as exc:
            return jsonify(error=str(exc)), 400
        ident = db().execute('INSERT INTO decks(topic,origin,difficulty,cards) VALUES(?,?,?,?)',
                             (topic,'Shared deck',difficulty,json.dumps(cards,ensure_ascii=False))).lastrowid
        if type(data.get('rating')) is int and 1 <= data['rating'] <= 5:
            db().execute('INSERT INTO shared_deck_ratings VALUES(?,?)', (ident,data['rating']))
        db().commit()
        return jsonify(id=ident,topic=topic,difficulty=difficulty,cards=cards,origin='Shared deck',
                       shared_rating=data.get('rating') if type(data.get('rating')) is int and 1 <= data['rating'] <= 5 else None)

    @app.post('/api/decks/<int:deck_id>/rating')
    def rate_deck(deck_id):
        rating = (request.get_json(silent=True) or {}).get('rating')
        if type(rating) is not int or not 1 <= rating <= 5:
            return jsonify(error='Choose a rating from 1 to 5.'), 400
        if not db().execute('SELECT 1 FROM decks WHERE id=?', (deck_id,)).fetchone():
            return jsonify(error='Deck not found.'), 404
        db().execute('INSERT INTO deck_ratings VALUES(?,?) ON CONFLICT(deck_id) DO UPDATE SET rating=excluded.rating', (deck_id,rating))
        db().commit()
        return jsonify(ok=True)

    @app.get('/api/decks/<int:deck_id>/group-practice')
    def group_history(deck_id):
        return jsonify(results=[dict(scores=json.loads(row['results']),created=row['created'])
                                for row in rows('SELECT results,created FROM group_practice WHERE deck_id=? ORDER BY id DESC LIMIT 5', (deck_id,))])

    @app.post('/api/decks/<int:deck_id>/group-practice')
    def save_group_practice(deck_id):
        deck = db().execute('SELECT cards FROM decks WHERE id=?', (deck_id,)).fetchone()
        if not deck:
            return jsonify(error='Deck not found.'), 404
        scores = (request.get_json(silent=True) or {}).get('scores')
        if not isinstance(scores,list) or not 2 <= len(scores) <= 6 or any(type(n) is not int or n < 0 for n in scores):
            return jsonify(error='Enter scores for 2 to 6 participants.'), 400
        if sum(scores) > len(json.loads(deck['cards'])):
            return jsonify(error='Invalid group score.'), 400
        db().execute('INSERT INTO group_practice(deck_id,results) VALUES(?,?)', (deck_id,json.dumps(scores)))
        db().commit()
        return jsonify(ok=True)
