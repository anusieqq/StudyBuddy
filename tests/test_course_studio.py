import os
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from app import create_app
from course_studio import quiz_from_text, parse_model_tree


class CourseStudioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'test.sqlite'
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY':'', 'GEMINI_API_KEY':''})
        self.env.start()
        self.client = create_app(self.path).test_client()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def create(self, **kwargs):
        response = self.client.post('/api/courses', json={'topic':'Photosynthesis', 'level':'Basic', 'language':'en', **kwargs})
        self.assertEqual(response.status_code, 201)
        return response.json

    def test_demo_tree_levels_and_persistence(self):
        basic = self.create()
        advanced = self.create(level='Advanced')
        self.assertEqual(basic['mode'], 'demo')
        self.assertGreater(len(advanced['modules']), len(basic['modules']))
        self.assertEqual(basic['progress'], 0)
        self.assertTrue(basic['modules'][0]['lessons'][0]['quiz'][0]['options'])
        self.assertNotIn('answer', basic['modules'][0]['lessons'][0]['quiz'][0])
        reopened = create_app(self.path).test_client()
        self.assertEqual(len(reopened.get('/api/courses').json['courses']), 2)
        self.assertEqual(reopened.get(f"/api/courses/{basic['id']}").status_code, 200)

    def test_progress_quiz_and_flashcards(self):
        course = self.create()
        lesson = course['modules'][0]['lessons'][0]
        url = f"/api/courses/{course['id']}/lessons/{lesson['id']}"
        self.assertEqual(self.client.post(url, json={'answers':[]}).status_code, 400)
        read = self.client.post(url, json={'read':True}).json['course']
        self.assertGreater(read['progress'], 0)
        with closing(sqlite3.connect(self.path)) as db:
            quiz = json.loads(db.execute('SELECT quiz FROM course_lessons WHERE id=?',(lesson['id'],)).fetchone()[0])
        answers = [q['options'].index(q['answer']) for q in quiz]
        result = self.client.post(url, json={'answers':answers}).json
        self.assertEqual(result['result']['score'], 1)
        self.assertGreater(result['course']['progress'], read['progress'])
        deck_id = self.client.post(url + '/cards', json={}).json['deck_id']
        self.assertEqual(self.client.post(url + '/cards', json={}).json['deck_id'], deck_id)
        self.assertEqual(self.client.get(f'/api/decks/{deck_id}').status_code, 200)
        self.client.delete(f'/api/decks/{deck_id}')
        self.assertNotEqual(self.client.post(url + '/cards', json={}).json['deck_id'], None)
        path_deck = self.client.post(f"/api/courses/{course['id']}/cards", json={}).json['deck_id']
        self.assertEqual(self.client.get(f'/api/decks/{path_deck}').status_code, 200)
        self.assertEqual(self.client.delete(f"/api/courses/{course['id']}").status_code, 200)
        self.assertEqual(self.client.get(f"/api/courses/{course['id']}").status_code, 404)

    def test_ai_and_invalid_ai_fallback(self):
        tree = [{'title':'Foundations','lessons':[{'title':'Light','body':'Light supplies energy.',
                'quiz':[{'question':'What supplies energy?','options':['Light','Water'],'correct':0,'explanation':'Light supplies energy.'}]}]}]
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text', return_value=json.dumps(tree)):
            self.assertEqual(self.create()['mode'], 'ai')
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text', return_value='invalid'):
            response = self.client.post('/api/courses', json={'topic':'Light'})
            self.assertEqual(response.status_code, 502)
            self.assertEqual(response.json['code'], 'generation_failed')
            self.assertEqual(self.create(demo=True)['mode'], 'demo')
        self.assertEqual(parse_model_tree('```json\n' + json.dumps({'modules':tree}) + '\n```')[0]['title'], 'Foundations')

    def test_provider_failure_does_not_save_demo(self):
        from urllib.error import HTTPError
        error = HTTPError('https://example.invalid', 403, 'Forbidden', {}, None)
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text', side_effect=error):
            response = self.client.post('/api/courses', json={'topic':'Light'})
        self.assertEqual(response.status_code, 502)
        self.assertIn('403', response.json['error'])
        self.assertEqual(self.client.get('/api/courses').json['courses'], [])

    def test_source_outline_and_validation(self):
        class Response:
            headers = type('Headers', (), {'get_content_charset':lambda self:'utf-8'})()
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, size): return b'<title>Biology</title><p>Chlorophyll absorbs light in the chloroplast.</p>'
        with patch('app.urlopen', return_value=Response()):
            course = self.create(links=['https://example.edu/biology'])
        self.assertEqual(course['mode'], 'source')
        self.assertEqual(course['sources'][0]['url'], 'https://example.edu/biology')
        self.assertEqual(self.client.post('/api/courses', json={'topic':'Biology','links':['file:///tmp/test']}).status_code, 400)
        self.assertEqual(self.client.post('/api/courses', json={'topic':''}).status_code, 400)

    def test_concept_quiz_and_reading_gate(self):
        course = self.create(topic='Fotosynteza', language='pl')
        lesson = course['modules'][0]['lessons'][0]
        self.assertIn('Co przekształca', lesson['quiz'][0]['question'])
        url = f"/api/courses/{course['id']}/lessons/{lesson['id']}"
        self.assertEqual(self.client.post(url, json={'answers':[0]}).status_code, 400)
        self.assertEqual(self.client.post(url, json={'read':True}).status_code, 200)

    def test_outline_does_not_make_quiz_from_instructions(self):
        course = self.create(topic='Historia lokalna', language='pl')
        lesson = course['modules'][0]['lessons'][0]
        self.assertEqual(lesson['quiz'], [])
        self.assertEqual(quiz_from_text('Podstawy','Zdefiniuj podstawowe pojęcia i podaj przykład.','pl'), [])
        url = f"/api/courses/{course['id']}/lessons/{lesson['id']}"
        self.assertEqual(self.client.post(url + '/cards', json={}).status_code, 400)
        self.assertEqual(self.client.post(url, json={'answers':[]}).status_code, 400)

    def test_notes_become_source_lessons(self):
        notes = 'Chlorophyll absorbs light in chloroplasts. Plants use light energy to produce chemical energy.'
        course = self.create(topic='Plant biology', notes=notes)
        self.assertEqual(course['mode'], 'source')
        lesson = course['modules'][0]['lessons'][0]
        self.assertIn('Chlorophyll', lesson['body'])
        self.assertTrue(lesson['quiz'])
        reopened = self.client.get(f"/api/courses/{course['id']}").json
        self.assertEqual(reopened['modules'][0]['lessons'][0]['body'], lesson['body'])

    def test_legacy_outline_is_repaired_on_restart(self):
        course = self.create(topic='Historia lokalna', language='pl')
        lesson = course['modules'][0]['lessons'][0]
        with closing(sqlite3.connect(self.path)) as db:
            db.execute('UPDATE course_lessons SET quiz=?,score=1 WHERE id=?',
                       (json.dumps([{'question':'Uzupełnij zdanie: Zdefiniuj ____ pojęcia',
                                     'answer':'podstawowe','options':['podstawowe','podaj']}]),lesson['id']))
            db.commit()
        reopened = create_app(self.path).test_client()
        repaired = reopened.get(f"/api/courses/{course['id']}").json['modules'][0]['lessons'][0]
        self.assertEqual(repaired['quiz'], [])
        self.assertIsNone(repaired['score'])


if __name__ == '__main__':
    unittest.main()
