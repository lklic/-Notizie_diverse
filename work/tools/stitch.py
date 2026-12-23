#!/usr/bin/env python3
"""Rebuild full-resolution page images from the level-0 IIIF 512px tiles (scale 1)."""
import json, sys, os
from PIL import Image
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
out = os.path.join(root, 'work', 'full'); os.makedirs(out, exist_ok=True)
for n in sys.argv[1:] or [f"{i:03d}" for i in range(1, 70)]:
    d = os.path.join(root, 'iiif', n); info = json.load(open(os.path.join(d, 'info.json')))
    W, H = info['width'], info['height']; im = Image.new('RGB', (W, H))
    for x in range(0, W, 512):
        for y in range(0, H, 512):
            w, h = min(512, W-x), min(512, H-y)
            im.paste(Image.open(os.path.join(d, f"{x},{y},{w},{h}", f"{w},", "0", "default.jpg")), (x, y))
    im.save(os.path.join(out, f"{n}.jpg"), quality=92); print(n, W, H)
