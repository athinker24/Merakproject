"""Ada yayı volkanları (13 Aralık, olaylar.py: "10 MYÖ Ada yayı volkanları: 6'nın güney açığında volkan adaları").
Sahip, atlas ekran görüntüsünde kırmızıyla işaretlediği üç yere volkan konmasını istedi: büyük adanın işaretli (yuvarlak) kuzeydoğu kesimi en büyük ve yüksek,
sol adanın ve küçük adacığın işaretli noktaları daha küçük. Yeni kara EKLENMEZ ve kıyı değişmez: koniler yalnız mevcut ada karasında, mevcut yüksekliğin
üstüne (en büyüğü alır) konur; profil zirveden kıyıya doğru alçalan konidir, yanlarda hafif oluk dokusu, en büyükte küçük bir krater.
Ekran → 16k eşlemesi: sol ada (parça 13), adacık (parça 17) ve büyük ada (parça 18) merkezlerinin ekran konumlarından, ölçek 2,05 ekran pikseli / 16k pikseli.
Kullanım: python3 ada_yay.py GIRDI_16k.png CIKTI_16k.png [onizleme.png]
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
PENCERE = (3000, 3200, 7500, 7720)
# (ad, zirve (y, x) 16k, yarıçap px, zirve yüksekliği m, krater derinliği payı, faz)
VOLKANLAR = [
    ("büyük volkan", (3133, 7665), 17.0, 1500.0, 0.05, 0.7),
    ("sol ada volkanı", (3056, 7554), 17.0, 1250.0, 0.0, 2.1),
    ("adacık volkanı", (3123, 7619), 10.0, 900.0, 0.0, 4.0),
]


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]; kara = b > S; z = coz(b).astype(np.float64)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    lab, n = ndimage.label(kara)
    zy = z.copy(); rap = []
    for ad, (py, px), R, Hh, kr, faz in VOLKANLAR:
        l = lab[int(py - y0), int(px - x0)]
        assert l > 0, ad + ": zirve karada değil"
        ada = lab == l
        r = np.hypot(yy - py, xx - px)
        th = np.arctan2(yy - py, xx - px)
        t = np.clip(1 - r / R, 0, 1)
        koni = Hh * np.power(t, 1.3)
        oluk = 1 + 0.05 * np.sin(7 * th + faz + 2 * t) * t * (1 - t) * 4        # radyal oluklar, zirvede ve kıyıda sönük
        koni = koni * oluk
        if kr > 0:
            koni = koni - Hh * kr * np.exp(-(r / 3.0) ** 2)
        dk = ndimage.distance_transform_edt(ada)
        rampa = np.clip(dk / 7.0, 0, 1); rampa = rampa * rampa * (3 - 2 * rampa)      # kıyıda koni sönük: kıyıda uçurum olmasın
        yeni = np.where(ada, np.maximum(zy, koni * rampa), zy)
        rap.append(dict(ad=ad, piksel=int(ada.sum()), once=float(zy[ada].max()), sonra=float(yeni[ada].max()), zirve=[py, px], yaricap_km=R * 2.46))
        zy = yeni
    zy = np.where(kara, np.maximum(zy, 3.0), z)
    out = G.copy(); out[y0:y1, x0:x1] = np.where(kara, kodla(zy), b)
    assert ((out > S) == (G > S)).all()
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    json.dump(dict(volkanlar=rap, degisen_piksel=int((out != G).sum())), open("notlar/ada_yay_raporu.json", "w"), ensure_ascii=False, indent=1); print(rap)
    if len(sys.argv) > 3:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        from matplotlib.colors import LightSource
        ls = LightSource(315, 45); fig, ax = plt.subplots(1, 2, figsize=(14, 6.5))
        for a, zz, bas in ((ax[0], z, "v28"), (ax[1], zy, "volkanlı")):
            rgb = ls.shade(np.where(kara, np.clip(zz, 0, 1800), -300), plt.cm.terrain, vmin=-300, vmax=1800, vert_exag=0.06, blend_mode="soft")
            rgb[~kara, :3] = [0.25, 0.42, 0.75]; a.imshow(rgb, extent=(x0, x1, y1, y0)); a.set_title(bas)
        plt.tight_layout(); plt.savefig(sys.argv[3], dpi=80)


main()
