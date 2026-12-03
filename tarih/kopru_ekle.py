"""Köprü Kıstağı'nı yeni Merak dışa aktarımına geri ekler: önceki sürümden (eşik ve Kaynak +1000'lü) kıstak bölgesindeki kara pikselleri,
iki dışa aktarım arasındaki yerel kaymayla hizalanıp kopyalanır; kenarda 6 piksel karışım. Kıstak dışında hiçbir piksel değişmez.
Kullanım: python3 kopru_ekle.py ONCEKI_16k.png YENI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
KUTU = (6900, 7150, 2800, 3050)          # x0, x1, y0, y1 (16k): kıstak ve çevresi


def main():
    A = np.asarray(Image.open(sys.argv[1])).astype(np.int32); N = np.asarray(Image.open(sys.argv[2])).astype(np.int32)
    x0, x1, y0, y1 = KUTU
    # yerel kayma: N[y+dy, x+dx] ≈ A[y, x]
    a = coz(A[y0 - 150:y1 + 150, x0 - 150:x1 + 150]); best = (1e9, 0, 0)
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            n = coz(N[y0 - 150 + dy:y1 + 150 + dy, x0 - 150 + dx:x1 + 150 + dx])
            m = (a > 0) & (n > 0)
            e = np.abs(a - n)[m].mean()
            if e < best[0]: best = (e, dy, dx)
    _, dy, dx = best
    Ak = A[y0:y1, x0:x1]; Nk = N[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
    kopru = (Ak > S) & (Nk <= S)
    L, n = ndimage.label(kopru); sz = ndimage.sum(kopru, L, range(1, n + 1))
    kopru = np.isin(L, np.nonzero(sz >= 200)[0] + 1)               # yalnız kıstak, kıyı titreşimi değil
    alan = ndimage.binary_dilation(kopru, iterations=6)
    w = np.clip(ndimage.distance_transform_edt(~kopru) , 0, 6)
    w = np.where(kopru, 1.0, np.where(alan, 1 - w / 6, 0.0))
    ea, en = coz(Ak), coz(Nk)
    kara_n = Nk > S
    yeni = np.where(kopru, ea, np.where(alan & kara_n, w * ea + (1 - w) * en, en))
    out = N.copy(); blok = out[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
    ch = kopru | (alan & kara_n)
    blok[ch] = kodla(np.maximum(yeni[ch], 1)).astype(np.int32); out[y0 + dy:y1 + dy, x0 + dx:x1 + dx] = blok
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[3])
    r = {"kayma_dy_dx": [dy, dx], "kopru_piksel": int(kopru.sum()), "degisen_piksel": int((out != N).sum()),
         "kopru_yukseklik_p10_p50_p90": np.percentile(ea[kopru], [10, 50, 90]).round().tolist()}
    json.dump(r, open("notlar/kopru_ekle_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
