"""Simulate a phone photo of a statement: python3 photo.py in.pdf out.pdf <tilt degrees>"""
import sys, io, pymupdf, random
from PIL import Image, ImageFilter
src, dst, ang = sys.argv[1], sys.argv[2], float(sys.argv[3])
rng = random.Random(7)
doc = pymupdf.open(src); out = pymupdf.open()
for p in doc:
    pix = p.get_pixmap(dpi=200)
    im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    w, h = im.size
    # perspective-ish: top narrower (phone held at angle)
    d = int(w*0.03)
    im = im.transform((w, h), Image.QUAD, (-d, 0, -d*0+0, h, w, h, w+d, 0), resample=Image.BICUBIC, fillcolor=(235,230,220))
    im = im.rotate(ang, expand=True, fillcolor=(235,230,220), resample=Image.BICUBIC)
    # uneven lighting
    grad = Image.linear_gradient('L').resize(im.size).point(lambda v: 255 - v//4)
    im = Image.composite(im, Image.new('RGB', im.size, (150,145,140)), grad)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    b = io.BytesIO(); im.save(b, 'JPEG', quality=60)
    np_ = out.new_page(width=p.rect.width, height=p.rect.width * im.size[1] / im.size[0])
    np_.insert_image(np_.rect, stream=b.getvalue())
out.save(dst)
