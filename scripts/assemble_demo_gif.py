"""Assemble captured UI frames into a looping README preview."""
import json
import sys
from pathlib import Path

from PIL import Image


def main():
    folder, output = map(Path, sys.argv[1:3])
    timing = json.loads((folder / 'timing.json').read_text(encoding='utf-8'))
    files = sorted(folder.glob('*.png'))
    if not files or len(files) != len(timing):
        raise ValueError('Frame count does not match timing data.')
    with Image.open(files[0]) as first:
        palette = first.convert('RGB').quantize(colors=256)
    frames = []
    for file in files:
        with Image.open(file) as frame:
            frames.append(frame.convert('RGB').quantize(palette=palette, dither=Image.Dither.NONE))
    durations = [max(20, b - a) for a, b in zip(timing, timing[1:])] + [175]
    frames[0].save(output, save_all=True, append_images=frames[1:], duration=durations,
                   loop=0, disposal=2, optimize=False)


if __name__ == '__main__':
    main()
