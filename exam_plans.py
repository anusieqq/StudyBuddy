"""Exam preparation plans, generated locally or with the configured model."""
import json
import re
from datetime import date, timedelta
from urllib.error import URLError

from flask import jsonify, request
import pymupdf
from study_hunger import record_study


def infer_event_type(title):
    text = (title or '').casefold()
    if re.search(r'\b(quiz|kartków\w*|kolokw\w*)\b', text):
        return 'quiz'
    if re.search(r'\b(exam\w*|test|egzamin\w*)\b', text):
        return 'exam'
    if re.search(r'\b(scholarship\w*|stypend\w*)\b', text):
        return 'scholarship'
    if re.search(r'\b(task\w*|assignment\w*|zadani\w*|projekt\w*)\b', text):
        return 'task'
    if re.search(r'\b(enrol\w*|registration|administration|zapisy|rejestrac\w*|dziekan\w*)\b', text):
        return 'admin'
    return 'other'


def register_exam_plans(app, db, rows, generate_text, ai_available):
    def recommended_minutes(day_count, topic_count, difficult=False):
        # A manageable starting point, with more time for a large syllabus.
        return min(120, max(20, 20 + 5 * min(6, max(0, topic_count - 1))
                            + (10 if difficult else 0) + (10 if day_count <= 3 else 0)))

    def recall_content(tasks, language, references=None):
        """Build honest, self-checked recall quizzes from work covered so far."""
        references = references or {}
        result, daily = {}, {}
        for task in sorted(tasks, key=lambda t: t['day']):
            day, topic = task['day'], task['topic']
            reference = references.get(task['activity'], references.get(day, ''))
            focus = task.get('focus') or topic
            daily.setdefault(day, []).append((focus, reference))
        for day, current in daily.items():
            earlier = []
            for task in sorted(tasks, key=lambda t: t['day']):
                if task['day'] >= day:
                    break
                focus = task.get('focus') or task['topic']
                if focus not in [item[0] for item in current + earlier]:
                    earlier.append((focus, references.get(task['activity'], references.get(task['day'], ''))))
            selected = (list(dict.fromkeys(current)) + list(reversed(earlier)))[:3]
            questions = []
            for name, answer in selected:
                question = (f'Wyjaśnij własnymi słowami: {name}' if language == 'pl'
                            else f'Explain in your own words: {name}')
                questions.append({'kind':'recall', 'question':question, 'reference':answer})
            result[day] = {'focus':focus, 'quiz':questions}
        return result

    def valid_quiz(value):
        if not isinstance(value, list) or not 1 <= len(value) <= 5:
            return None
        result = []
        for item in value:
            if not isinstance(item, dict):
                return None
            question, options, correct = item.get('question'), item.get('options'), item.get('correct')
            if (not isinstance(question, str) or not question.strip() or not isinstance(options, list)
                or not 2 <= len(options) <= 5 or any(not isinstance(o, str) or not o.strip() for o in options)
                or len(set(options)) != len(options) or type(correct) is not int or not 0 <= correct < len(options)):
                return None
            result.append({'kind':'choice','question':question.strip()[:500],
                           'options':[o.strip()[:300] for o in options], 'correct':correct,
                           'explanation':str(item.get('explanation', ''))[:800]})
        return result

    def save_content(plan_id, content):
        for day, entry in content.items():
            db().execute('INSERT OR REPLACE INTO exam_day_content(plan_id,day,focus,quiz,score) VALUES(?,?,?,?,?)',
                         (plan_id,day,entry['focus'][:200],json.dumps(entry['quiz'], ensure_ascii=False),None))

    def public_content(plan_id):
        result = {}
        for row in rows('SELECT * FROM exam_day_content WHERE plan_id=? ORDER BY day', (plan_id,)):
            quiz = json.loads(row['quiz'])
            result[row['day']] = {'focus':row['focus'], 'score':row['score'],
                'questions':[{k:v for k,v in q.items() if k not in ('correct','reference','explanation')} for q in quiz]}
        return result

    def topics_from(value):
        if isinstance(value, str):
            value = re.split(r'[,\n]+', value)
        if not isinstance(value, list):
            return []
        return list(dict.fromkeys(str(t).strip()[:100] for t in value if str(t).strip()))[:20]

    def dates_for(event):
        today = date.today()
        end = date.fromisoformat(event['day'])
        count = (end - today).days
        if not 1 <= count <= 180:
            raise ValueError('Choose an exam 1 to 180 days from today.')
        return [(today + timedelta(days=i)).isoformat() for i in range(count)]

    def memory():
        weak = rows("SELECT topic,AVG(score) AS score FROM activity WHERE kind='quiz' GROUP BY topic HAVING AVG(score)<0.8 ORDER BY AVG(score) LIMIT 12")
        due = rows('SELECT d.topic,COUNT(*) AS count FROM card_schedule s JOIN decks d ON d.id=s.deck_id WHERE s.stage=0 GROUP BY d.topic ORDER BY count DESC LIMIT 12')
        return {'weak_topics':weak, 'repetition_topics':due}

    def demo(days, topics, difficult, remembered, minutes, language):
        priorities = [difficult] + [r['topic'] for r in remembered['weak_topics'] + remembered['repetition_topics']]
        weights = [2 if any(p and (p.casefold() in topic.casefold() or topic.casefold() in p.casefold())
                            for p in priorities) else 1 for topic in topics]
        scores = [0] * len(topics)
        tasks = []
        activities = ('Powtórz notatki','Rozwiąż pytania','Przypomnij sobie materiał') if language == 'pl' else ('Review notes','Practice questions','Recall and review')
        for i, day in enumerate(days):
            scores = [score + weight for score, weight in zip(scores, weights)]
            # Cover every topic once when the available days allow it.
            chosen = i if i < len(topics) else max(range(len(topics)), key=lambda j: scores[j])
            scores[chosen] -= sum(weights)
            tasks.append({'day':day, 'topic':topics[chosen],
                          'activity':activities[i % 3], 'minutes':minutes})
        return tasks

    def read_plan(event_id):
        result = rows('SELECT * FROM exam_plans WHERE event_id=?', (event_id,))
        if not result:
            return None
        plan = result[0]
        plan['topics'] = json.loads(plan['topics'])
        context = rows('SELECT * FROM exam_plan_context WHERE plan_id=?', (plan['id'],))
        plan['source'] = context[0]['source'] if context else 'ai'
        plan['scope'] = context[0]['scope'] if context else ''
        plan['language'] = context[0]['language'] if context else 'en'
        plan['material_labels'] = json.loads(context[0]['material_labels']) if context else []
        plan['tasks'] = rows('SELECT * FROM exam_tasks WHERE plan_id=? ORDER BY day,id', (plan['id'],))
        if plan['tasks'] and not rows('SELECT day FROM exam_day_content WHERE plan_id=? LIMIT 1', (plan['id'],)):
            save_content(plan['id'], recall_content(plan['tasks'], plan['language']))
            db().commit()
        plan['daily_content'] = public_content(plan['id'])
        event = db().execute('SELECT day FROM events WHERE id=?', (event_id,)).fetchone()
        plan['needs_reschedule'] = any(not t['done'] and (t['day'] < date.today().isoformat() or
            (event and t['day'] >= event['day'])) for t in plan['tasks'])
        return plan

    def material_passages(data):
        """Build short, attributed study excerpts from the selected local materials."""
        materials = []
        ids = data.get('note_ids', [])
        if isinstance(ids, str):
            try: ids = json.loads(ids)
            except ValueError: raise ValueError('Choose valid notes.')
        if not isinstance(ids, list) or len(ids) > 20:
            raise ValueError('Choose valid notes.')
        for note_id in dict.fromkeys(str(i) for i in ids):
            if not note_id.isdigit():
                raise ValueError('Choose valid notes.')
            found = rows('SELECT title,body FROM study_notes WHERE id=?', (int(note_id),))
            if not found:
                raise ValueError('A selected note no longer exists.')
            materials.append((found[0]['title'], found[0]['body']))
        pasted = str(data.get('material_text', '')).strip()
        if pasted:
            materials.append(('Pasted notes', pasted[:60000]))
        uploads = [f for f in request.files.getlist('material_pdf') if f.filename]
        if len(uploads) > 20:
            raise ValueError('Choose up to 20 files in total.')
        for upload in uploads:
            if not upload.filename.lower().endswith('.pdf'):
                raise ValueError('Choose a PDF lecture file.')
            try:
                data_bytes = upload.read(12*1024*1024+1)
                if len(data_bytes) > 12*1024*1024:
                    raise ValueError('Each file must be under 12 MB.')
                with pymupdf.open(stream=data_bytes, filetype='pdf') as pdf:
                    text = '\n'.join(pdf[i].get_text() for i in range(min(len(pdf), 100)))
            except (ValueError, RuntimeError) as exc:
                raise ValueError('Could not read the PDF.') from exc
            materials.append((upload.filename[:120], text))
        passages = []
        for label, text in materials:
            clean = re.sub(r'[ \t]+', ' ', text[:60000]).strip()
            parts = re.split(r'\n+|(?<=[.!?])\s+', clean)
            for part in parts:
                part = part.strip()
                if len(part) >= 3:
                    passages.append((label, part[:230]))
        if not passages:
            raise ValueError('Add a saved note, pasted text or a PDF with selectable text.')
        return passages, list(dict.fromkeys(label for label, _ in passages))

    @app.get('/api/exam-plans/<int:event_id>')
    def get_exam_plan(event_id):
        return jsonify(plan=read_plan(event_id))

    @app.get('/api/exam-plans/<int:event_id>/recommendation')
    def exam_recommendation(event_id):
        event = db().execute('SELECT * FROM events WHERE id=?', (event_id,)).fetchone()
        if not event or event['type'] not in ('exam', 'quiz'):
            return jsonify(error='Choose an exam or quiz deadline.'), 400
        remaining = (date.fromisoformat(event['day']) - date.today()).days
        if remaining < 1:
            return jsonify(error='Choose a future exam.'), 400
        return jsonify(days=remaining, minutes=recommended_minutes(remaining, 1), mode='suggestion')

    @app.post('/api/exam-plans/<int:event_id>/recommendation')
    def recommend_exam_minutes(event_id):
        event = db().execute('SELECT * FROM events WHERE id=?', (event_id,)).fetchone()
        if not event or event['type'] not in ('exam', 'quiz'):
            return jsonify(error='Choose an exam or quiz deadline.'), 400
        remaining = (date.fromisoformat(event['day']) - date.today()).days
        if remaining < 1:
            return jsonify(error='Choose a future exam.'), 400
        data = request.get_json(silent=True) or request.form.to_dict()
        topics = topics_from(data.get('topics')) or [event['title']]
        difficulty = str(data.get('difficulty', ''))[:500]
        context = str(data.get('scope', ''))[:1000]
        if data.get('source') == 'materials':
            try:
                passages, _ = material_passages(data)
                context = ' '.join(text for _, text in passages)[:12000]
            except ValueError as exc:
                return jsonify(error=str(exc)), 400
        minutes = recommended_minutes(remaining, len(topics), bool(difficulty))
        mode = 'suggestion'
        if ai_available():
            try:
                raw = generate_text([
                    {'role':'system','content':'Recommend a realistic daily study time for this exam. Return JSON only with a minutes integer from 15 to 120.'},
                    {'role':'user','content':json.dumps({'exam':event['title'], 'days':remaining,
                     'topics':topics, 'difficulty':difficulty, 'material':context}, ensure_ascii=False)}])
                proposed = json.loads(raw.strip().strip(chr(96)).removeprefix('json').strip())['minutes']
                if type(proposed) is not int or not 15 <= proposed <= 120:
                    raise ValueError('Invalid recommendation')
                minutes, mode = proposed, 'ai'
            except (URLError, OSError, ValueError, KeyError, TypeError, AttributeError):
                pass
        return jsonify(days=remaining, minutes=minutes, mode=mode)

    @app.post('/api/exam-plans/<int:event_id>')
    def create_exam_plan(event_id):
        event = db().execute('SELECT * FROM events WHERE id=?', (event_id,)).fetchone()
        if not event or event['type'] not in ('exam','quiz'):
            return jsonify(error='Choose an exam or quiz deadline.'), 400
        data = request.get_json(silent=True) or request.form.to_dict()
        if not request.is_json:
            try: data['minutes'] = int(data.get('minutes', ''))
            except (ValueError, TypeError): return jsonify(error='Enter valid daily minutes.'), 400
        minutes = data.get('minutes')
        topics = topics_from(data.get('topics'))
        difficult = str(data.get('difficulty', '')).strip()[:500]
        source = data.get('source', 'ai')
        scope = str(data.get('scope', '')).strip()[:1000]
        if source not in ('ai', 'materials'):
            return jsonify(error='Choose AI or study materials.'), 400
        if not topics:
            topics = [event['title'][:100]]
        if type(minutes) is not int or not 5 <= minutes <= 480:
            return jsonify(error='Enter 5 to 480 minutes per day.'), 400
        try:
            days = dates_for(event)
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        if read_plan(event_id):
            return jsonify(error='A plan already exists for this deadline.'), 409
        remembered = memory()
        # Leave some room for catching up when a study day is missed.
        block = max(1, int(minutes * 0.8))
        # A near-term exam may have more topics than days. Group topics into
        # each day's block so every requested topic is represented.
        if len(topics) > len(days):
            groups = [' / '.join(topics[i::len(days)]) for i in range(len(days))]
        else:
            groups = topics
        language = 'pl' if data.get('language') == 'pl' else 'en'
        tasks = demo(days, groups, difficult, remembered, block, language)
        mode = 'demo'
        labels = []
        references = {}
        generated_content = {}
        passages = []
        if source == 'materials':
            try:
                passages, labels = material_passages(data)
            except ValueError as exc:
                return jsonify(error=str(exc)), 400
            actions = ('Przeczytaj i wyjaśnij własnymi słowami', 'Sprawdź się na podstawie fragmentu', 'Powtórz z pamięci') if language == 'pl' else ('Read and explain in your own words', 'Test yourself on the excerpt', 'Recall without looking')
            tasks = []
            for i, day in enumerate(days):
                # Move through the material before repeating it.
                index = min(len(passages)-1, i * len(passages) // len(days)) if len(days) < len(passages) else i % len(passages)
                label, excerpt = passages[index]
                if i >= len(passages):
                    weak_terms = [difficult] + [r['topic'] for r in remembered['weak_topics'] + remembered['repetition_topics']]
                    priority = [(name, text) for name, text in passages if any(
                        term and term.casefold() in (name + ' ' + text).casefold() for term in weak_terms)]
                    if priority and i % 2:
                        label, excerpt = priority[(i // 2) % len(priority)]
                words = set(re.findall(r'\w{4,}', (label + ' ' + excerpt).casefold()))
                match = max(groups, key=lambda group: len(words & set(re.findall(r'\w{4,}', group.casefold()))))
                topic = match if len(groups) == 1 or words & set(re.findall(r'\w{4,}', match.casefold())) else label[:100]
                tasks.append({'day':day, 'topic':topic, 'minutes':block,
                              'activity':f'{actions[i % len(actions)]} · {label[:70]} · {excerpt}',
                              'focus':f'{label[:70]} · ' + (f'fragment {index+1}' if language == 'pl' else f'section {index+1}')})
                references[day] = excerpt
            mode = 'materials'
        if ai_available():
            prompt = {'exam':event['title'], 'days':days, 'minutes_per_day':minutes, 'topics':groups,
                      'difficult':difficult, 'scope':scope or 'Cover the essential foundations and practical examples.',
                      'memory':remembered, 'language':language,
                      'materials':[(label, text) for label, text in passages][:100]}
            try:
                raw = generate_text([
                    {'role':'system','content':'Create a progressive study plan. Return only a JSON array with exactly one object per supplied day. Each object has day, topic (one of the supplied topics), focus (a distinct specific subtopic), activity (specific practice instruction), and quiz (1-3 objects with question, options array, correct zero-based index, explanation). Each quiz must only cover material introduced on or before that day. Cover every supplied topic. If materials are provided, base the plan and quiz only on them. Otherwise use the scope or teach fundamentals. Prioritize difficult and weak topics. Write in the requested language.'},
                    {'role':'user','content':json.dumps(prompt, ensure_ascii=False)}])
                parsed = json.loads(raw.strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip())
                if not isinstance(parsed, list) or len(parsed) != len(days):
                    raise ValueError('Invalid plan')
                by_day = {t['day']:t for t in parsed}
                if set(by_day) != set(days) or any(t.get('topic') not in groups or not isinstance(t.get('activity'), str) or not t['activity'].strip() for t in parsed) or set(t['topic'] for t in parsed) != set(groups):
                    raise ValueError('Invalid plan')
                tasks = [{'day':day,'topic':by_day[day]['topic'],'activity':by_day[day]['activity'].strip()[:200],'minutes':block} for day in days]
                for task in tasks:
                    day = task['day']
                    entry = by_day[day]
                    quiz = valid_quiz(entry.get('quiz'))
                    focus = entry.get('focus')
                    if isinstance(focus, str) and focus.strip():
                        task['focus'] = focus.strip()[:200]
                        if quiz:
                            generated_content[day] = {'focus':task['focus'], 'quiz':quiz}
                mode = 'ai'
            except (URLError, OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
                pass
        if source == 'ai' and mode == 'demo':
            phases = ('Poznaj podstawy', 'Przećwicz przykłady', 'Sprawdź się z pamięci', 'Powtórz trudniejsze zagadnienia') if language == 'pl' else (
                'Learn the fundamentals', 'Practice examples', 'Recall without notes', 'Review difficult concepts')
            for i, task in enumerate(tasks):
                task['activity'] = phases[i % len(phases)] + (f' · {scope[:120]}' if scope else '')
                task['focus'] = task['topic'] + ' · ' + phases[i % len(phases)]
        plan_id = db().execute('INSERT INTO exam_plans(event_id,minutes,topics,difficulty,mode) VALUES(?,?,?,?,?)',
                               (event_id,minutes,json.dumps(topics, ensure_ascii=False),difficult,mode)).lastrowid
        db().execute('INSERT INTO exam_plan_context(plan_id,source,scope,material_labels,language) VALUES(?,?,?,?,?)',
                     (plan_id,source,scope,json.dumps(labels, ensure_ascii=False),language))
        for task in tasks:
            db().execute('INSERT INTO exam_tasks(plan_id,day,topic,activity,minutes) VALUES(?,?,?,?,?)',
                         (plan_id,task['day'],task['topic'],task['activity'],task['minutes']))
        content = recall_content(tasks, language, references if mode != 'ai' else {})
        content.update({day:entry for day,entry in generated_content.items() if entry})
        save_content(plan_id, content)
        db().commit()
        return jsonify(plan=read_plan(event_id))

    @app.post('/api/exam-tasks/<int:task_id>')
    def complete_exam_task(task_id):
        done = (request.get_json(silent=True) or {}).get('done')
        if type(done) is not bool:
            return jsonify(error='Choose a valid completion state.'), 400
        cursor = db().execute('UPDATE exam_tasks SET done=? WHERE id=?', (int(done),task_id))
        if cursor.rowcount:
            if done:
                record_study(db(), 'exam-task', task_id)
            else:
                db().execute("DELETE FROM study_hunger_events WHERE kind='exam-task' AND reference=?", (str(task_id),))
        db().commit()
        return (jsonify(ok=True) if cursor.rowcount else (jsonify(error='Task not found.'), 404))

    @app.post('/api/exam-plans/<int:event_id>/quiz')
    def exam_day_quiz(event_id):
        data = request.get_json(silent=True) or {}
        row = db().execute('SELECT c.* FROM exam_day_content c JOIN exam_plans p ON p.id=c.plan_id WHERE p.event_id=? AND c.day=?',
                           (event_id, data.get('day', ''))).fetchone()
        if not row:
            return jsonify(error='Daily quiz not found.'), 404
        quiz = json.loads(row['quiz'])
        if data.get('action') == 'reveal':
            return jsonify(questions=[{k:v for k,v in q.items() if k != 'correct'} for q in quiz])
        answers = data.get('answers')
        if not isinstance(answers, list) or len(answers) != len(quiz):
            return jsonify(error='Answer every question.'), 400
        correct = []
        for question, answer in zip(quiz, answers):
            if question['kind'] == 'recall':
                if type(answer) is not bool:
                    return jsonify(error='Choose a self-assessment for each question.'), 400
                correct.append(answer)
            else:
                if type(answer) is not int or not 0 <= answer < len(question['options']):
                    return jsonify(error='Choose a valid answer for each question.'), 400
                correct.append(answer == question['correct'])
        score = sum(correct) / len(correct)
        db().execute('UPDATE exam_day_content SET score=? WHERE plan_id=? AND day=?', (score,row['plan_id'],row['day']))
        record_study(db(), 'exam-quiz', f"{row['plan_id']}:{row['day']}")
        db().commit()
        return jsonify(score=score, correct=correct, questions=[{k:v for k,v in q.items() if k != 'correct'} for q in quiz])

    @app.post('/api/exam-plans/<int:event_id>/reschedule')
    def reschedule_exam_plan(event_id):
        event = db().execute('SELECT * FROM events WHERE id=?', (event_id,)).fetchone()
        plan = read_plan(event_id)
        if not event or not plan:
            return jsonify(error='Plan not found.'), 404
        try:
            days = dates_for(event)
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        minutes = (request.get_json(silent=True) or {}).get('minutes', plan['minutes'])
        if type(minutes) is not int or not 5 <= minutes <= 480:
            return jsonify(error='Enter 5 to 480 minutes per day.'), 400
        pending = [t for t in plan['tasks'] if not t['done']]
        previous = {r['day']:r for r in rows('SELECT * FROM exam_day_content WHERE plan_id=?', (plan['id'],))}
        task_references = {}
        task_focus = {}
        previous_prefix = {}
        seen_activities = set()
        for task in plan['tasks']:
            old = previous.get(task['day'])
            if old:
                questions = json.loads(old['quiz'])
                task_focus[task['activity']] = old['focus']
                if questions and questions[0].get('kind') == 'recall':
                    task_references[task['activity']] = questions[0].get('reference', '')
            seen_activities.add(task['activity'])
            previous_prefix[task['day']] = set(seen_activities)
        # Completed work today also consumes today's available time.
        capacity = [minutes] * len(days)
        for task in plan['tasks']:
            if task['done'] and task['day'] in days:
                i = days.index(task['day']); capacity[i] = max(0, capacity[i] - task['minutes'])
        if sum(t['minutes'] for t in pending) > sum(capacity):
            return jsonify(error='Not enough time remains. Increase minutes per day to reschedule.'), 409
        db().execute('DELETE FROM exam_tasks WHERE plan_id=? AND done=0', (plan['id'],))
        total = sum(t['minutes'] for t in pending)
        task_index = 0
        remaining = pending[0]['minutes'] if pending else 0
        for i, day in enumerate(days):
            if not total:
                break
            fair_share = (total + len(days) - i - 1) // (len(days) - i)
            quota = min(capacity[i], max(fair_share, total - sum(capacity[i+1:])))
            while quota and task_index < len(pending):
                task = pending[task_index]
                amount = min(quota, remaining)
                db().execute('INSERT INTO exam_tasks(plan_id,day,topic,activity,minutes) VALUES(?,?,?,?,?)',
                             (plan['id'],day,task['topic'],task['activity'],amount))
                quota -= amount; remaining -= amount; total -= amount
                if not remaining:
                    task_index += 1
                    remaining = pending[task_index]['minutes'] if task_index < len(pending) else 0
        db().execute('UPDATE exam_plans SET minutes=? WHERE id=?', (minutes,plan['id']))
        updated = rows('SELECT * FROM exam_tasks WHERE plan_id=? ORDER BY day,id', (plan['id'],))
        # Rebuild quizzes in the new order so they never ask about future work.
        daily = {}
        for task in updated:
            task['focus'] = task_focus.get(task['activity'], task['topic'])
            daily.setdefault(task['day'], []).append(task)
        language = plan['language']
        content = recall_content(updated, language, task_references)
        db().execute('DELETE FROM exam_day_content WHERE plan_id=?', (plan['id'],))
        save_content(plan['id'], content)
        covered = set()
        for day, tasks in daily.items():
            covered.update(t['activity'] for t in tasks)
            candidates = [old_day for old_day in previous if previous_prefix.get(old_day, set()) <= covered
                          and any(t['activity'] in previous_prefix.get(old_day, set()) for t in tasks)]
            same_day = day in candidates and all(t['done'] for t in tasks)
            # Keep an AI quiz when all the material it could reference has been scheduled.
            ai_candidates = [d for d in candidates if json.loads(previous[d]['quiz'])[0]['kind'] == 'choice']
            if same_day or ai_candidates:
                old = previous[day if same_day else ai_candidates[-1]]
                score = old['score'] if same_day else None
                db().execute('UPDATE exam_day_content SET focus=?,quiz=?,score=? WHERE plan_id=? AND day=?',
                             (old['focus'],old['quiz'],score,plan['id'],day))
        db().commit()
        return jsonify(plan=read_plan(event_id))
