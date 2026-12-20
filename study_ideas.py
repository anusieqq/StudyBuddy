"""Personalized study ideas and a persistent reading list."""
import json
import random
import re
from flask import jsonify, request

TOPICS = [
    (('drawing','draw','rys','ilustr'), [
        ('Techniki cieniowania brył','Shading geometric forms'),
        ('Perspektywa dwuzbiegowa w szkicu','Two-point perspective sketching'),
        ('Kontrast tonalny w portrecie','Tonal contrast in portraiture'),
        ('Gest i linia w szkicowaniu postaci','Gesture and line in figure sketching'),
        ('Kompozycja za pomocą plam światła','Composing with patches of light')]),
    (('photo','fotograf'), [
        ('Trójkąt ekspozycji w praktyce','The exposure triangle in practice'),
        ('Kierunek światła w portrecie','Lighting direction in portraiture'),
        ('Głębia ostrości i ogniskowa','Depth of field and focal length'),
        ('Kadrowanie i prowadzenie wzroku','Framing and visual leading lines')]),
    (('music','muzyk','guitar','gitara','piano'), [
        ('Budowa akordów septymowych','Building seventh chords'),
        ('Synkopa i podziały rytmiczne','Syncopation and rhythmic subdivisions'),
        ('Funkcje harmoniczne w progresjach','Harmonic functions in chord progressions'),
        ('Rozpoznawanie interwałów ze słuchu','Recognizing intervals by ear')]),
    (('program','coding','informat','komputer','software','computer science'), [
        ('Złożoność wyszukiwania binarnego','Complexity of binary search'),
        ('Modelowanie relacji w bazach danych','Modeling database relationships'),
        ('Testy jednostkowe i przypadki brzegowe','Unit tests and edge cases'),
        ('Rekurencja na przykładzie drzew','Recursion with trees')]),
    (('game','granie','gry','gaming'), [
        ('Projektowanie pętli rozgrywki','Designing gameplay loops'),
        ('Balansowanie mechanik zasobów','Balancing resource mechanics'),
        ('Czytelność interfejsu w grach','Interface readability in games'),
        ('Krzywa trudności poziomów','Level difficulty curves')]),
    (('sport','fitness','biegan','running'), [
        ('Pomiar intensywności treningu','Measuring training intensity'),
        ('Okresowość i regeneracja w treningu','Training periodization and recovery'),
        ('Analiza techniki ruchu','Movement technique analysis'),
        ('Planowanie obciążeń tygodniowych','Planning weekly training loads')]),
    (('read','czytan','literatur','book','książ'), [
        ('Narrator i perspektywa w powieści','Narrators and perspective in novels'),
        ('Symbolika w analizie tekstu','Symbolism in textual analysis'),
        ('Budowa argumentu w eseju','Structuring an essay argument'),
        ('Tempo narracji i chronologia','Narrative pacing and chronology')]),
    (('psycholog',), [
        ('Pamięć robocza a obciążenie poznawcze','Working memory and cognitive load'),
        ('Metody pomiaru uwagi','Methods for measuring attention'),
        ('Trafność i rzetelność kwestionariuszy','Validity and reliability of questionnaires')]),
    (('biolog',), [
        ('Transport przez błony komórkowe','Transport across cell membranes'),
        ('Regulacja ekspresji genów','Regulation of gene expression'),
        ('Zależności w łańcuchach pokarmowych','Food web relationships')]),
    (('management','zarządz','business','ekonom'), [
        ('Analiza kosztów i korzyści projektu','Project cost-benefit analysis'),
        ('Mapowanie interesariuszy','Stakeholder mapping'),
        ('Wskaźniki efektywności organizacji','Organizational performance indicators')]),
]


def offline_ideas(interests, language):
    results = []
    for interest in interests:
        match = next((items for words,items in TOPICS if any(w in interest.casefold() for w in words)), None)
        if match:
            for pl,en in match:
                results.append(dict(topic=pl if language == 'pl' else en, interest=interest,
                                    description='Praktyczne zagadnienie powiązane z zainteresowaniem.' if language == 'pl' else 'A practical concept connected to this interest.'))
        else:
            templates = (['Analiza przykładu', 'Porównanie metod', 'Podstawowe narzędzia', 'Rozwiązywanie typowych problemów']
                         if language == 'pl' else ['Case study analysis','Comparing methods','Core tools','Solving common problems'])
            for template in templates:
                results.append(dict(topic=template + ' · ' + interest,interest=interest,
                                    description='Szkic tematu do doprecyzowania.' if language == 'pl' else 'A suggested topic to refine.'))
    return results


