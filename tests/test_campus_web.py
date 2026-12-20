import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from app import create_app


class CampusWebTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY':'', 'GEMINI_API_KEY':''})
        self.env.start()
        self.client = create_app(Path(self.temp.name) / 'test.sqlite').test_client()
        self.client.post('/api/profile', json={'university':'Example University','major':'Physics','year':2})

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def test_web_search_uses_profile_and_marks_results(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, size):
                return b'<rss><channel><item><title>Office</title><link>https://example.edu/office</link><description>Office hours</description></item></channel></rss>'
        with patch('app.urlopen', return_value=Response()) as fetch:
            result = self.client.post('/api/chat', json={'question':'When is the office open?', 'language':'en'}).json
        query = parse_qs(urlparse(fetch.call_args.args[0].full_url).query)['q'][0]
        self.assertIn('Example University', query)
        self.assertIn('Physics', query)
        self.assertEqual(result['mode'], 'web search')
        self.assertTrue(result['warning'])
        self.assertEqual(result['sources'][0]['url'], 'https://example.edu/office')

    def test_unavailable_search_offers_search_link(self):
        with patch('app.urlopen', side_effect=OSError):
            result = self.client.post('/api/chat', json={'question':'Kiedy są zapisy?', 'language':'pl'}).json
        self.assertEqual(result['mode'], 'web unavailable')
        self.assertIn('wyszukiwania', result['answer'])
        self.assertTrue(result['sources'][0]['url'].startswith('https://'))
