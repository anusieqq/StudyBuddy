import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app


class CompanionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.client = create_app(Path(self.temp.name) / 'companion.sqlite').test_client()
        self.deck = self.client.get('/api/state').json['decks'][0]['id']
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY':'', 'GEMINI_API_KEY':''})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def start(self, kind):
        return self.client.post('/api/companion/missions', json={'kind':kind,'deck_id':self.deck})

    def test_memory_schedules_reviews_and_unlocks_journal(self):
        mission = self.start('memory').json
        token = mission['token']
        for index in range(mission['total']):
            path = f'/api/companion/missions/{token}'
            reference = self.client.post(path + '/reveal').json['reference']
            self.assertTrue(reference)
            result = self.client.post(path + '/answer', json={'index':index,'remembered':True})
            self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json['finished'])
        self.assertEqual(result.json['score'], 1)
        self.assertEqual(self.client.post(path + '/answer', json={'index':0,'remembered':True}).status_code, 409)
        journal = self.client.get('/api/companion').json
        self.assertTrue(journal['milestones'][0]['earned'])
        self.assertEqual(journal['entries'][0]['kind'], 'memory')
        self.assertEqual(self.client.get('/api/reviews/due').json['total'], 0)
        self.assertEqual(self.start('memory').status_code, 400)

    def test_teach_offline_feedback_and_mistake(self):
        mission = self.start('teach').json
        path = f"/api/companion/missions/{mission['token']}"
        self.assertEqual(self.client.post(path + '/reveal').status_code, 400)
        result = self.client.post(path + '/answer', json={'index':0,'explanation':'I do not know.'}).json
        self.assertTrue(result['retry'])
        self.assertTrue(result['missing_concepts'])
        self.assertEqual(result['feedback_mode'], 'offline')
        result = self.client.post(path + '/answer', json={'index':0,'reveal':True}).json
        self.assertTrue(result['finished'])
        self.assertFalse(result['correct'])
        self.assertTrue(self.client.get('/api/state').json['mistakes'])

    def test_teach_uses_model_when_available(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY':'example'}), patch('app.model_text', return_value=json.dumps({'correct':True,'missing_concepts':[],'feedback':'Well explained.'})):
            mission = self.start('teach').json
            result = self.client.post(f"/api/companion/missions/{mission['token']}/answer", json={'index':0,'explanation':'My explanation'}).json
        self.assertTrue(result['correct'])
        self.assertEqual(result['feedback'], 'Well explained.')

    def test_boss_requires_begin_and_enforces_time(self):
        mission = self.start('boss').json
        path = f"/api/companion/missions/{mission['token']}"
        self.assertEqual(self.client.post(path + '/answer', json={'index':0,'answer':'x'}).status_code, 409)
        self.assertEqual(self.client.post(path + '/begin', json={'index':0}).status_code, 200)
        with patch('companion.time') as clock:
            clock.time.return_value = time.time() + 60
            result = self.client.post(path + '/answer', json={'index':0,'answer':mission['questions'][0]['options'][0]})
        self.assertFalse(result.json['correct'])
        self.assertEqual(self.client.post(path + '/begin', json={'index':0}).status_code, 409)

    def test_invalid_missions(self):
        self.assertEqual(self.start('unknown').status_code, 400)
        self.assertEqual(self.client.post('/api/companion/missions', json={'kind':'boss'}).status_code, 400)
