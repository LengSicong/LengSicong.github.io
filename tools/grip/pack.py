"""Encode the turntable with a higher-quality resting view."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

destination = Path('../../public/images/grip')
destination.mkdir(parents=True, exist_ok=True)

def encode(i):
    src = Path(f'work/view{i:+03d}.png')
    name = destination / f'{i+24:02d}.webp'
    if src.is_file() and (not name.exists() or name.stat().st_mtime < src.stat().st_mtime):
        with Image.open(src) as raw:
            is_cover = i == -10
            picture = raw if is_cover else raw.resize((864,576),Image.Resampling.LANCZOS)
            picture.save(name, format='WEBP', method=5, quality=92 if is_cover else 82)
with ThreadPoolExecutor(max_workers=6) as pool:
    list(pool.map(encode, range(-24,25)))
print('Frames ready:', len(list(destination.glob('*.webp'))))
