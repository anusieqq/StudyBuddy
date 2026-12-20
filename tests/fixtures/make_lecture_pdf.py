"""Rebuild the original, fictional lecture PDF used by workflow tests."""
from pathlib import Path

import pymupdf

pages = [
    ('Photosynthesis · lecture 01', [
        'Photosynthesis uses light energy to produce glucose.',
        'Chlorophyll absorbs light in the chloroplasts of plant cells.',
        'The light-dependent reactions produce ATP and NADPH.',
        'Water is split during the light-dependent reactions, releasing oxygen.',
    ]),
    ('The Calvin cycle', [
        'The Calvin cycle uses ATP and NADPH to fix carbon dioxide.',
        'Carbon fixation incorporates carbon dioxide into organic molecules.',
        'The cycle takes place in the stroma of the chloroplast.',
    ]),
]

with pymupdf.open() as pdf:
    for title, paragraphs in pages:
        page = pdf.new_page()
        page.insert_text((72,72),title,fontsize=18)
        for i, paragraph in enumerate(paragraphs):
            page.insert_textbox(pymupdf.Rect(72,110+i*65,520,165+i*65),paragraph,fontsize=12)
    pdf.save(Path(__file__).with_name('photosynthesis-lecture.pdf'))
