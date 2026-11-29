"""Kaynak eşiğini arazide tamamlar: üçgen koyun başında, Kaynak Sırası'nın güney ucu ile Mor'un batı ucu arasındaki gedik
(Tuzak Çanağı'nın batı lobundan iç denize yaklaşık 415 m'lik geçit) bir sırtla kapatılır.

Sırt, iki yandaki eşik tepelerini birleştiren çizgi boyunca: tepe 1200 m, genişlik gürültülü, doku iki yandaki eşiğin ince
dokusundan (yüksek geçiren) alınır. Kıyıya 15 km kala alçalır; kara ve deniz sınırı değişmez. Yalnız yükseltir.
Kullanım: python3 kaynak_esik.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
Y0, Y1, X0, X1 = 2300, 2800, 7850, 8450
CIZGI = [(7930, 2605), (7990, 2585), (8040, 2560), (8090, 2538), (8150, 2522), (8215, 2508), (8270, 2495)]   # 16k piksel
TEPE, YARI_PX = 1200.0, 24.0
TOHUM = (8200, 2360)          # Tuzak Çanağı batı lobu tabanı (16k)


def gecit(e, sea, sy, sx):
    lo, hi = 0.0, 4000.0
    for _ in range(24):
        mid = (lo + hi) / 2; L, _ = ndimage.label(e <= mid)
        if L[sy, sx] in set(np.unique(L[sea])) - {0}: hi = mid
        else: lo = mid
    return hi


def main():
    g = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    E = coz(g[Y0:Y1, X0:X1]); land = E > 0
    pts = np.vstack([np.array(CIZGI[i]) + (np.array(CIZGI[i + 1]) - np.array(CIZGI[i])) * t
                     for i in range(len(CIZGI) - 1) for t in np.linspace(0, 1, 40)[:, None]]) - [X0, Y0]
    yy, xx = np.mgrid[0:E.shape[0], 0:E.shape[1]]
    rng = np.random.default_rng(41)
    n = lambda s_: (lambda a: a / (a.std() + 1e-6))(ndimage.gaussian_filter(rng.standard_normal(E.shape), s_))
    d, i = cKDTree(pts).query(np.c_[(xx + 6 * n(25)).ravel(), (yy + 6 * n(25)).ravel()])
    d = d.reshape(E.shape); t = (i / (len(pts) - 1)).reshape(E.shape)
    yari = YARI_PX * (1 + 0.3 * np.clip(n(40), -1.5, 1.5))
    uc = np.clip(np.minimum(t, 1 - t) / 0.15, 0, 1); uc = 0.8 + 0.2 * uc        # uçlarda komşu eşiğe kaynaşır
    profil = TEPE * uc * np.exp(-(d / yari) ** 2)
    # doku: bölgedeki eşik ve dağ dokusunun yüksek geçireni
    doku = E - ndimage.gaussian_filter(E, 4)
    doku = np.clip(doku, -250, 250) * np.exp(-(d / (1.5 * yari)) ** 2)
    sea = ~land
    dk = ndimage.distance_transform_edt(land) * 2.5
    kiyi = np.clip(dk / 15, 0, 1); kiyi = kiyi * kiyi * (3 - 2 * kiyi)
    hedef = (profil + doku) * kiyi
    once = gecit(ndimage.zoom(E, 0.25, order=1), ndimage.zoom(E, 0.25, order=1) <= 0, (TOHUM[1] - Y0) // 4, (TOHUM[0] - X0) // 4)
    # yükseltme miktarı yumuşatılır: hedefin zar zor aştığı yaylada ince düz sırt çizgisi kalmasın
    artis = ndimage.gaussian_filter(np.maximum(hedef - E, 0), 6)
    artis = np.where(artis > 15, artis, 0) * kiyi
    Yeni = np.where(land, E + artis, E)
    e4 = Yeni.reshape(Yeni.shape[0] // 4, 4, Yeni.shape[1] // 4, 4).mean((1, 3))
    sonra = gecit(e4, e4 <= 0, (TOHUM[1] - Y0) // 4, (TOHUM[0] - X0) // 4)
    out = g.copy(); blok = out[Y0:Y1, X0:X1]
    ch = land & (Yeni > E + 0.5)
    blok[ch] = kodla(Yeni[ch]).astype(np.int32); out[Y0:Y1, X0:X1] = blok
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    r = {"gecit_once_m": round(once), "gecit_sonra_m": round(sonra), "degisen_piksel": int(ch.sum()),
         "kara_maskesi_farki": int(((out > S) != (g > S)).sum()), "en_cok_yukselme_m": round(float((Yeni - E)[ch].max()))}
    json.dump(r, open("notlar/kaynak_esik_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
