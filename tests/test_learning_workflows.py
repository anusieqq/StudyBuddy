import io
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from app import create_app


class LearningWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'workflow.sqlite'
        self.client = create_app(self.path).test_client()
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY':'','GEMINI_API_KEY':''})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def test_real_pdf_to_edited_deck_to_completed_review(self):
        data = (Path(__file__).parent/'fixtures/photosynthesis-lecture.pdf').read_bytes()
        before = len(self.client.get('/api/state').json['decks'])
        draft = self.client.post('/api/decks/preview', data={
            'file':(io.BytesIO(data),'biology-lecture.pdf'),'topic':'Photosynthesis','difficulty':'Intermediate'
        }).json
        self.assertTrue(draft['cards'])
        self.assertEqual(len(self.client.get('/api/state').json['decks']), before)
        draft['cards'][0] = {'question':'What provides energy for photosynthesis?','answer':'Light provides energy.'}
        saved = self.client.post('/api/decks/save',json=draft).json
        self.assertEqual(saved['cards'][0]['answer'], 'Light provides energy.')
        for index in range(len(saved['cards'])):
            response = self.client.post(f"/api/reviews/{saved['id']}/{index}",json={'rating':'good'})
            self.assertEqual(response.status_code, 200)
        due = self.client.get('/api/reviews/due').json['cards']
        self.assertFalse(any(c['deck_id'] == saved['id'] for c in due))
        report = self.client.get('/api/insights').json
        self.assertGreaterEqual(report['reviews'], len(saved['cards']))

    def test_tutor_hint_retry_and_next_day_memory(self):
        deck = self.client.post('/api/decks/save', json={'topic':'Biology','difficulty':'Basic',
            'cards':[{'question':'Explain photosynthesis','answer':'Photosynthesis uses light energy to produce glucose.'}]}).json
        mission = self.client.post('/api/companion/missions',json={'kind':'teach','deck_id':deck['id'],'card_index':0}).json
        url = '/api/companion/missions/' + mission['token'] + '/answer'
        hint = self.client.post(url,json={'index':0,'explanation':'Plants make glucose.'}).json
        self.assertTrue(hint['retry'])
        self.assertIn('light',hint['missing_concepts'])
        self.assertNotIn('reference',hint)
        result = self.client.post(url,json={'index':0,'explanation':'Photosynthesis uses light energy to produce glucose.'}).json
        self.assertTrue(result['finished'])
        with closing(sqlite3.connect(self.path)) as db:
            due = db.execute('SELECT DISTINCT due FROM tutor_difficulties WHERE deck_id=?',(deck['id'],)).fetchall()
            self.assertEqual(due, [((date.today()+timedelta(days=1)).isoformat(),)])

    def test_calendar_round_trip_and_shared_deck(self):
        calendar = 'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nDTSTART;VALUE=DATE:20301212\r\nSUMMARY:Lab\\, session\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n'
        def upload():
            return self.client.post('/api/calendar/import', data={'calendar':(io.BytesIO(calendar.encode()),'test.ics')}).json
        self.assertEqual(upload()['imported'], 1)
        self.assertEqual(upload()['skipped'], 1)
        exported = self.client.get('/api/calendar/export.ics').data.decode()
        self.assertIn('SUMMARY:Lab\\, session',exported)
        deck = self.client.post('/api/decks/save',json={'topic':'Biology','difficulty':'Basic','cards':[{'question':'Q?','answer':'A.'}]}).json
        self.client.post(f"/api/decks/{deck['id']}/rating",json={'rating':4})
        shared = self.client.get(f"/api/decks/{deck['id']}/export").data
        imported = self.client.post('/api/decks/import',data={'deck':(io.BytesIO(shared),'deck.json')}).json
        reopened = self.client.get(f"/api/decks/{imported['id']}").json
        self.assertEqual(reopened['shared_rating'],4)
        self.assertEqual(reopened['cards'],deck['cards'])
        self.assertEqual(self.client.post(f"/api/decks/{deck['id']}/group-practice",json={'scores':[1,0]}).status_code,200)
        self.assertEqual(self.client.post(f"/api/decks/{deck['id']}/group-practice",json={'scores':[2,2]}).status_code,400)

    def test_edit_preserves_unchanged_review_history(self):
        deck = self.client.post('/api/decks/save',json={'topic':'Biology','difficulty':'Basic',
            'cards':[{'question':'Q1','answer':'A1'},{'question':'Q2','answer':'A2'}]}).json
        self.client.post(f"/api/reviews/{deck['id']}/0",json={'rating':'good'})
        edited = self.client.post(f"/api/decks/{deck['id']}/edit",json={'topic':'Biology','difficulty':'Basic',
            'cards':[{'question':'Q2','answer':'Changed'},{'question':'Q1','answer':'A1'}]})
        self.assertEqual(edited.status_code,200)
        due = self.client.get('/api/reviews/due').json['cards']
        self.assertFalse(any(c['deck_id']==deck['id'] and c['index']==1 for c in due))
        self.assertTrue(any(c['deck_id']==deck['id'] and c['index']==0 for c in due))

    def test_bilingual_search_fixture(self):
        cases = json.loads((Path(__file__).parent/'fixtures/search_cases.json').read_text(encoding='utf8'))
        for case in cases:
            with self.subTest(question=case['question']):
                result = self.client.post('/api/chat',json={'question':case['question']}).json
                self.assertEqual(result['sources'][0]['url'] if result['sources'] else None,case['source'])
