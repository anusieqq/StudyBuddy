import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from app import create_app


class StudyHungerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'test.sqlite'
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY':'', 'GEMINI_API_KEY':''})
        self.env.start()
        self.client = create_app(self.path).test_client()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def state(self):
        return self.client.get('/api/state').json

    def test_clicks_and_deck_creation_do_not_award_xp(self):
        initial = self.state()
        for _ in range(3):
            self.client.post('/api/pet', json={'action':'interact'})
        self.client.post('/api/decks/save', json={'topic':'Trees','cards':[{'question':'What is a tree?','answer':'A graph.'}]})
        current = self.state()
        self.assertEqual(current['pet']['xp'], initial['pet']['xp'])
        self.assertEqual(current['hunger']['segments'], 0)

    def test_reviews_count_sessions_and_duels_fill_to_three(self):
        deck = self.client.post('/api/decks/save', json={'topic':'Trees','cards':[
            {'question':'What is a tree?','answer':'A graph.'},
            {'question':'What is a node?','answer':'A vertex.'}]}).json
        initial = self.state()['pet']['xp']
        for index in range(2):
            self.client.post(f"/api/reviews/{deck['id']}/{index}", json={'rating':'good','review_session':'first'})
        self.assertEqual(self.state()['hunger']['segments'], 1)
        self.assertEqual(self.state()['pet']['xp'], initial + 10)
        for i in range(3):
            self.client.post('/api/duel', json={'topic':'Trees','score':1,'session_id':f'duel-{i}'})
        self.assertEqual(self.state()['hunger']['segments'], 3)
        self.assertEqual(self.state()['pet']['xp'], initial + 70)
        self.client.post('/api/duel', json={'topic':'Trees','score':1,'session_id':'duel-0'})
        self.assertEqual(self.state()['pet']['xp'], initial + 70)

    def test_new_day_resets_meter_without_losing_xp(self):
        self.client.post('/api/duel', json={'topic':'Trees','score':1,'session_id':'one'})
        before = self.state()
        class Tomorrow(date):
            @classmethod
            def today(cls): return date.today() + timedelta(days=1)
        with patch('study_hunger.date', Tomorrow):
            after = self.state()
        self.assertEqual(after['hunger']['segments'], 0)
        self.assertEqual(after['pet']['xp'], before['pet']['xp'])

    def test_progress_survives_restart(self):
        self.client.post('/api/duel', json={'topic':'Trees','score':1,'session_id':'one'})
        before = self.state()
        restarted = create_app(self.path).test_client().get('/api/state').json
        self.assertEqual(restarted['hunger']['segments'], 1)
        self.assertEqual(restarted['pet']['xp'], before['pet']['xp'])
