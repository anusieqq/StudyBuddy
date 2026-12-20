"""Reproducible offline retrieval and flashcard diagnostics on fictional material."""
import json
import os
import re
import tempfile
import sys
from pathlib import Path
from unittest.mock import patch

import pymupdf

from app import create_app
import io


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    cases = json.loads((Path(__file__).parent/'tests/fixtures/search_cases.json').read_text(encoding='utf8'))
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'OPENAI_API_KEY':'','GEMINI_API_KEY':''}):
        client = create_app(Path(folder)/'evaluation.sqlite').test_client()
        hits = 0
        for case in cases:
            result = client.post('/api/chat',json={'question':case['question']}).json
            actual = result['sources'][0]['url'] if result['sources'] else None
            passed = actual == case['source']
            hits += passed
            print(('PASS' if passed else 'MISS'),case['question'],actual)
        print(f'Retrieval top-1 / abstention: {hits}/{len(cases)}')
        samples = {
            'biology':'Photosynthesis uses light energy to produce glucose. Chlorophyll absorbs light in plant cells. Oxygen is released during photosynthesis.',
            'databases':'A primary key uniquely identifies a database row. A foreign key references a key in another table. Normalization reduces redundant data.',
            'polish':'Fotosynteza wykorzystuje energię światła do produkcji glukozy. Chlorofil pochłania światło w komórkach roślinnych.',
        }
        for topic, material in samples.items():
            draft = client.post('/api/decks/preview',json={'topic':topic,'text':material,'difficulty':'Intermediate'}).json
            cards = draft.get('cards',[])
            source_words = set(re.findall(r'[^\W\d_]+',material.lower()))
            grounded = sum(bool(set(re.findall(r'[^\W\d_]+',c['answer'].lower())) & source_words) for c in cards)
            unique = len({c['question'] for c in cards})
            print(f'{topic}: {len(cards)} cards, {unique} unique questions, {grounded} answers with source-word overlap')
        with pymupdf.open() as pdf:
            pdf.new_page().insert_text((72,72),samples['biology'])
            upload = io.BytesIO(pdf.tobytes())
        draft = client.post('/api/decks/preview',data={'file':(upload,'lecture.pdf'),'topic':'Biology'}).json
        print('PDF extraction:',len(draft.get('cards',[])),'cards')
    print('Overlap is a mechanical indicator. Review factual accuracy and teaching quality manually.')


if __name__ == '__main__':
    main()
