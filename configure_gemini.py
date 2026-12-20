"""Save a Gemini API key to the local StudyBuddy configuration."""
import getpass
import json

from ai_config import ENV_FILE


def main():
    print('Create a Gemini API key at https://aistudio.google.com/apikey')
    key = getpass.getpass('Gemini API key (hidden): ').strip()
    if not key:
        print('No key entered. Nothing was changed.')
        return
    lines = ENV_FILE.read_text(encoding='utf-8-sig').splitlines() if ENV_FILE.exists() else []
    lines = [line for line in lines if line.partition('=')[0].strip() != 'GEMINI_API_KEY']
    lines.append('GEMINI_API_KEY=' + json.dumps(key))
    ENV_FILE.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('Saved locally. Restart StudyBuddy and select Gemini in AI connection settings.')


if __name__ == '__main__':
    main()
