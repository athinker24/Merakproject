"""Boş kalmış (kabartısız) adacıklara kabartı verir (sahibin isteği, 12 Aralık: "boş kalmış başka adacıklar varsa onları da düzelt").

Sahibin Merak'ta eklediği adacıkların çoğu deniz seviyesinde düz (0 ile 20 m); haritada kıyı çizgisi gibi, atlasta yok gibi görünür.
Seçim: ana kıtaya bağlı olmayan, en çok ALAN_EN_COK piksellik ve 90. yüzdelik yüksekliği ESIK_M'nin altında kalan kara bileşenleri.
Yükseklik: adanın büyüklüğüne göre doruk H = 40 m · (alan / 50 px)^0,35 (30 ile 600 m arası); kıyıdan içeri yumuşak yükselen
profil, iki ölçekli gürültüyle (tek tepe değil). Mevcut yükseklikten alçak olmaz. Kara ve deniz sınırı değişmez.
Kullanım: python3 adacik.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
ALAN_EN_COK = 30000
ESIK_M = 40.0


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    kara = G > S
    L, n = ndimage.label(kara)
    sz = ndimage.sum(kara, L, range(1, n + 1))
    rng = np.random.default_rng(23)
    out = G.copy(); liste = []
    for i, sl in enumerate(ndimage.find_objects(L), start=1):
        if sl is None or sz[i - 1] > ALAN_EN_COK or sz[i - 1] < 2:
            continue
        p = 8
        sl = (slice(max(0, sl[0].start - p), sl[0].stop + p), slice(max(0, sl[1].start - p), sl[1].stop + p))
        m = L[sl] == i
        z = coz(G[sl])
        if np.percentile(z[m], 90) >= ESIK_M:
            continue
        a = float(m.sum())
        H = float(np.clip(40.0 * (a / 50.0) ** 0.35, 30.0, 600.0))
        d = ndimage.distance_transform_edt(m)
        u = np.clip(d / max(d.max(), 1.0), 0, 1)
        n1 = ndimage.gaussian_filter(rng.standard_normal(m.shape), max(1.0, d.max() / 2)); n1 /= n1.std() + 1e-9
        n2 = ndimage.gaussian_filter(rng.standard_normal(m.shape), 0.8); n2 /= n2.std() + 1e-9
        h = H * u ** 0.8 * np.clip(1 + 0.35 * n1, 0.4, 1.6) * (1 + 0.15 * n2)
        h = np.maximum(np.maximum(h, z), 3.0)
        b = out[sl]; b[m] = kodla(h[m]).astype(np.int32); out[sl] = b
        cy, cx = ndimage.center_of_mass(m)
        liste.append((int(a), round(H), [int(cy) + sl[0].start, int(cx) + sl[1].start]))
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    r = {"ada_sayisi": len(liste), "piksel": int(sum(t[0] for t in liste)),
         "en_buyukler_alan_doruk": sorted(liste, key=lambda t: -t[0])[:15],
         "kara_maskesi_farki": int(((out > S) != kara).sum())}
    json.dump(r, open("notlar/adacik_raporu.json", "w"), ensure_ascii=False, indent=1)
    print({k: v for k, v in r.items() if k != "en_buyukler_alan_doruk"}, r["en_buyukler_alan_doruk"][:5])


if __name__ == "__main__":
    main()
