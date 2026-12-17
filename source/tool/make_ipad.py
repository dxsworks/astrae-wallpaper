"""iPad landscape wallpaper (2732x2048). Usage:
python3 make_ipad.py <art_up4.png> <art_original> <poster_ref.jpg> <poster_up4.png> <poster_phone.png> <out.png>
"""
import sys
from wallpaper_tools import *

art_up4, art_orig, ref_poster, poster_up4, poster_phone, out_path = sys.argv[1:7]
CW, CH = 2732, 2048
CROPX, CROPW = 131, 1973            # 4:3 crop of the 2104x1480 artwork (move CROPX to shift the art)

# 1) artwork: AI upscale (85%) + Lanczos (15%)
up = Image.open(art_up4); f = up.width // Image.open(art_orig).width
ai = up.crop((CROPX * f, 0, (CROPX + CROPW) * f, up.height)).resize((CW, CH), Image.LANCZOS)
lz = Image.open(art_orig).convert('RGB').crop((CROPX, 0, CROPX + CROPW, 1480)).resize((CW, CH), Image.LANCZOS)
c = np.asarray(ai.convert('RGB')).astype(np.float32) * 0.85 + np.asarray(lz).astype(np.float32) * 0.15

# 2) text from the clean reference poster
ref = load(ref_poster)
title = clean_specks(extract_text(ref, (215, 875, 1290, 1205), 45), 60)
sub = clean_specks(extract_text(ref, (918, 1208, 1282, 1266), 25), 6)
right = clean_specks(extract_text(ref, (1340, 70, 1430, 900), 25), 15)
left = clean_specks(extract_text(ref, (80, 1345, 240, 1795), 25), 15, keep_boxes=[(120, 1515, 152, 1548)])

# 3) license line from our own (upscaled) poster
ph = Image.open(poster_phone)
ours = blend_upscaled(poster_up4, poster_phone, (ph.width * 2, ph.height * 2))
lic = clean_specks(extract_text(ours, (565, 3185, 1325, 3235), 15, 45, pad=10), 2, drop_boxes=[(0, 0, 580, 3196)])

# 4) layout
tb, sb = bbox(title), bbox(sub)
bcx = (min(tb[0], sb[0]) + max(tb[2], sb[2])) / 2
c = place(c, title, 0.95, (bcx, tb[1]), (CW / 2, 55))
c = place(c, sub, 0.95, (bcx, tb[1]), (CW / 2, 55))
c = place(c, right, 0.85, (1430, 70), (CW - 30, 40), shadow=0.4)
c = place(c, left, 0.85, (80, 1795), (30, CH - 120), shadow=0.4)
lb = bbox(lic)
c = place(c, lic, 0.76, ((lb[0] + lb[2]) / 2, lb[3]), (CW / 2, CH - 45), shadow=0.35)

save(c, out_path)
preview(c, out_path.rsplit('.', 1)[0] + '_preview.png')
print('saved', out_path)
