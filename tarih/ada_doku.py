"""6 numaralı ada (Ada Bloğu) için Ege dokusu (13 Aralık, sahip: "Tektonik hikayemize de uyumlu olmalı").
Hikâye: doğu iç deniz tabanı 6'nın altına dalar ve geri çekilir; üstteki 6 gerilir, parmak biçimli yarımadalar horst ve graben izidir, güney açıkta volkan adaları
(olaylar.py, "İç deniz evresi"). Gerçek karşılığı Ege: Helen hendeğinin geri çekilmesi, Yunanistan ve Batı Anadolu'da horst-graben, güneyde Kiklad/Santorini yayı.
Yöntem: Ege DEM'i adanın kara maskesine en iyi oturan benzerlik dönüşümüyle (ada_adaylar.py) yerleştirilir; yalnız ince rölyef (yüksek geçiren) aktarılır,
adanın bugünkü ana yükseklik düzeni (alçak geçiren) ve kıyı aynen kalır. Kıyı, deniz, ada dışı: değişmez.
Kullanım: python3 ada_doku.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import benzer as B
import dem
from gercek_merak import kayit
from ada_adaylar import donustur

Image.MAX_IMAGE_PIXELS = None
PENCERE = (2700, 3120, 7330, 7880)
KUTU = (18.5, 30.5, 34.0, 42.5); MERKEZ = (38.3, 24.0)
Z = 7; TOHUM = 7
SIGMA_ALCAK = 4.0          # piksel (≈10 km): bunun altı "ince doku"
GENLIK = 1.2               # kaynak rölyef çarpanı
KIYI_RAMPA_PX = (3.0, 14.0)
TAVAN = 2900.0


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]; kara = b > S; z = coz(b).astype(np.float64)
    lab, adlar = B.parca_etiket(2914, 3808)
    ileri, geri = kayit(H, W)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    my, mx = geri(yy, xx)
    ada = (ndimage.map_coordinates(lab.astype(np.float32), [my, mx], order=0) == adlar.index("6") + 1) & kara
    ada = ndimage.binary_opening(ada, iterations=1)
    cy, cx = [float(v.mean()) for v in np.nonzero(ada)]; cy += y0; cx += x0
    K = dem.Kaynak(*KUTU, z=Z).doldur(kutu=KUTU)
    rng = np.random.default_rng(TOHUM)
    st = 4
    ys, xs = yy[::st, ::st].astype(float), xx[::st, ::st].astype(float); hedef = ada[::st, ::st]
    def iou(p):
        d, o, dla, dlo = p
        la, lo = donustur(ys, xs, (cy, cx), None, (MERKEZ[0] + dla, MERKEZ[1] + dlo), False, d, o)
        src = (K.ornek(lo, la, dolu=False) > 0) & (lo > KUTU[0]) & (lo < KUTU[1]) & (la > KUTU[2]) & (la < KUTU[3])
        return (src & hedef).sum() / max((src | hedef).sum(), 1)
    en, enp = -1, None
    for i in range(500):
        p = (rng.uniform(-40, 40) % 360, rng.uniform(0.8, 1.4), rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5))
        v = iou(p)
        if v > en: en, enp = v, p
    for i in range(400):
        d, o, a, c = enp
        p = (d + rng.normal(0, 4), max(0.5, o + rng.normal(0, 0.04)), a + rng.normal(0, 0.2), c + rng.normal(0, 0.2))
        v = iou(p)
        if v > en: en, enp = v, p
    d, o, dla, dlo = enp
    print("Ege oturumu: IoU %.3f, dönme %.1f, ölçek %.2f" % (en, d, o))
    la, lo = donustur(yy.astype(float), xx.astype(float), (cy, cx), None, (MERKEZ[0] + dla, MERKEZ[1] + dlo), False, d, o)
    zs = K.ornek(lo, la).astype(np.float64)
    # ince doku: kaynağın yüksek geçireni (kaynak yükseklik oranıyla ölçeklenir: alçak yerde sakin, yüksek yerde güçlü)
    zsl = ndimage.gaussian_filter(zs, SIGMA_ALCAK)
    rol = zs - zsl
    zl = ndimage.gaussian_filter(np.where(ada, z, 0), SIGMA_ALCAK) / np.maximum(ndimage.gaussian_filter(ada.astype(float), SIGMA_ALCAK), 1e-3)
    oran = np.clip((zl + 120) / (zsl + 120), 0.4, 1.6)
    # bugünkü yükseklik aynen kalır; Ege'nin ince rölyefi üstüne eklenir
    taban = ndimage.gaussian_filter(np.where(ada, z, 0), SIGMA_ALCAK) / np.maximum(ndimage.gaussian_filter(ada.astype(float), SIGMA_ALCAK), 1e-3)
    yeni = z + GENLIK * rol * oran            # bugünkü doku korunur, Ege rölyefi üstüne eklenir
    dk = ndimage.distance_transform_edt(ada)
    w = np.clip((dk - KIYI_RAMPA_PX[0]) / (KIYI_RAMPA_PX[1] - KIYI_RAMPA_PX[0]), 0, 1); w = w * w * (3 - 2 * w)
    w = ndimage.gaussian_filter(w, 1.5) * ada
    yeni = np.clip(np.maximum(yeni, 3.0), 3.0, TAVAN)
    zson = np.where(ada, w * yeni + (1 - w) * z, z)
    out = G.copy()
    out[y0:y1, x0:x1] = np.where(ada, kodla(zson), b)
    assert ((out > S) == (G > S)).all(), "kıyı değişti"
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    rap = dict(iou=float(en), donme=float(d), olcek=float(o), once=dict(maks=float(z[ada].max()), ort=float(np.median(z[ada]))),
               sonra=dict(maks=float(zson[ada].max()), ort=float(np.median(zson[ada]))), degisen_piksel=int((out != G).sum()))
    json.dump(rap, open("notlar/ada_doku_raporu.json", "w"), indent=1); print(rap)


main()
