"""Kıyı düzeltmesinin önce/sonra karşılaştırma görselleri: genel fark haritası ve bölge yakın planları (önce | sonra | fark).

Kullanım: python3 kiyi_karsilastir.py ONCE_16k.png SONRA_16k.png → cikti/kiyi_karsilastirma/
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from merak_birlestir import coz

Image.MAX_IMAGE_PIXELS = None
Y0, Y1, X0, X1 = 1600, 4200, 6300, 9700
CIK = "cikti/kiyi_karsilastirma"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
HIPSO = [(-6000, (20, 40, 90)), (-200, (60, 110, 170)), (0, (130, 180, 215)), (1, (80, 140, 80)), (100, (120, 165, 90)),
         (300, (190, 190, 120)), (800, (200, 160, 105)), (1500, (165, 120, 85)), (2500, (140, 115, 105)), (4000, (230, 230, 230))]
# yakın planlar: ad, (x0, y0, x1, y1) 16k piksel
BOLGE = [("Kuzey kıyısı (2, Sibirya Arktik kıyısı)", (8350, 1650, 9600, 2250)),
         ("1'in kuzey kıyısı (Fin kalkanı)", (6900, 1650, 7900, 2150)),
         ("İç Deniz kuzey kıyısı (1, Karadeniz ovası)", (7000, 2350, 8100, 2950)),
         ("İç Deniz doğusu ve kaldırılan yarık (3)", (7850, 2850, 8500, 3500)),
         ("Sarı Ön Havzası ve Uzun Yarımada (Basra)", (7500, 3300, 8300, 3900)),
         ("3'ün güneyi ve doğusu (Tihama, Sumatra)", (8350, 3200, 9300, 4000))]


def renkle(z):
    xs = [h for h, _ in HIPSO]; cs = np.array([c for _, c in HIPSO], float)
    rgb = np.stack([np.interp(z, xs, cs[:, k]) for k in range(3)], -1)
    gy, gx = np.gradient(np.where(z > 0, z, 0))
    sh = np.clip(0.8 - (gx - gy) / 120, 0.45, 1.25)
    return np.clip(rgb * np.where(z > 0, sh, 1)[..., None], 0, 255).astype(np.uint8)


def fark_renk(a, b):
    d = b - a; t = np.clip(d / 300, -1, 1)
    rgb = np.ones(d.shape + (3,))
    rgb[..., 0] = np.where(t > 0, 1, 1 + t); rgb[..., 1] = 1 - np.abs(t); rgb[..., 2] = np.where(t < 0, 1, 1 - t)
    rgb[(a <= 0) & (np.abs(d) < 1)] = 0.25
    return (rgb * 255).astype(np.uint8)


def lejant(im, f):
    d = ImageDraw.Draw(im); W, H = im.size
    x0, y0 = W - 330, H - 70
    for i in range(300):
        t = i / 299 * 2 - 1
        c = (int(255 * (1 if t > 0 else 1 + t)), int(255 * (1 - abs(t))), int(255 * (1 if t < 0 else 1 - t)))
        d.line([(x0 + i, y0), (x0 + i, y0 + 18)], fill=c)
    d.text((x0, y0 + 22), "−300 m", font=f, fill=(255, 255, 255)); d.text((x0 + 135, y0 + 22), "0", font=f, fill=(255, 255, 255))
    d.text((x0 + 250, y0 + 22), "+300 m", font=f, fill=(255, 255, 255))
    d.text((x0, y0 - 26), "mavi: alçaldı, kırmızı: yükseldi", font=f, fill=(255, 255, 255))


def main():
    A = coz(np.asarray(Image.open(sys.argv[1])).astype(np.int32)[Y0:Y1, X0:X1])
    B = coz(np.asarray(Image.open(sys.argv[2])).astype(np.int32)[Y0:Y1, X0:X1])
    os.makedirs(CIK, exist_ok=True)
    f = ImageFont.truetype(FB, 22); fb = ImageFont.truetype(FB, 30)
    g = Image.fromarray(fark_renk(A, B)); d = ImageDraw.Draw(g)
    for i, (ad, (x0, y0, x1, y1)) in enumerate(BOLGE, 1):
        d.rectangle([x0 - X0, y0 - Y0, x1 - X0, y1 - Y0], outline=(255, 200, 0), width=5)
        d.text((x0 - X0 + 10, y0 - Y0 + 8), str(i), font=fb, fill=(255, 200, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    lejant(g, f)
    d.text((20, 20), "Kıyı düzeltmesi: değişiklik haritası", font=fb, fill=(255, 255, 255))
    g.thumbnail((2400, 2400)); g.save(f"{CIK}/0_genel_fark.png")
    for i, (ad, (x0, y0, x1, y1)) in enumerate(BOLGE, 1):
        a, b = A[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0], B[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]
        p = [renkle(a), renkle(b), fark_renk(a, b)]
        h, w = a.shape; ust = 90
        im = Image.new("RGB", (w * 3 + 20, h + ust), (25, 25, 30))
        for k, (q, bas) in enumerate(zip(p, ["ÖNCE", "SONRA", "FARK"])):
            im.paste(Image.fromarray(q), (k * (w + 10), ust))
            ImageDraw.Draw(im).text((k * (w + 10) + 10, 48), bas, font=fb, fill=(255, 255, 255))
        ImageDraw.Draw(im).text((10, 8), f"{i}. {ad}", font=fb, fill=(255, 200, 0))
        im.thumbnail((2400, 2400)); im.save(f"{CIK}/{i}_{ad.split(' (')[0].replace(' ', '_').replace(chr(39), '')}.png")
    print(os.listdir(CIK))


if __name__ == "__main__":
    main()
