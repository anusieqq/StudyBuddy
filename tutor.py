"""Grounded, explain-first tutoring and concept-level review reminders."""
import json
import re
import unicodedata
from datetime import date, timedelta

STOP = set("""about after also answer before being between could does each from have into more most
only other same some than that their them then there these they this through using very what when
where which while with would your explanation concept describes because means
albo ale aby bez dla gdy jest jako jakie jak jego jej ktore ktory miedzy moze
oraz przez sie tego temu tych tylko tym wedlug wiec wraz wszystkie wyjasnienie""".split())


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.casefold().replace('ł','l'))
                   if not unicodedata.combining(c))


def missing_terms(reference, explanation):
    """Approximate key terms for offline hints."""
    def terms(text):
        return [w for w in re.findall(r'[^\W\d_]+', text) if len(w) >= 4 and normalized(w) not in STOP]
    supplied = terms(explanation)
    def covered(word):
        word = normalized(word)
        return any(word == normalized(other) or (len(word) >= 6 and len(other) >= 6 and word[:5] == normalized(other)[:5])
                   for other in supplied)
    return [word for word in dict.fromkeys(terms(reference)) if not covered(word)][:4]


def record_difficulty(db, card, concepts):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    for concept in concepts:
        db.execute("""INSERT INTO tutor_difficulties(deck_id,card_index,concept,due,misses)
                      VALUES(?,?,?,?,1) ON CONFLICT(deck_id,card_index,concept)
                      DO UPDATE SET due=excluded.due,misses=misses+1""",
                   (card['deck_id'],card['index'],concept,tomorrow))


def teaching_reference(card):
    question, answer = card['question'], card['answer']
    if '____' in question:
        return question.split(':',1)[-1].strip().replace('____',answer,1)
    return answer


def evaluate(reference, explanation, generate_text=None, question=''):
    concepts = missing_terms(reference, explanation)
    correct = not concepts
    mode = 'offline'
    if generate_text:
        try:
            result = generate_text([
                {'role':'system','content':'Evaluate the explanation against the reference. Return JSON with correct (boolean), missing_concepts (array of short concepts explicitly present in the reference), and feedback (short text in the student language). Do not provide the full answer.'},
                {'role':'user','content':json.dumps({'question':question,'reference':reference,'explanation':explanation})}])
            data = json.loads(result.strip().removeprefix('json').removeprefix('```').removesuffix('```').strip())
            if type(data.get('correct')) is bool and isinstance(data.get('missing_concepts'), list):
                concepts = [c.strip()[:80] for c in data['missing_concepts'] if isinstance(c,str) and c.strip()
                            and normalized(c.strip()) in normalized(reference)][:4]
                if not data['correct'] and not concepts:
                    concepts = missing_terms(reference, explanation)
                return data['correct'], concepts, str(data.get('feedback',''))[:500], 'ai'
        except Exception:
            pass
    return correct, concepts, '', mode
