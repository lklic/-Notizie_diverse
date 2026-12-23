import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import wordboxes as W
from PIL import Image, ImageDraw
n = sys.argv[1]; src = sys.argv[2] if len(sys.argv) > 2 else 'htr'
g = W.load_gray(f'work/full/{n}.jpg')
lines = json.load(open(f'work/packets/{n}/lines.json')); htr = {l['id']: l for l in json.load(open(f'work/htr/{n}.json'))}
R = {}
if src != 'htr': R = {l['n']: l['text'] for l in json.load(open(f'work/readings/{src}/{n}.json'))['lines']}
im = Image.open(f'work/full/{n}.jpg'); d = ImageDraw.Draw(im)
for L in lines:
    t = R.get(L['n']) if R else htr[L['id']]['text']
    words = (t or '').split()
    bx = W.boxes_for_line(g, L, words, htr.get(L['id']))
    for i, (b, w) in enumerate(zip(bx, words)):
        d.rectangle(b, outline=[(220, 0, 0), (0, 120, 220)][i % 2], width=4); d.text((b[0], b[1] - 30), w, fill=(0, 140, 0), font_size=28)
im.crop((0, 0, im.width, im.height // 2)).resize((im.width // 2, im.height // 4)).save(sys.argv[3] if len(sys.argv) > 3 else '/tmp/claude-1000/s/857693388742/scratchpad/crops/wb.jpg')
