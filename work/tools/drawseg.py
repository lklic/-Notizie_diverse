import json,sys
from PIL import Image,ImageDraw
n=sys.argv[1];im=Image.open(f'work/full/{n}.jpg');d=ImageDraw.Draw(im)
for i,l in enumerate(json.load(open(f'work/seg/{n}.json'))['lines']):
    d.polygon([tuple(p) for p in l['boundary']],outline=(255,0,0),width=4)
    d.line([tuple(p) for p in l['baseline']],fill=(0,0,255),width=4); d.text(tuple(l['baseline'][0]),str(i),fill=(0,150,0),font_size=60)
im.thumbnail((1400,1900));im.save(sys.argv[2])
