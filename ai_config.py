"""Load the optional local AI settings without overriding process variables."""
import json
import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().with_name('.env')
AI_KEYS = ('OPENAI_BASE_URL', 'OPENAI_MODEL', 'OPENAI_API_KEY')
LOCAL_KEYS = AI_KEYS + ('GEMINI_API_KEY', 'GEMINI_MODEL')


def load_ai_settings():
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding='utf-8-sig').splitlines():
        key, separator, value = line.partition('=')
        key, value = key.strip(), value.strip()
        if not separator or key not in LOCAL_KEYS:
            continue
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                continue
        elif len(value) >= 2 and value[0] == value[-1] == "'":
            value = value[1:-1]
        if isinstance(value, str):
            os.environ.setdefault(key, value)
