#!/usr/bin/env python3
"""Run the CATMuS-Medieval kraken model over kraken baseline segmentations.
Output work/htr/NNN.json: per line {id, baseline, boundary, text, cuts:[[x,y]...] per char}."""
import json, sys, os, glob
from PIL import Image
from kraken import rpred
from kraken.lib import models
from kraken.containers import Segmentation, BaselineLine
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M = glob.glob(os.path.expanduser('~/.local/share/htrmopo/*/catmus-medieval.mlmodel'))[0]
net = models.load_any(M)
os.makedirs(f'{root}/work/htr', exist_ok=True)
for n in sys.argv[1:]:
    seg = json.load(open(f'{root}/work/seg/{n}.json'))
    lines = [BaselineLine(id=l['id'], baseline=l['baseline'], boundary=l['boundary']) for l in seg['lines']]
    s = Segmentation(type='baselines', imagename=f'{root}/work/full/{n}.jpg', text_direction='horizontal-lr', script_detection=False, lines=lines)
    im = Image.open(f'{root}/work/full/{n}.jpg'); out = []
    for rec in rpred.rpred(net, im, s):
        out.append({'id': rec.id, 'baseline': rec.baseline, 'boundary': rec.boundary, 'text': rec.prediction,
                    'cuts': [[[int(x), int(y)] for x, y in c] for c in rec.cuts], 'conf': [round(float(c), 3) for c in rec.confidences]})
    json.dump(out, open(f'{root}/work/htr/{n}.json', 'w'), ensure_ascii=False); print(n, len(out))
