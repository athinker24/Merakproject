"""Sahibin Merak dışa aktarımına (16000 × 7719, Merak kodlaması) Köprü Kıstağı'nı ekler ve kıyıları kıyı araştırmasına göre
biçimlendirir (kiyi_gercek.bicimle: ölçülen gerçek kıyı şablonları, kıyı boyu değişkenlik, vadiler, deltalar).

1. Kıstak: 16k kopyası kayıp (kopru_eklenmis_16k.zip'in yalnız son parçası duruyor). Şekil ve yükseklik, gerçek dokulu
   sürümden önce atlasa giden son paketten (a7b991a, atlas_ana/dunyam_heightmap.png; o paket kıstaklı 16k'dan üretildi)
   bilinen kayıtla (tuval = (ana/4) × (1.29076, 1.29210) + (−542.28, −212.50)) geri alınır. Atlas pikseli yaklaşık 3 piksel
   16k olduğundan kıyı yumuşatılıp gürültüyle kıvrılır; yükseklik atlas değeri artı yüksekliğe orantılı ince doku.
2. Kıyı biçimlendirmesi kıta kutusunda (16k pikseli yaklaşık 2,46 km) yapılır; yalnız karada, kıyıdan en çok yaklaşık 48 km
   içeriye. Deniz pikselleri ve kıstak dışındaki kara ve deniz sınırı değişmez.
Kullanım: python3 merak_kiyi.py GIRDI_16k.png ATLAS_ESKI.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import kiyi_gercek as KG

Image.MAX_IMAGE_PIXELS = None
KG.PX = 2.46
KAYIT = (1.29076, 1.29210, -542.28, -212.50)     # sx, sy, ox, oy (a7b991a heightmap_blogu.json)
ATLAS_DENIZ, ATLAS_MAX = 11934.0, 5440.0
KOPRU_KUTU = (2650, 3250, 6750, 7350)            # y0, y1, x0, x1 (16k)
KOPRU_MERKEZ = (2920, 7025)
KITA_PAY = 120


def kopru(G, T):
    y0, y1, x0, x1 = KOPRU_KUTU
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
    sx, sy, ox, oy = KAYIT
    R = yy / 4 * sy + oy; C = xx / 4 * sx + ox
    kt = ndimage.map_coordinates((T >= ATLAS_DENIZ).astype(np.float32), [R, C], order=1)
    ht = ndimage.map_coordinates(np.clip((T - ATLAS_DENIZ) / (65535 - ATLAS_DENIZ), 0, 1) * ATLAS_MAX, [R, C], order=1)
    kn = G[y0:y1, x0:x1] > S
    rng = np.random.default_rng(7)
    nz = ndimage.gaussian_filter(rng.standard_normal(kn.shape), 3.0); nz /= nz.std()
    ks = ndimage.gaussian_filter(kt, 2.5) > 0.5 + 0.1 * np.clip(nz, -2, 2)
    d = ks & ~kn
    L, n = ndimage.label(d)
    cy, cx = KOPRU_MERKEZ[0] - y0, KOPRU_MERKEZ[1] - x0
    sz = ndimage.sum(d, L, range(1, n + 1))
    adaylar = [i + 1 for i in range(n) if sz[i] >= 1500]
    uz = [np.hypot(*(np.array(ndimage.center_of_mass(d, L, i)) - (cy, cx))) for i in adaylar]
    k = L == adaylar[int(np.argmin(uz))]
    k = ndimage.binary_closing(k, iterations=2) & ~kn
    # yükseklik: atlas değeri (kara içinde), ince doku yüksekliğe orantılı
    h = np.maximum(ndimage.gaussian_filter(ht, 2.0), 0)
    doku = ndimage.gaussian_filter(rng.standard_normal(kn.shape), 1.2); doku /= doku.std()
    doku2 = ndimage.gaussian_filter(rng.standard_normal(kn.shape), 5.0); doku2 /= doku2.std()
    h = np.maximum(h * (1 + 0.18 * doku + 0.25 * doku2), 3.0)
    return k, h


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    T = np.asarray(Image.open(sys.argv[2])).astype(np.float64)
    out = G.copy()
    k, h = kopru(G, T)
    y0, y1, x0, x1 = KOPRU_KUTU
    blok = out[y0:y1, x0:x1]; blok[k] = kodla(h[k]).astype(np.int32); out[y0:y1, x0:x1] = blok
    # kıta kutusu
    kara = out > S
    L, n = ndimage.label(kara[::4, ::4]); sz = ndimage.sum(kara[::4, ::4], L, range(1, n + 1))
    ana = L == int(np.argmax(sz)) + 1
    ys, xs = np.nonzero(ana)
    r0, r1 = max(0, ys.min() * 4 - KITA_PAY), min(G.shape[0], ys.max() * 4 + KITA_PAY)
    c0, c1 = max(0, xs.min() * 4 - KITA_PAY), min(G.shape[1], xs.max() * 4 + KITA_PAY)
    z = coz(out[r0:r1, c0:c1]).astype(np.float32)
    kk = out[r0:r1, c0:c1] > S
    z = np.where(kk, np.maximum(z, 1.0), np.minimum(z, -1.0))
    print("kıta kutusu", (r0, r1, c0, c1), "kıstak pikseli", int(k.sum()), flush=True)
    yeni, _, agizlar = KG.bicimle(z)
    deg = kk & (np.abs(yeni - z) > 0.5)
    b = out[r0:r1, c0:c1]; b[deg] = kodla(np.maximum(yeni[deg], 1.0)).astype(np.int32); out[r0:r1, c0:c1] = b
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[3])
    d = ndimage.distance_transform_edt(kk) * KG.PX
    r = {"kistak_piksel": int(k.sum()),
         "kistak_yukseklik_p10_p50_p90": np.percentile(h[k], [10, 50, 90]).round().tolist(),
         "kiyi_degisen_piksel": int(deg.sum()), "delta_sayisi": len(agizlar),
         "kara_maskesi_farki": int(((out > S) != (G > S)).sum()),
         "deniz_farki": int((out[G <= S] != G[G <= S]).sum())}
    for a, b_ in [(0, 3), (3, 6), (6, 12), (12, 25), (25, 50)]:
        m = kk & (d > a) & (d <= b_)
        r[f"{a}-{b_}km_once_sonra_p50"] = [round(float(np.median(z[m]))), round(float(np.median(yeni[m])))]
    json.dump(r, open("notlar/merak_kiyi_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
