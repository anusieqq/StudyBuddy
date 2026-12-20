"""Configure the Groq free tier locally. Run this from your terminal."""
import getpass
import json

from ai_config import AI_KEYS, ENV_FILE


def main():
    print('Create a Groq API key at https://console.groq.com/keys')
    print('Use the Free plan. The key will be stored in your local .env file.')
    key = getpass.getpass('Groq API key (hidden): ').strip()
    if not key:
        print('No key entered. Nothing was changed.')
        return
    values = dict(zip(AI_KEYS, ('https://api.groq.com/openai/v1', 'openai/gpt-oss-120b', key)))
    existing = ENV_FILE.read_text(encoding='utf-8-sig').splitlines() if ENV_FILE.exists() else []
    kept = [line for line in existing if line.partition('=')[0].strip() not in AI_KEYS]
    kept.extend(f'{name}={json.dumps(value)}' for name, value in values.items())
    ENV_FILE.write_text('\n'.join(kept) + '\n', encoding='utf-8')
    print('Saved locally. Restart StudyBuddy with python app.py.')
    print('Then open Student profile → AI connection → Test connection.')


if __name__ == '__main__':
    main()
