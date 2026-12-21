"""Model provider adapters and AI workspace settings."""
import json
import os
import re
from urllib.request import Request
from urllib.error import HTTPError, URLError

from flask import jsonify, request


def call_model(messages, provider, model, urlopen):
    local = provider == 'ollama'
    payload = {"model": model or os.getenv("OPENAI_MODEL", "gpt-4o-mini"), "messages": messages, "temperature": 0}
    headers = {'Content-Type': 'application/json'}
    if provider == 'gemini':
        base = 'https://generativelanguage.googleapis.com/v1beta/openai'
        payload['model'] = os.getenv('GEMINI_MODEL', 'gemini-3.5-flash-lite')
        payload.pop('temperature')
        headers['Authorization'] = 'Bearer ' + os.environ['GEMINI_API_KEY']
    elif local:
        base = os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434/v1')
    else:
        base = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')
        headers['Authorization'] = 'Bearer ' + os.environ['OPENAI_API_KEY']
    req = Request(base.rstrip('/') + '/chat/completions', data=json.dumps(payload).encode(), headers=headers)
    with urlopen(req, timeout=180 if local else 45 if provider == 'gemini' else 25) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def register_ai(app, db, rows, model_text):
    def ai_settings():
        return rows('SELECT provider, model FROM ai_preferences WHERE id=1')[0]

    def ai_available():
        provider = ai_settings()['provider']
        if provider == 'ollama':
            return True
        return bool(os.getenv('GEMINI_API_KEY' if provider == 'gemini' else 'OPENAI_API_KEY'))

    def generate_text(messages):
        settings = ai_settings()
        if settings['provider'] == 'ollama':
            return model_text(messages, provider='ollama', model=settings['model'])
        if settings['provider'] == 'gemini':
            return model_text(messages, provider='gemini')
        return model_text(messages)

    @app.get('/api/ai/status')
    def ai_status():
        settings = ai_settings()
        model = (settings['model'] if settings['provider'] == 'ollama' else
                 os.getenv('GEMINI_MODEL', 'gemini-3.5-flash-lite') if settings['provider'] == 'gemini' else
                 os.getenv('OPENAI_MODEL', 'gpt-4o-mini'))
        return jsonify(configured=ai_available(), provider=settings['provider'], ollama_model=settings['model'], model=model)

    @app.post('/api/ai/provider')
    def ai_provider():
        data = request.get_json(silent=True) or {}
        provider, model = data.get('provider'), str(data.get('model', '')).strip()
        if provider not in ('api', 'ollama', 'gemini') or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}', model):
            return jsonify(error='Choose a provider and a valid model name.'), 400
        db().execute('UPDATE ai_preferences SET provider=?, model=? WHERE id=1', (provider, model))
        db().commit()
        return jsonify(ok=True)

    @app.post('/api/ai/test')
    def ai_test():
        if not ai_available():
            if ai_settings()['provider'] == 'gemini':
                return jsonify(error='Run python configure_gemini.py and restart StudyBuddy.'), 400
            return jsonify(error='AI is not configured. Run python configure_ai.py and restart StudyBuddy.'), 400
        try:
            reply = generate_text([{'role': 'user', 'content': 'Reply with OK.'}])
            if not isinstance(reply, str) or not reply.strip():
                raise ValueError('Empty response')
        except HTTPError as exc:
            code = exc.code
            exc.close()
            if ai_settings()['provider'] == 'ollama' and code == 404:
                return jsonify(error='Ollama model or endpoint not found. Check the installed model name.'), 502
            return jsonify(error=f'AI provider returned HTTP {code}.'), 502
        except URLError:
            if ai_settings()['provider'] == 'ollama':
                return jsonify(error='Could not connect to Ollama. Start Ollama and try again.'), 502
            return jsonify(error='Could not connect to the AI provider.'), 502
        except (OSError, KeyError, ValueError, IndexError, TypeError):
            return jsonify(error='Could not reach the AI model. Check the key, model and provider limits.'), 502
        return jsonify(ok=True)

    return ai_available, generate_text
