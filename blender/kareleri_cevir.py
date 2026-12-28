"""Render edilen PNG karelerini uygulamanın kullandığı WebP dosyalarına çevirir.
Kullanım: pip install pillow numpy && python3 kareleri_cevir.py"""
import glob, os
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
src, dst = os.path.join(here, 'kareler'), os.path.join(here, '..', 'uygulama', 'frames')
os.makedirs(dst, exist_ok=True)
ramp = np.ones(640)
ramp[-7:] = np.linspace(.9, 0, 7)  # patiler alt kenara değiyorsa kenarı yumuşat
n = 0
for f in sorted(glob.glob(os.path.join(src, '*_[0-9][0-9][0-9].png'))):
    a = np.array(Image.open(f).convert('RGBA'))
    if a[-1, :, 3].max() > 10:
        a[..., 3] = (a[..., 3] * ramp[:, None]).astype('uint8')
    Image.fromarray(a).save(os.path.join(dst, os.path.basename(f)[:-4] + '.webp'), quality=90)
    n += 1
print(n, 'kare çevrildi')
