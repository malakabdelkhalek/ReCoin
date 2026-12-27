# WebP files for the site. It also prints the sky colour of each step, for SKY in frontend/src/landing/street.js
from PIL import Image
import numpy as np
for i in range(5):
    im=Image.open(f'wide{i}.png').convert('RGB'); im.save(f'../../../frontend/public/models/street/step{i}.webp',quality=84,method=6); a=np.array(im)[:4].reshape(-1,3).mean(0); print(i,'#%02x%02x%02x'%tuple(int(round(v)) for v in a))
for i in range(3): Image.open(f'truck{i}.png').crop((690,690,1300,990)).save(f'../../../frontend/public/models/street/truck{i}.webp',quality=86,method=6)
O = '../../../frontend/public/models/street/'
for i, n in enumerate(('plastic', 'aluminium', 'glass', 'cardboard', 'textile', 'oil', 'electronics')): Image.open(f'calc{i}.png').convert('RGB').save(O + n + '.webp', quality=82, method=6)
Image.open('beach4.png').convert('RGB').save(O + 'beach.webp', quality=82, method=6)
for i, n in enumerate(('citizen', 'collector', 'business', 'factory')): Image.open(f'r{i}4.png').convert('RGB').save(O + n + '.webp', quality=82, method=6)
for n in ('login', 'register', 'yard', 'strip-cafe', 'strip-truck', 'strip-depot'): Image.open(n + '4.png').convert('RGB').save(O + n + '.webp', quality=83, method=6)
