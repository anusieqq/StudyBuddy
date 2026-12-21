"""Add a readable progress legend to recorded Cosmo hunger states."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    folder, output = map(Path, sys.argv[1:3])
    times = json.loads((folder / 'timing.json').read_text(encoding='utf-8'))
    levels = json.loads((folder / 'levels.json').read_text(encoding='utf-8'))
    files = sorted(folder.glob('*.png'))
    if not files or len(files) != len(times) or len(files) != len(levels):
        raise ValueError('Incomplete recording.')
    names = ['0 / 3  ·  A little sad', '1 / 3  ·  Happy you studied',
             '2 / 3  ·  Excited', '3 / 3  ·  Delighted']
    font = ImageFont.load_default(size=17)
    frames = []
    for file, level in zip(files, levels):
        with Image.open(file) as image:
            width, height = image.size
            frame = Image.new('RGB', (width, height + 52), '#eee5cc')
            frame.paste(image.convert('RGB'), (0, 0))
        draw = ImageDraw.Draw(frame)
        draw.text((12, height + 7), names[level], font=font, fill='#303c30')
        gap, left = 5, 12
        segment = (width - 24 - 2 * gap) // 3
        for i in range(3):
            x = left + i * (segment + gap)
            draw.rounded_rectangle((x, height + 32, x + segment, height + 42), radius=3,
                                   fill='#78a875' if i < level else '#c6b999', outline='#69785f')
        frames.append(frame)
    palette = frames[0].quantize(colors=256)
    indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    durations = [max(20, b - a) for a, b in zip(times, times[1:])] + [200]
    indexed[0].save(output, save_all=True, append_images=indexed[1:], duration=durations,
                    loop=0, disposal=2, optimize=False)


if __name__ == '__main__':
    main()
