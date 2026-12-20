import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from app import create_app


class OrganizerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'organizer.sqlite'
        self.client = create_app(self.path).test_client()

    def tearDown(self):
        self.temp.cleanup()

    def test_task_lifecycle_and_daily_plan(self):
        today = date.today().isoformat()
        response = self.client.post('/api/organizer/todos', json={
            'title': 'Read lecture', 'detail': 'Chapter 2', 'due': today, 'priority': 'high'
        })
        task_id = response.json['id']
        self.assertIn(task_id, [t['id'] for t in self.client.get('/api/state').json['daily']['todos']])
        self.client.post(f'/api/organizer/todos/{task_id}', json={
            'title': 'Read lecture', 'due': today, 'priority': 'high', 'done': True
        })
        self.assertNotIn(task_id, [t['id'] for t in self.client.get('/api/state').json['daily']['todos']])
        self.assertEqual(self.client.delete(f'/api/organizer/todos/{task_id}').status_code, 200)
        self.assertEqual(self.client.post(f'/api/organizer/todos/{task_id}', json={'title': 'x'}).status_code, 404)

    def test_future_tasks_and_validation(self):
        future = (date.today() + timedelta(days=2)).isoformat()
        self.client.post('/api/organizer/todos', json={'title': 'Essay', 'due': future})
        self.assertFalse(any(t['title'] == 'Essay' for t in self.client.get('/api/state').json['daily']['todos']))
        for data in ({'title': ''}, {'title': 'x', 'due': '2026-02-31'}, {'title': 'x', 'priority': 'urgent'}):
            self.assertEqual(self.client.post('/api/organizer/todos', json=data).status_code, 400)

    def test_notes_persist_and_can_be_edited_and_deleted(self):
        note_id = self.client.post('/api/organizer/notes', json={
            'title': 'Lecture 1', 'subject': 'Math', 'body': 'Limits', 'pinned': True
        }).json['id']
        reopened = create_app(self.path).test_client()
        note = reopened.get('/api/organizer').json['notes'][0]
        self.assertEqual((note['body'], note['pinned']), ('Limits', 1))
        reopened.post(f'/api/organizer/notes/{note_id}', json={'title': 'Lecture 2', 'body': 'Derivatives'})
        self.assertEqual(reopened.get('/api/organizer').json['notes'][0]['title'], 'Lecture 2')
        self.assertEqual(reopened.delete(f'/api/organizer/notes/{note_id}').status_code, 200)
        self.assertEqual(reopened.post('/api/organizer/notes', json={'title': ''}).status_code, 400)
