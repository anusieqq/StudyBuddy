"""Learning missions, reflective practice and the companion's learning journal."""
import json
import re
import secrets
import time
from datetime import date, timedelta

from flask import jsonify, request
from tutor import evaluate, record_difficulty, teaching_reference
from study_hunger import record_study


MISSIONS = ('rescue', 'memory', 'boss', 'teach')


def register_companion(app, db, rows, generate_text, ai_available):
    def cards():
        result = []
        for deck in rows('SELECT id,topic,cards FROM decks ORDER BY id DESC'):
            for index, card in enumerate(json.loads(deck['cards'])):
                if card.get('question') and card.get('answer'):
                    result.append(dict(card, deck_id=deck['id'], index=index, topic=deck['topic']))
        return result

    def priorities():
        schedule = {(r['deck_id'], r['card_index']): r for r in rows('SELECT * FROM card_schedule')}
        misses = {(r['topic'], r['question']): r['misses'] for r in rows('SELECT * FROM mistakes')}
        tutor_due = {(r['deck_id'],r['card_index']) for r in rows('SELECT * FROM tutor_difficulties WHERE due<=?', (date.today().isoformat(),))}
        today = date.today().isoformat()
        def rank(c):
            entry = schedule.get((c['deck_id'], c['index']))
            due = entry['due'] if entry else today
            return ((c['deck_id'],c['index']) not in tutor_due, due > today, -misses.get((c['topic'], c['question']), 0), due, c['deck_id'], c['index'])
        return sorted(cards(), key=rank), schedule, misses

    def journal():
        sessions = rows('SELECT kind,topic,score,created FROM learning_sessions WHERE finished=1 ORDER BY created DESC LIMIT 20')
        all_cards, schedule, misses = priorities()
        topics = {}
        for card in all_cards:
            topic = topics.setdefault(card['topic'], {'topic':card['topic'], 'cards':0, 'reviewed':0, 'due':0})
            topic['cards'] += 1
            timing = schedule.get((card['deck_id'],card['index']))
            topic['reviewed'] += int(bool(timing and timing['stage'] > 0))
            topic['due'] += int(not timing or timing['due'] <= date.today().isoformat())
        count = db().execute('SELECT COUNT(*) FROM learning_sessions WHERE finished=1').fetchone()[0]
        milestones = [
            {'name':'First expedition','description':'Complete your first mission.','earned':count >= 1},
            {'name':'Practice explorer','description':'Complete five missions.','earned':count >= 5},
            {'name':'Library keeper','description':'Review ten cards successfully.','earned':sum(t['reviewed'] for t in topics.values()) >= 10},
            {'name':'Exam champion','description':'Score at least 80% in a timed duel.','earned':bool(db().execute("SELECT 1 FROM learning_sessions WHERE kind='boss' AND finished=1 AND score>=0.8 UNION ALL SELECT 1 FROM activity WHERE kind='quiz' AND score>=0.8 LIMIT 1").fetchone())},
            {'name':'Daily reader','description':'Review cards on three different days.','earned':db().execute('SELECT COUNT(DISTINCT day) FROM card_review_log').fetchone()[0] >= 3},
            {'name':'Revision garden','description':'Complete three memory expeditions.','earned':db().execute("SELECT COUNT(*) FROM learning_sessions WHERE kind='memory' AND finished=1").fetchone()[0] >= 3},
            {'name':'Study planner','description':'Complete every task in an exam plan.','earned':bool(db().execute('SELECT 1 FROM exam_tasks GROUP BY plan_id HAVING COUNT(*) > 0 AND SUM(CASE WHEN done=0 THEN 1 ELSE 0 END)=0 LIMIT 1').fetchone())},
        ]
        completed = {r['kind']:r['n'] for r in rows('SELECT kind,COUNT(*) n FROM learning_sessions WHERE finished=1 GROUP BY kind')}
        reviews = db().execute('SELECT COUNT(*) FROM card_review_log').fetchone()[0]
        for name, description, earned_now in [
            ('First rescue','Finish a five-minute rescue.',completed.get('rescue',0)>=1),
            ('Curious mind','Complete three tutor sessions.',completed.get('teach',0)>=3),
            ('Time keeper','Complete five timed missions.',completed.get('boss',0)>=5),
            ('Ten reviews','Review ten cards.',reviews>=10),
            ('Fifty reviews','Review fifty cards.',reviews>=50),
            ('Memory master','Complete ten memory expeditions.',completed.get('memory',0)>=10),
            ('Rescue specialist','Complete ten rescues.',completed.get('rescue',0)>=10),
            ('Mission veteran','Complete twenty missions.',count>=20),
        ]:
            milestones.append(dict(name=name,description=description,earned=earned_now))
        for milestone in milestones:
            if milestone['earned']:
                db().execute('INSERT OR IGNORE INTO learning_awards(name) VALUES(?)', (milestone['name'],))
        earned = {r['name'] for r in rows('SELECT name FROM learning_awards')}
        for milestone in milestones:
            milestone['earned'] = milestone['name'] in earned
        db().commit()
        return dict(topics=list(topics.values()), entries=sessions, milestones=milestones)

    @app.get('/api/companion')
    def companion_state():
        return jsonify(journal())

    def public_question(card, alternatives):
        options = list(dict.fromkeys([card['answer']] + alternatives))[:4]
        # Stable for the duration of a session, without always placing the answer first.
        import random
        random.shuffle(options)
        return dict(question=card['question'], topic=card['topic'], options=options if len(options) >= 2 else [])

    @app.post('/api/companion/missions')
    def start_mission():
        data = request.get_json(silent=True) or {}
        kind = data.get('kind')
        if kind not in MISSIONS:
            return jsonify(error='Unknown mission.'), 400
        ordered, schedule, misses = priorities()
        if kind == 'memory' and data.get('practice_all') is not True:
            ordered = [c for c in ordered if not (s := schedule.get((c['deck_id'],c['index']))) or s['due'] <= date.today().isoformat()]
        topic = data.get('topic')
        if topic is not None:
            if not isinstance(topic,str):
                return jsonify(error='Invalid topic.'),400
            ordered = [c for c in ordered if c['topic'] == topic]
        if kind in ('boss','teach'):
            deck_id = data.get('deck_id')
            if type(deck_id) is not int:
                return jsonify(error='Choose a deck first.'), 400
            ordered = [c for c in ordered if c['deck_id'] == deck_id]
            if kind == 'teach' and type(data.get('card_index')) is int:
                ordered = [c for c in ordered if c['index'] == data['card_index']]
        if not ordered:
            return jsonify(error='No matching cards. Create a deck or return when reviews are due.'), 400
        limit = {'rescue':3, 'memory':5, 'boss':10, 'teach':1}[kind]
        chosen = ordered[:limit]
        questions = [public_question(c, [a['answer'] for a in chosen if a['answer'] != c['answer']]) if kind == 'boss'
                     else dict(question=c['question'],topic=c['topic'],options=[]) for c in chosen]
        mode = 'offline'
        if ai_available() and kind != 'teach':
            try:
                prompt = ('Rephrase each study question without changing its meaning or answer. '
                          'Return a JSON array of strings in the same order. Keep the original language. '
                          'Do not reveal answers in the questions.')
                content = json.dumps([{'question':c['question'],'answer':c['answer']} for c in chosen],ensure_ascii=False)
                response = generate_text([{'role':'system','content':prompt},{'role':'user','content':content}])
                match = re.search(r'\[.*\]',response,re.S)
                revised = json.loads(match.group() if match else response)
                if isinstance(revised,list) and len(revised) == len(questions) and all(isinstance(q,str) and q.strip() for q in revised):
                    for question, text in zip(questions,revised):
                        question['question'] = text.strip()[:1000]
                    mode = 'ai'
            except (ValueError,TypeError,KeyError,OSError,IndexError):
                pass
        token = secrets.token_urlsafe(24)
        payload = {'cards':chosen, 'questions':questions, 'answers':[]}
        db().execute('INSERT INTO learning_sessions(token,kind,topic,payload,started) VALUES(?,?,?,?,?)',
                     (token,kind,chosen[0]['topic'] if kind in ('boss','teach') else 'Mixed practice',json.dumps(payload),0))
        db().commit()
        return jsonify(token=token, questions=questions if kind != 'boss' else questions[:1], kind=kind, mode=mode,
                       seconds=30 if kind == 'boss' else None, total=len(chosen))

    @app.post('/api/companion/missions/<token>/begin')
    def begin_question(token):
        session = db().execute('SELECT * FROM learning_sessions WHERE token=?', (token,)).fetchone()
        if not session or session['finished'] or session['kind'] != 'boss':
            return jsonify(error='Mission not available.'), 404
        index = len(json.loads(session['payload'])['answers'])
        if (request.get_json(silent=True) or {}).get('index') != index:
            return jsonify(error='Question changed.'), 409
        db().execute('UPDATE learning_sessions SET started=? WHERE token=? AND started=0', (time.time(),token))
        db().commit()
        return jsonify(ok=True)

    @app.post('/api/companion/missions/<token>/reveal')
    def reveal_question(token):
        session = db().execute('SELECT * FROM learning_sessions WHERE token=?', (token,)).fetchone()
        if not session or session['finished']:
            return jsonify(error='Mission not available.'), 404
        payload = json.loads(session['payload'])
        index = len(payload['answers'])
        if session['kind'] == 'teach' or payload['questions'][index]['options']:
            return jsonify(error='Reference is not available yet.'), 400
        return jsonify(reference=payload['cards'][index]['answer'])

    @app.post('/api/companion/missions/<token>/answer')
    def answer_mission(token):
        session = db().execute('SELECT * FROM learning_sessions WHERE token=?', (token,)).fetchone()
        if not session:
            return jsonify(error='Mission not found.'), 404
        if session['finished']:
            return jsonify(error='Mission already completed.'), 409
        data = request.get_json(silent=True) or {}
        payload = json.loads(session['payload'])
        index = len(payload['answers'])
        if data.get('index') != index:
            return jsonify(error='This question has already been answered.'), 409
        card, question = payload['cards'][index], payload['questions'][index]
        if not db().execute('SELECT 1 FROM decks WHERE id=?', (card['deck_id'],)).fetchone():
            return jsonify(error='The source deck was removed. Start a new mission.'), 409
        if session['kind'] == 'boss' and not session['started']:
            return jsonify(error='Begin the question first.'), 409
        feedback = ''
        feedback_mode = None
        reference = card['answer']
        if session['kind'] == 'teach':
            reference = teaching_reference(card)
            explanation = str(data.get('explanation', '')).strip()[:4000]
            if not explanation and not data.get('reveal'):
                return jsonify(error='Write your explanation first.'), 400
            correct, concepts, feedback, feedback_mode = evaluate(reference, explanation, generate_text if ai_available() and not data.get('reveal') else None, card['question'])
            if data.get('reveal'):
                correct = False
            attempts = payload.setdefault('teach_attempts', {})
            if not correct and not attempts.get(str(index)):
                record_difficulty(db(), card, concepts or ['concept review'])
                attempts[str(index)] = True
                db().execute('UPDATE learning_sessions SET payload=? WHERE token=?', (json.dumps(payload),token))
                db().commit()
                if not data.get('reveal'):
                    return jsonify(retry=True, missing_concepts=concepts, feedback=feedback, feedback_mode=feedback_mode)
        elif question['options']:
            correct = data.get('answer') == card['answer']
        else:
            if type(data.get('remembered')) is not bool:
                return jsonify(error='Rate your recall first.'), 400
            correct = data['remembered']
        if session['kind'] == 'boss' and time.time() > session['started'] + 30:
            correct = False
        payload['answers'].append(bool(correct))
        today = date.today()
        old = db().execute('SELECT stage FROM card_schedule WHERE deck_id=? AND card_index=?', (card['deck_id'],card['index'])).fetchone()
        stage = min(4,(old['stage'] if old else 0)+1) if correct else 0
        due = (today + timedelta(days=(1,3,7,14)[stage-1] if stage else 1)).isoformat()
        db().execute('INSERT INTO card_schedule VALUES(?,?,?,?) ON CONFLICT(deck_id,card_index) DO UPDATE SET stage=excluded.stage,due=excluded.due',
                     (card['deck_id'],card['index'],stage,due))
        db().execute('INSERT OR IGNORE INTO card_review_log VALUES(?,?,?,?)',
                     (card['deck_id'],card['index'],today.isoformat(),'good' if correct else 'again'))
        if not correct:
            db().execute('INSERT INTO mistakes(topic,question) VALUES(?,?) ON CONFLICT(topic,question) DO UPDATE SET misses=misses+1', (card['topic'],card['question']))
        else:
            db().execute('UPDATE tutor_difficulties SET due=? WHERE deck_id=? AND card_index=? AND due<=?',
                         ((today+timedelta(days=7)).isoformat(),card['deck_id'],card['index'],today.isoformat()))
        finished = len(payload['answers']) == len(payload['cards'])
        score = sum(payload['answers']) / len(payload['answers'])
        db().execute('UPDATE learning_sessions SET payload=?,finished=?,score=?,started=0 WHERE token=?', (json.dumps(payload),int(finished),score,token))
        if finished:
            record_study(db(), 'mission', token)
            db().execute('INSERT INTO study_points(amount,reason) VALUES(?,?)', (5, 'Cosmo mission: ' + session['kind']))
            if session['kind'] == 'boss':
                db().execute("INSERT INTO activity(kind,topic,score) VALUES('quiz',?,?)", (session['topic'],score))
        db().commit()
        return jsonify(correct=correct, reference=reference, feedback=feedback, feedback_mode=feedback_mode, finished=finished, score=score,
                       next_question=None if finished else payload['questions'][index+1])
