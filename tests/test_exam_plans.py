import json
import io
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch
import pymupdf

from app import create_app
from exam_plans import infer_event_type


class ExamPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'exam.sqlite'
        self.client = create_app(self.path).test_client()
        self.today = date.today()
        self.event = self.add_event('Algorithms exam', 10, 'exam')
        self.ai = patch('app.model_text', side_effect=OSError)
        self.ai.start()
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY':'', 'GEMINI_API_KEY':''})
        self.env.start()
        self.client.post('/api/ai/provider', json={'provider':'api','model':'qwen3:4b'})

    def tearDown(self):
        self.env.stop(); self.ai.stop(); self.temp.cleanup()

    def add_event(self, title, days, kind):
        self.client.post('/api/events', json={'title':title,'day':(self.today+timedelta(days=days)).isoformat(),'type':kind})
        return next(e['id'] for e in self.client.get('/api/state').json['events'] if e['title'] == title)

    def generate(self):
        return self.client.post(f'/api/exam-plans/{self.event}', json={'minutes':45,'topics':['Networks','Graphs'], 'difficulty':'Graphs'})

    def test_demo_generation_and_daily_tasks(self):
        plan = self.generate().json['plan']
        self.assertEqual(plan['mode'], 'demo')
        self.assertEqual(len(plan['tasks']), 10)
        self.assertEqual(plan['tasks'][0]['day'], self.today.isoformat())
        self.assertEqual(plan['tasks'][-1]['day'], (self.today+timedelta(days=9)).isoformat())
        self.assertGreater(sum(t['topic']=='Graphs' for t in plan['tasks']), sum(t['topic']=='Networks' for t in plan['tasks']))
        task = self.client.get('/api/state').json['daily']['exam_tasks'][0]
        self.client.post(f"/api/exam-tasks/{task['id']}", json={'done':True})
        self.assertTrue(self.client.get('/api/state').json['daily']['exam_tasks'][0]['done'])
        self.assertEqual(self.generate().status_code, 409)
        self.assertEqual(infer_event_type('Kolokwium z matematyki'), 'quiz')

    def test_ai_generation_and_invalid_response_fallback(self):
        days = [(self.today+timedelta(days=i)).isoformat() for i in range(10)]
        response = json.dumps([{'day':d,'topic':['Networks','Graphs'][i%2],'activity':'Practice'} for i,d in enumerate(days)])
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text', return_value=response):
            self.assertEqual(self.generate().json['plan']['mode'], 'ai')
        quiz = self.add_event('Physics quiz', 4, 'quiz')
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text', return_value='invalid'):
            result = self.client.post(f'/api/exam-plans/{quiz}', json={'minutes':30,'topics':['Physics']})
            self.assertEqual(result.json['plan']['mode'], 'demo')

    def test_reschedule_preserves_completed_and_respects_capacity(self):
        plan = self.generate().json['plan']
        first = plan['tasks'][0]
        self.client.post(f"/api/exam-tasks/{first['id']}", json={'done':True})
        tomorrow = self.today + timedelta(days=2)
        class Clock(date):
            @classmethod
            def today(cls): return tomorrow
        with patch('exam_plans.date', Clock):
            self.assertTrue(self.client.get(f'/api/exam-plans/{self.event}').json['plan']['needs_reschedule'])
            self.assertEqual(self.client.post(f'/api/exam-plans/{self.event}/reschedule', json={'minutes':5}).status_code, 409)
            updated = self.client.post(f'/api/exam-plans/{self.event}/reschedule', json={'minutes':60}).json['plan']
            self.assertFalse(updated['needs_reschedule'])
            self.assertTrue(any(t['id']==first['id'] and t['done'] for t in updated['tasks']))
            self.assertTrue(all(t['day'] >= tomorrow.isoformat() for t in updated['tasks'] if not t['done']))
            self.assertEqual(sum(t['minutes'] for t in plan['tasks']), sum(t['minutes'] for t in updated['tasks']))

    def test_only_future_exam_or_quiz(self):
        other = self.add_event('Essay', 3, 'other')
        today = self.add_event('Today quiz', 0, 'quiz')
        for event in (other, today):
            self.assertEqual(self.client.post(f'/api/exam-plans/{event}', json={'minutes':30,'topics':['A']}).status_code, 400)

    def test_material_plan_uses_saved_notes_and_persists_attribution(self):
        note = self.client.post('/api/organizer/notes', json={
            'title':'Graph lecture', 'body':'A graph consists of vertices and edges. Breadth first search uses a queue.'
        }).json['id']
        result = self.client.post(f'/api/exam-plans/{self.event}', json={
            'minutes':30, 'topics':['Graphs'], 'source':'materials', 'note_ids':[note], 'language':'en'
        })
        self.assertEqual(result.status_code, 200)
        plan = result.json['plan']
        self.assertEqual((plan['mode'], plan['source']), ('materials', 'materials'))
        self.assertEqual(plan['material_labels'], ['Graph lecture'])
        self.assertTrue(any('vertices and edges' in task['activity'] for task in plan['tasks']))
        self.client.delete(f'/api/organizer/notes/{note}')
        self.assertEqual(self.client.get(f'/api/exam-plans/{self.event}').json['plan']['material_labels'], ['Graph lecture'])

    def test_pdf_and_pasted_materials(self):
        with pymupdf.open() as pdf:
            page = pdf.new_page()
            page.insert_text((72, 72), 'A stack uses last in first out ordering.')
            content = pdf.tobytes()
        result = self.client.post(f'/api/exam-plans/{self.event}', data={
            'minutes':'30', 'topics':'Stacks', 'source':'materials', 'note_ids':'[]',
            'material_text':'A queue uses first in first out ordering.',
            'material_pdf':(io.BytesIO(content), 'lecture.pdf')
        })
        self.assertEqual(result.status_code, 200)
        self.assertIn('lecture.pdf', result.json['plan']['material_labels'])
        self.assertIn('Pasted notes', result.json['plan']['material_labels'])

    def test_empty_materials_and_invalid_source_are_rejected(self):
        for data in ({'source':'materials'}, {'source':'unknown'}, {'source':'materials','note_ids':[999999]}):
            response = self.client.post(f'/api/exam-plans/{self.event}', json={
                'minutes':30, 'topics':['Graphs'], **data
            })
            self.assertEqual(response.status_code, 400)

    def test_optional_scope_reaches_model_and_is_saved(self):
        days = [(self.today+timedelta(days=i)).isoformat() for i in range(10)]
        response = json.dumps([{'day':d,'topic':'Graphs','activity':'Practice breadth first search'} for d in days])
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text', return_value=response) as model:
            result = self.client.post(f'/api/exam-plans/{self.event}', json={
                'minutes':30, 'topics':['Graphs'], 'source':'ai', 'scope':'Breadth first search'
            })
        self.assertEqual(result.json['plan']['scope'], 'Breadth first search')
        self.assertIn('Breadth first search', str(model.call_args))

    def test_recommendation_and_topic_free_material_plan(self):
        recommendation = self.client.get(f'/api/exam-plans/{self.event}/recommendation').json
        self.assertEqual(recommendation['days'], 10)
        self.assertGreaterEqual(recommendation['minutes'], 20)
        result = self.client.post(f'/api/exam-plans/{self.event}', json={
            'minutes':30, 'source':'materials', 'language':'pl',
            'material_text':'Graf składa się z wierzchołków i krawędzi. Drzewo jest grafem spójnym bez cykli.'
        })
        self.assertEqual(result.status_code, 200)
        plan = result.json['plan']
        self.assertEqual(len(plan['daily_content']), 10)
        day = self.today.isoformat()
        self.assertNotIn('reference', plan['daily_content'][day]['questions'][0])
        quiz = self.client.post(f'/api/exam-plans/{self.event}/quiz', json={'day':day,'action':'reveal'}).json
        self.assertIn('wierzchołków', quiz['questions'][0]['reference'])
        score = self.client.post(f'/api/exam-plans/{self.event}/quiz', json={'day':day,'answers':[True]}).json
        self.assertEqual(score['score'], 1)
        self.assertEqual(self.client.get(f'/api/exam-plans/{self.event}').json['plan']['daily_content'][day]['score'], 1)

    def test_ai_daily_quiz_and_recommendation(self):
        days = [(self.today+timedelta(days=i)).isoformat() for i in range(10)]
        response = json.dumps([{'day':d,'topic':'Graphs','focus':f'Concept {i}', 'activity':'Study',
            'quiz':[{'question':'Which is a vertex?', 'options':['A node','An edge'], 'correct':0,
                     'explanation':'A vertex is a node.'}]} for i,d in enumerate(days)])
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}):
            with patch('app.model_text', return_value='{"minutes":40}'):
                rec = self.client.post(f'/api/exam-plans/{self.event}/recommendation', json={'topics':'Graphs'}).json
                self.assertEqual((rec['minutes'],rec['mode']), (40,'ai'))
            with patch('app.model_text', return_value=response):
                plan = self.client.post(f'/api/exam-plans/{self.event}', json={'minutes':40,'topics':'Graphs'}).json['plan']
        self.assertEqual(plan['daily_content'][days[1]]['focus'], 'Concept 1')
        self.assertNotIn('correct', plan['daily_content'][days[0]]['questions'][0])
        result = self.client.post(f'/api/exam-plans/{self.event}/quiz', json={'day':days[0],'answers':[1]}).json
        self.assertEqual(result['score'], 0)
        self.assertEqual(result['correct'], [False])
