import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app


class PersonalizedStudyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY':'','GEMINI_API_KEY':''})
        self.env.start()
        self.client = create_app(Path(self.temp.name)/'study.sqlite').test_client()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def set_interests(self):
        student = self.client.get('/api/state').json['student']
        payload = {k:student[k] for k in ('first_name','last_name','email','bio')}
        payload.update(first_name='Ada',last_name='Nowak',studies=student['studies'],active_index=0,interests='Rysowanie, muzyka')
        self.assertEqual(self.client.post('/api/student',json=payload).status_code,200)

    def test_interests_generate_distinct_and_save(self):
        self.set_interests()
        first = self.client.post('/api/study-ideas',json={'language':'pl'}).json
        self.assertEqual(first['interests'],['Rysowanie','muzyka'])
        self.assertTrue(first['ideas'])
        ident = first['ideas'][0]['id']
        self.client.post(f'/api/study-ideas/{ident}',json={'saved':True})
        second = self.client.post('/api/study-ideas',json={'language':'pl'}).json
        self.assertFalse({x['topic'] for x in first['ideas']} & {x['topic'] for x in second['ideas']})
        self.assertEqual(second['saved'][0]['id'],ident)
        self.assertEqual(self.client.get('/api/state').json['student']['interests'],'Rysowanie, muzyka')

    def test_ai_suggestions_and_flashcards(self):
        self.set_interests()
        ideas = [{'topic':'Cieniowanie brył','interest':'Rysowanie','description':'Praca ze światłem.'}]
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text',return_value=json.dumps(ideas)):
            result = self.client.post('/api/study-ideas',json={'language':'pl'}).json
        self.assertEqual(result['ideas'][0]['mode'],'ai')
        cards = [{'question':'Jak działa światłocień?','answer':'Oddaje różnice jasności.'}]
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text',return_value=json.dumps(cards)):
            draft = self.client.post('/api/decks/preview',json={'topic':'Światłocień','language':'pl'}).json
        self.assertEqual(draft['mode'],'ai')
        self.assertEqual(draft['cards'],cards)

    def test_topic_review_and_mission_ai(self):
        deck = self.client.post('/api/decks/save',json={'topic':'Art','difficulty':'Basic',
            'cards':[{'question':'What is shading?','answer':'Depicting light and shadow.'}]}).json
        topic = self.client.get('/api/reviews/topic?topic=Art').json['cards']
        self.assertEqual(topic[0]['deck_id'],deck['id'])
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text',return_value='["How do artists shade?"]'):
            mission = self.client.post('/api/companion/missions',json={'kind':'boss','deck_id':deck['id']}).json
        self.assertEqual(mission['mode'],'ai')
        self.assertEqual(mission['questions'][0]['question'],'How do artists shade?')

    def test_major_suggestions_and_topic_filtered_memory(self):
        suggestions = self.client.post('/api/study-ideas',json={'language':'pl'}).json
        self.assertTrue(suggestions['major'])
        self.assertTrue(all(i['category'] == 'major' for i in suggestions['ideas']))
        deck = self.client.post('/api/decks/save',json={'topic':'Art practice','difficulty':'Basic',
            'cards':[{'question':'What is a shadow?','answer':'An area receiving less light.'}]}).json
        self.client.post(f"/api/reviews/{deck['id']}/0",json={'rating':'good'})
        mission = self.client.post('/api/companion/missions',json={
            'kind':'memory','topic':'Art practice','practice_all':True})
        self.assertEqual(mission.status_code,200)
        self.assertEqual(mission.json['questions'][0]['topic'],'Art practice')

    def test_polish_content_translation_is_cached(self):
        response = self.client.post('/api/localize',json={'texts':['What is a stack?','Social scholarship application']}).json
        self.assertEqual(response['items'][0]['text'],'Czym jest stos?')
        self.assertTrue(response['items'][1]['translated'])
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test'}), patch('app.model_text',
                return_value='[{"id":0,"text":"Przykładowy termin"}]') as model:
            result = self.client.post('/api/localize',json={'texts':['Example deadline']}).json
            self.assertEqual(result['items'][0]['text'],'Przykładowy termin')
            self.client.post('/api/localize',json={'texts':['Example deadline']})
            self.assertEqual(model.call_count,1)


if __name__ == '__main__':
    unittest.main()
