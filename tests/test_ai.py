import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import ai_config
from app import create_app, model_text


class AIConnectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY': ''})
        self.env.start()
        self.client = create_app(Path(self.temp.name) / 'test.sqlite').test_client()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def test_unconfigured(self):
        self.assertFalse(self.client.get('/api/ai/status').json['configured'])
        self.assertEqual(self.client.post('/api/ai/test').status_code, 400)

    def test_connection(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key'}):
            with patch('app.model_text', return_value='OK'):
                self.assertTrue(self.client.post('/api/ai/test').json['ok'])
            with patch('app.model_text', side_effect=OSError):
                self.assertEqual(self.client.post('/api/ai/test').status_code, 502)
            self.assertNotIn('test-key', self.client.get('/api/ai/status').get_data(as_text=True))

    def test_local_settings_respect_environment(self):
        env_file = Path(self.temp.name) / '.env'
        env_file.write_text('OPENAI_MODEL="example-model"\nOPENAI_API_KEY="local-key"\n', encoding='utf-8')
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'process-key'}, clear=True):
            with patch.object(ai_config, 'ENV_FILE', env_file):
                ai_config.load_ai_settings()
            self.assertEqual(os.environ['OPENAI_MODEL'], 'example-model')
            self.assertEqual(os.environ['OPENAI_API_KEY'], 'process-key')

    def test_provider_errors_are_reported(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key'}):
            failure = HTTPError('https://example.com', 403, 'Forbidden', {}, None)
            with patch('app.model_text', side_effect=failure):
                response = self.client.post('/api/ai/test')
                self.assertEqual(response.status_code, 502)
                self.assertEqual(response.json['error'], 'AI provider returned HTTP 403.')
            with patch('app.model_text', side_effect=URLError('unavailable')):
                self.assertEqual(self.client.post('/api/ai/test').json['error'], 'Could not connect to the AI provider.')

    def test_ollama_selection_without_key(self):
        response = self.client.post('/api/ai/provider', json={'provider': 'ollama', 'model': 'qwen3:4b'})
        self.assertEqual(response.status_code, 200)
        status = self.client.get('/api/ai/status').json
        self.assertTrue(status['configured'])
        self.assertEqual(status['provider'], 'ollama')
        with patch('app.model_text', return_value='OK') as generate:
            self.assertTrue(self.client.post('/api/ai/test').json['ok'])
            self.assertEqual(generate.call_args.kwargs, {'provider': 'ollama', 'model': 'qwen3:4b'})
        self.assertTrue(self.client.get('/api/career').json['ai_available'])
        self.assertEqual(self.client.post('/api/ai/provider', json={'provider': 'unknown', 'model': 'x'}).status_code, 400)

    def test_ollama_request(self):
        from io import BytesIO
        with patch('app.urlopen', return_value=BytesIO(b'{"choices":[{"message":{"content":"OK"}}]}')) as send:
            self.assertEqual(model_text([{'role': 'user', 'content': 'Hi'}], 'ollama', 'qwen3:4b'), 'OK')
        req = send.call_args.args[0]
        self.assertTrue(req.full_url.endswith('/chat/completions'))
        self.assertIsNone(req.get_header('Authorization'))

    def test_gemini_selection_and_request(self):
        from io import BytesIO
        self.client.post('/api/ai/provider', json={'provider': 'gemini', 'model': 'qwen3:4b'})
        with patch.dict(os.environ, {'GEMINI_API_KEY': ''}):
            self.assertFalse(self.client.get('/api/ai/status').json['configured'])
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'}):
            self.assertTrue(self.client.get('/api/ai/status').json['configured'])
            with patch('app.urlopen', return_value=BytesIO(b'{"choices":[{"message":{"content":"OK"}}]}')) as send:
                self.assertTrue(self.client.post('/api/ai/test').json['ok'])
            self.assertEqual(send.call_args.args[0].full_url, 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions')
