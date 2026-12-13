"""6 numaralı ada (Ada Bloğu): horst-graben düzeni parmaklara hizalı (13 Aralık, sahip: "Tektonik hikayemize de uyumlu olmalı", "Yaz").
Hikâye (olaylar.py, İç deniz evresi): 25 MYÖ'den dalma ve geri çekilme, üstte gerilme; parmak biçimli yarımadalar yükselmiş blokların (horst), aralarındaki
körfezler ve havzalar çöküntülerin (graben) izidir. Ege karşılığı: Helen hendeği geri çekilmesi, Yunanistan ve Batı Anadolu horst-graben.
Yöntem: adanın kara maskesinden parmak eksenleri (orta eksen, uzaklık dönüşümünün yerel tepeleri) çıkarılır; her parmakta eksen boyunca yükselmiş blok
(yükseklik parmak genişliğiyle orantılı, uçlara ve kıyıya doğru alçalır), bugünkü ana yükseklik düzeni (alçak geçiren) ile karıştırılır; bugünkü ince doku
(yüksek geçiren) aynen korunur. Kıyı, deniz, ada dışı: değişmez. Ada eklenmez (güney volkan adaları için yeni kara konmaz).
Kullanım: python3 ada_horst.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import benzer as B
from gercek_merak import kayit

Image.MAX_IMAGE_PIXELS = None
PX = 2.46
PENCERE = (2700, 3120, 7330, 7880)
YARI_GEN_TAVAN = 15.0      # px: bunun üstü geniş gövde (düz tepe)
M_PER_PX = 80.0            # parmak yarı genişliği başına horst yüksekliği (m)
H_TAVAN = 1700.0
PROFIL_US = 2.0
ESKI_PAY = 0.85           # bugünkü ana düzenin payı
SIGMA_ALCAK = 5.0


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
    e = ndimage.distance_transform_edt(ada)
    es = ndimage.gaussian_filter(e, 1.2)
    # orta eksen: yerel tepe
    eks = (es >= ndimage.maximum_filter(es, size=9) - 1e-6) & (es > 2.5) & ada
    # her piksele en yakın eksen pikselinin yarı genişliği
    idx = ndimage.distance_transform_edt(~eks, return_distances=False, return_indices=True)
    yarigen = np.clip(es[idx[0], idx[1]], 3.0, YARI_GEN_TAVAN)
    yarigen = ndimage.gaussian_filter(yarigen, 3.0)
    s = np.clip(e / yarigen, 0, 1)
    s = ndimage.gaussian_filter(s, 1.5)
    Hh = np.clip(yarigen * M_PER_PX, 150, H_TAVAN)
    # bugünkü ana düzen: alçak geçiren (yalnız ada karasında normalize)
    a = ada.astype(float)
    zl = ndimage.gaussian_filter(np.where(ada, z, 0), SIGMA_ALCAK) / np.maximum(ndimage.gaussian_filter(a, SIGMA_ALCAK), 1e-3)
    hp = z - zl
    # bugünkü yüksek bölgelerin yerini kısmen korumak için modülasyon
    mod = np.clip(zl / max(np.percentile(zl[ada], 90), 1.0), 0, 1.3)
    profil = Hh * np.power(s, PROFIL_US) * (0.3 + 1.0 * mod)
    cokuntu = np.clip(zl / 260.0, 0, 1); cokuntu = cokuntu * cokuntu * (3 - 2 * cokuntu)   # graben tabanları (bugünkü alçak havzalar) alçak kalır
    profil = profil * cokuntu
    yeni_alcak = ESKI_PAY * zl + 0.5 * profil
    yeni = np.clip(np.maximum(yeni_alcak + hp, 3.0), 3.0, 2600.0)
    zson = np.where(ada, yeni, z)
    out = G.copy()
    out[y0:y1, x0:x1] = np.where(ada, kodla(zson), b)
    assert ((out > S) == (G > S)).all(), "kıyı değişti"
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    rap = dict(eksen_piksel=int(eks.sum()), once=dict(maks=float(z[ada].max()), ortanca=float(np.median(z[ada])), p90=float(np.percentile(z[ada], 90))),
               sonra=dict(maks=float(zson[ada].max()), ortanca=float(np.median(zson[ada])), p90=float(np.percentile(zson[ada], 90))),
               degisen_piksel=int((out != G).sum()), ada_disi_degisen=int(((out != G) & ~np.pad(ada, ((y0, H - y1), (x0, W - x1)))).sum()))
    json.dump(rap, open("notlar/ada_horst_raporu.json", "w"), indent=1); print(rap)


main()
