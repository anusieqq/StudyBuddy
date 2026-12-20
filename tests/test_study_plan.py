import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from app import create_app


class StudyPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.client = create_app(Path(self.temp.name) / 'plan.sqlite').test_client()

    def tearDown(self):
        self.temp.cleanup()

    def test_review_schedule_and_daily_progress(self):
        today = date(2030, 1, 1)
        class Clock(date):
            @classmethod
            def today(cls): return today
        with patch('app.date', Clock):
            card = self.client.get('/api/reviews/due').json['cards'][0]
            path = f"/api/reviews/{card['deck_id']}/{card['index']}"
            result = self.client.post(path, json={'rating':'good'}).json
            self.assertEqual(result['due'], '2030-01-02')
            self.assertTrue(self.client.post(path, json={'rating':'easy'}).json['already_reviewed'])
            self.assertEqual(self.client.get('/api/state').json['daily']['reviewed'], 1)
            today += timedelta(days=1)
            self.assertEqual(self.client.post(path, json={'rating':'good'}).json['due'], '2030-01-05')
            today += timedelta(days=3)
            self.assertEqual(self.client.post(path, json={'rating':'good'}).json['due'], '2030-01-12')
            today += timedelta(days=7)
            self.assertEqual(self.client.post(path, json={'rating':'good'}).json['due'], '2030-01-26')

    def test_calendar_check_and_invalid_rating(self):
        self.assertEqual(self.client.post('/api/reviews/1/0', json={'rating':'bad'}).status_code, 400)
        self.client.post('/api/quests/calendar')
        task = next(t for t in self.client.get('/api/state').json['daily']['tasks'] if t['id'] == 'calendar')
        self.assertEqual(task['progress'], task['goal'])

    def test_duel_mistake_returns_card_to_queue(self):
        card = self.client.get('/api/reviews/due').json['cards'][0]
        path = f"/api/reviews/{card['deck_id']}/{card['index']}"
        self.client.post(path, json={'rating':'easy'})
        self.client.post('/api/duel', json={'session_id':'test','deck_id':card['deck_id'], 'topic':card['topic'],
                                           'score':0.5,'missed':[card['question']]})
        due = self.client.get('/api/reviews/due').json['cards']
        self.assertTrue(any(c['deck_id'] == card['deck_id'] and c['index'] == card['index'] for c in due))
