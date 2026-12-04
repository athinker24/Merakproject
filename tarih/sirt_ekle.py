"""İç deniz kuzey kıyısında nemin iç kesime girdiği boşluğu kapatır: koyun kuzeyi ve yarımada geniş bir yükselimle kalkar.

Ayrı bir sırt çizilmez; mevcut arazi (sahibin dokusu) yumuşak sınırlı bir yükselim alanıyla kaldırılır:
  yeni = taban x (1 + a·w) + b·w + ince x (1 + c·w)
taban: 4 piksellik yumuşatma, ince: geri kalan doku; w: yumuşatılmış bölge ağırlığı (0..1).
1. Koyun kuzeyi: doğudaki dağ sırası ile yarımada kökü arasındaki alçak kuşak; sıra batıya doğru doğal olarak uzanır.
   Ağırlık kıyıdan içeriye artar, yaklaşık 20 km'den sonra söner (kıyı seti; iç düzlükte plato oluşmaz).
2. Yarımada: mevcut tepeler daha az kalkar, uca doğru söner.
Yalnız yükseltir, kara ve deniz sınırı değişmez. Kullanım: python3 sirt_ekle.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from matplotlib.path import Path
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
Y0, Y1, X0, X1 = 2440, 2730, 7960, 8340
# (çokgen, a: taban çarpanı artışı, b: eklenen metre, c: doku güçlendirme)
BOLGELER = {
    "koy_kuzeyi": ([(8085, 2525), (8140, 2530), (8190, 2555), (8230, 2585), (8240, 2625), (8205, 2628),
                    (8175, 2605), (8140, 2580), (8100, 2568), (8080, 2555)], 0.8, 1100.0, 1.6),
    "yarimada": ([(8048, 2545), (8090, 2545), (8095, 2590), (8088, 2625), (8080, 2650), (8068, 2650), (8052, 2600)],
                 0.5, 450.0, 1.0),
}
YUMUSAK = 7.0   # bölge sınırı yumuşatması (piksel)


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    E = coz(G[Y0:Y1, X0:X1]); kara = E > 0
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    def suz(z, s_):
        return ndimage.gaussian_filter(np.where(kara, z, 0), s_) / np.maximum(ndimage.gaussian_filter(kara.astype(np.float32), s_), 1e-3)
    taban = suz(E, 4); ince = E - taban
    dk = ndimage.distance_transform_edt(kara)
    kiyi = np.clip(dk / 3.0, 0, 1) ** 0.7                          # kıyı çizgisinde yükselim sıfıra iner
    iceri = np.exp(-np.clip(dk - 10, 0, None) / 10.0)               # kıyı seti: yükselim iç kesime doğru söner (düzlüğe plato kurulmaz)
    Yeni = E.copy(); rapor = {}
    for ad, (pol, a, b, c) in BOLGELER.items():
        ic = Path(pol).contains_points(np.c_[xx.ravel(), yy.ravel()]).reshape(E.shape)
        w = np.clip(ndimage.gaussian_filter(ic.astype(np.float32), YUMUSAK) * 1.6, 0, 1) * kiyi * iceri * kara
        y = taban * (1 + a * w) + b * w + ince * (1 + c * w)
        Yeni = np.maximum(Yeni, y)
        m = kara & (w > 0.5)
        rapor[ad] = {"once_p50_p90": np.percentile(E[m], [50, 90]).round().tolist(),
                     "sonra_p50_p90": np.percentile(Yeni[m], [50, 90]).round().tolist()}
    Yeni = np.where(kara, np.maximum(Yeni, 1.0), E)
    out = G.copy(); blok = out[Y0:Y1, X0:X1]; ch = kara & (Yeni - E > 0.5)
    blok[ch] = kodla(Yeni[ch]).astype(np.int32); out[Y0:Y1, X0:X1] = blok
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    rapor["degisen_piksel"] = int(ch.sum()); rapor["kara_maskesi_farki"] = int(((out > S) != (G > S)).sum())
    json.dump(rapor, open("notlar/sirt_ekle_raporu.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(rapor, ensure_ascii=False))


if __name__ == "__main__":
    main()