def register_study_ideas(app, db, rows, ai_available, generate_text):
    def interests():
        value = db().execute('SELECT interests FROM student_details WHERE id=1').fetchone()[0] or ''
        return list(dict.fromkeys(x.strip()[:80] for x in re.split(r'[,;\n]+',value) if x.strip()))[:12]

    def state():
        batch = db().execute('SELECT COALESCE(MAX(batch),0) FROM study_ideas').fetchone()[0]
        meta = db().execute('SELECT interests,language,major FROM study_idea_batches WHERE batch=?',(batch,)).fetchone()
        return dict(ideas=rows('SELECT * FROM study_ideas WHERE batch=? ORDER BY id',(batch,)),
                    saved=rows('SELECT * FROM study_ideas WHERE saved=1 ORDER BY id DESC'), interests=interests(),
                    batch_interests=json.loads(meta['interests']) if meta else [], language=meta['language'] if meta else None,
                    major=major(), batch_major=meta['major'] if meta else '')

    def major():
        return (db().execute('SELECT major FROM profile WHERE id=1').fetchone()[0] or '').strip()

    @app.get('/api/study-ideas')
    def get_study_ideas():
        return jsonify(state())

    @app.post('/api/study-ideas')
    def generate_ideas():
        language = (request.get_json(silent=True) or {}).get('language','en')
        if language not in ('en','pl'):
            return jsonify(error='Invalid language.'),400
        interests_list = interests()
        study_major = major()
        if not interests_list and not study_major:
            return jsonify(error='Add interests or a study programme to your profile first.'),400
        recent = rows('SELECT topic FROM study_ideas ORDER BY id DESC LIMIT 100')
        seen = {r['topic'].casefold() for r in recent}
        ideas, mode = [], 'offline'
        if ai_available():
            try:
                prompt = ('Return only a JSON array of up to 8 objects with topic, interest, description, category. '
                          'Suggest 4 specific learning subtopics for personal interests (category "interest") and '
                          '4 for the degree programme (category "major"). Skip a category if empty. '
                          'Never repeat the interest or degree as the topic. Use the requested language. Avoid previous topics.')
                response = generate_text([{'role':'system','content':prompt},
                    {'role':'user','content':json.dumps({'interests':interests_list,'major':study_major,'language':language,
                                                          'previous':[r['topic'] for r in recent[:30]]},ensure_ascii=False)}])
                match = re.search(r'\[.*\]',response,re.S)
                parsed = json.loads(match.group() if match else response)
                if isinstance(parsed,list):
                    for item in parsed[:16]:
                        if not isinstance(item,dict) or not all(isinstance(item.get(k),str) for k in ('topic','interest','description')):
                            continue
                        topic = item['topic'].strip()[:160]
                        if topic and topic.casefold() not in seen and topic.casefold() not in {i.casefold() for i in interests_list}:
                            category = item.get('category','interest')
                            if category not in ('interest','major') or (category == 'interest' and not interests_list) or (category == 'major' and not study_major):
                                continue
                            ideas.append(dict(topic=topic,interest=item['interest'][:120],description=item['description'][:300],category=category,mode='ai'))
                            seen.add(topic.casefold())
                    if ideas: mode = 'ai'
            except (ValueError,TypeError,KeyError,OSError,IndexError):
                pass
        for category, subjects in [('interest',interests_list),('major',[study_major] if study_major else [])]:
            candidates = [dict(x,category=category,mode='offline') for x in offline_ideas(subjects,language)]
            random.SystemRandom().shuffle(candidates)
            angles = ['Analiza przykładów', 'Ćwiczenia praktyczne', 'Najczęstsze błędy'] if language == 'pl' else ['Example analysis', 'Practical exercises', 'Common mistakes']
            variants = [dict(item,topic=angle + ' · ' + item['topic']) for angle in angles for item in candidates]
            for item in candidates + variants:
                if sum(x['category'] == category for x in ideas) >= 4: break
                if item['topic'].casefold() not in seen:
                    ideas.append(item); seen.add(item['topic'].casefold())
        if not ideas:
            return jsonify(error='No new suggestions available. Add another interest.'),400
        batch = db().execute('SELECT COALESCE(MAX(batch),0)+1 FROM study_ideas').fetchone()[0]
        db().execute('INSERT INTO study_idea_batches(batch,interests,language,major) VALUES(?,?,?,?)',
                     (batch,json.dumps(interests_list,ensure_ascii=False),language,study_major))
        for item in ideas:
            db().execute('INSERT INTO study_ideas(topic,interest,description,mode,batch,category) VALUES(?,?,?,?,?,?)',
                         (item['topic'],item['interest'],item['description'],item['mode'],batch,item['category']))
        db().commit()
        return jsonify(state())

    @app.post('/api/study-ideas/<int:ident>')
    def save_idea(ident):
        saved = (request.get_json(silent=True) or {}).get('saved')
        if type(saved) is not bool:
            return jsonify(error='Choose whether to save the topic.'),400
        cursor = db().execute('UPDATE study_ideas SET saved=? WHERE id=?',(int(saved),ident))
        if not cursor.rowcount:
            return jsonify(error='Topic not found.'),404
        db().commit()
        return jsonify(state())
