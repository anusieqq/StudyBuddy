import tempfile
import unittest
from pathlib import Path

from app import create_app


class WorldProgressTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.client = create_app(Path(self.temp.name) / 'world.sqlite').test_client()

    def tearDown(self):
        self.temp.cleanup()

    def test_world_chests_follow_practice_and_are_claimed_once(self):
        deck = self.client.post('/api/decks/save', json={
            'topic':'Botany', 'cards':[{'question':'Q1','answer':'A1'}, {'question':'Q2','answer':'A2'}]
        }).json
        claim = {'topic':'Botany','threshold':1}
        self.assertEqual(self.client.post('/api/learning-worlds/claim',json=claim).status_code,400)
        self.client.post(f"/api/reviews/{deck['id']}/0",json={'rating':'good'})
        worlds = self.client.get('/api/learning-worlds').json['worlds']
        world = next(w for w in worlds if w['topic'] == 'Botany')
        self.assertEqual(world['practiced'],1)
        self.assertEqual(self.client.post('/api/learning-worlds/claim',json=claim).json['earned'],5)
        self.assertEqual(self.client.post('/api/learning-worlds/claim',json=claim).json['earned'],0)
        self.client.post(f"/api/reviews/{deck['id']}/0",json={'rating':'again','practice':True})
        world = next(w for w in self.client.get('/api/learning-worlds').json['worlds'] if w['topic'] == 'Botany')
        self.assertTrue(world['rewards'][0]['claimed'])

    def test_focus_summary_compares_completed_sessions(self):
        first = self.client.post('/api/focus-sessions',json={'id':'one','recalled':1,'total':2}).json
        self.assertIsNone(first['previous'])
        second = self.client.post('/api/focus-sessions',json={'id':'two','recalled':3,'total':3}).json
        self.assertEqual(second['previous'],{'recalled':1,'total':2})
        self.assertEqual(self.client.post('/api/focus-sessions',json={'id':'bad','recalled':4,'total':3}).status_code,400)

    def test_saved_draft_keeps_generation_label(self):
        deck = self.client.post('/api/decks/save',json={
            'topic':'Label test','mode':'ai','cards':[{'question':'Q','answer':'A'}]}).json
        card = next(c for c in self.client.get('/api/reviews/due').json['cards'] if c['deck_id'] == deck['id'])
        self.assertEqual(card['generation_mode'],'ai')
