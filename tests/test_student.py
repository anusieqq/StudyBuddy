import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from app import create_app


class StudentProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY': ''})
        self.env.start()
        self.path = Path(self.temp.name) / 'student.sqlite'
        self.client = create_app(self.path).test_client()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def test_multiple_programmes_and_active_campus(self):
        initial = self.client.get('/api/state').json['student']
        first = initial['studies'][0]
        payload = {'first_name':'Ada', 'last_name':'Nowak', 'email':'ada@example.edu', 'bio':'Student',
                   'studies':[first, {'university':'Second University', 'major':'Physics', 'degree':'Master',
                                      'specialty':'Optics', 'year':1, 'subjects':'Waves'}], 'active_index':1}
        self.assertEqual(self.client.post('/api/student', json=payload).status_code, 200)
        state = self.client.get('/api/state').json
        self.assertEqual(state['profile']['university'], 'Second University')
        self.assertEqual(len(state['student']['studies']), 2)
        self.assertEqual(state['sources'], [])
        self.client.post('/api/student/active', json={'id':first['id']})
        state = self.client.get('/api/state').json
        self.assertEqual(state['student']['first_name'], 'Ada')
        self.assertEqual(len(state['sources']), 3)
        self.assertEqual(create_app(self.path).test_client().get('/api/state').json['student']['last_name'], 'Nowak')

    def test_photo_and_validation(self):
        self.assertEqual(self.client.post('/api/student', json={}).status_code, 400)
        image = io.BytesIO()
        Image.new('RGB', (40, 60), 'blue').save(image, 'PNG')
        image.seek(0)
        self.assertEqual(self.client.post('/api/student/photo', data={'photo':(image, 'photo.png')}).status_code, 200)
        self.assertEqual(self.client.get('/api/student/photo').status_code, 200)
        self.assertTrue(self.client.get('/api/state').json['student']['has_photo'])
        self.client.delete('/api/student/photo')
        self.assertEqual(self.client.get('/api/student/photo').status_code, 404)
