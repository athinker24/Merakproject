"""Ada yayı volkanları (13 Aralık, olaylar.py: "10 MYÖ Ada yayı volkanları: 6'nın güney açığında volkan adaları").
Sahip, atlas ekran görüntüsünde kırmızıyla işaretlediği üç yere volkan istedi; sentetik koni "çok kötü" bulundu ("Gerçek doku bul"). Bu sürüm GERÇEK volkan DEM'i kullanır
(AWS Terrain Tiles): dalma yayı volkanları, Kaskad Yayı'ndan: büyük volkan Rainier, sol ada Adams, adacık St. Helens (hepsi iç karada: deniz dolgusu gerekmez).
Her biri rastgele açıyla döndürülür, yatayda küçültülür (bizim ada ölçeğine), dikeyde hedef zirveye ölçeklenir (kopya olmasın); tabana göre fazlalık (zirve eksi halka ortancası)
alınır ve adanın mevcut ana düzeninin üstüne yumuşak bir yarıçap ağırlığıyla bindirilir. Yeni kara EKLENMEZ, kıyı değişmez; kıyıda ağırlık sönük.
Ekran → 16k eşlemesi: sol ada (parça 13), adacık (parça 17), büyük ada (parça 18) merkezlerinin ekran konumlarından, ölçek 2,05 ekran pikseli / 16k pikseli.
Kullanım: python3 ada_yay.py GIRDI_16k.png CIKTI_16k.png [onizleme.png]
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import dem

Image.MAX_IMAGE_PIXELS = None
PX = 2.46
PENCERE = (3000, 3200, 7500, 7720)
Z = 9
# ad, hedef zirve (y, x) 16k, hedef yarıçap px, zirve yüksekliği m, kaynak (boylam, enlem), kaynak yarıçapı km, açı (derece)
VOLKANLAR = [
    ("büyük volkan (Rainier)", (3133, 7665), 23.0, 3963.0, (-121.760, 46.853), 40.0, 200.0),
    ("sol ada volkanı (Adams)", (3056, 7554), 17.0, 1250.0, (-121.491, 46.202), 34.0, 75.0),
    ("adacık volkanı (St. Helens)", (3123, 7619), 12.0, 1000.0, (-122.196, 46.191), 24.0, 310.0),
]


# Büyük adanın geneli (sahip: "Bu adaya biraz daha topografya eklenebilir"): gerçek yay dağlığı dokusu (Kuzey Kaskadlar, Glacier Peak çevresi, iç kara), ana düzen kıyıdan içeri
# yükselen kubbe, üstüne kaynağın yüksek geçireni; kıyıda sönük, kıyı değişmez.
GENEL = dict(nokta=(3140, 7660), kaynak=(-121.11, 48.11), f=0.55, aci=30.0, dikey=0.55, kubbe_m=380.0, sigma_km=14.0)


OVA = dict(merkez=(3133, 7665), yaricap_px=36.0, lob=0.3, ic_px=15.0, sigma_px=3.5, alcalt=0.7, doku_m=22.0, tohum=11, kaynak=(-113.5, 43.45), f=0.5, aci=120.0)


def sm(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]; kara = b > S; z = coz(b).astype(np.float64)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    lab, n = ndimage.label(kara)
    zy = z.copy(); rap = []
    gy, gx = GENEL["nokta"]; lg = lab[gy - y0, gx - x0]; assert lg > 0
    adaG = lab == lg
    K = dem.Kaynak(GENEL["kaynak"][0] - 1.2, GENEL["kaynak"][0] + 1.2, GENEL["kaynak"][1] - 0.8, GENEL["kaynak"][1] + 0.8, z=Z)
    f = GENEL["f"]; a = np.radians(GENEL["aci"]); c, sn = np.cos(a), np.sin(a)
    dx = (xx - gx) * PX * f; dy = -(yy - gy) * PX * f
    ex = c * dx - sn * dy; ey = sn * dx + c * dy
    la0, lo0 = GENEL["kaynak"][1], GENEL["kaynak"][0]
    K.h = ndimage.gaussian_filter(K.h.astype(np.float64), max(PX * f / 0.25 / 2.2, 0.5) * 0.5).astype(np.float32)
    hg = K.ornek(lo0 + ex / (111.32 * np.cos(np.radians(la0))), la0 + ey / 110.6, dolu=False)
    hp = hg - ndimage.gaussian_filter(hg, GENEL["sigma_km"] / (PX * f) * 0 + GENEL["sigma_km"] / PX)
    dkG = ndimage.distance_transform_edt(adaG)
    wG = sm(dkG / 8.0) * adaG
    kubbe = GENEL["kubbe_m"] * np.power(np.clip(dkG / max(dkG.max(), 1.0), 0, 1), 0.7)
    zy = np.where(adaG, zy + wG * (kubbe + GENEL["dikey"] * hp), zy)
    zy = np.where(adaG, np.maximum(zy, 3.0), zy)
    rap.append(dict(ad="genel topografya (büyük ada)", once=float(z[adaG].max()), sonra=float(zy[adaG].max()), ortanca_once=float(np.median(z[adaG])), ortanca_sonra=float(np.median(zy[adaG]))))
    for ad, (py, px), R, Hh, (lo0, la0), Rkm, aci in VOLKANLAR:
        l = lab[int(py - y0), int(px - x0)]; assert l > 0, ad
        ada = lab == l
        f = Rkm / (R * PX)                                       # kaynak km / hedef km
        K = dem.Kaynak(lo0 - 0.9, lo0 + 0.9, la0 - 0.6, la0 + 0.6, z=Z)
        # hedef pikselden kaynağa (döndürülmüş, küçültülmüş); örnekleme aralığı ~ 1 hedef pikseli = PX*f km; önce kaynağı o ölçeğe bulanıklaştır
        a = np.radians(aci); c, s = np.cos(a), np.sin(a)
        dx = (xx - px) * PX * f; dy = -(yy - py) * PX * f        # km, doğu ve kuzey
        ex = c * dx - s * dy; ey = s * dx + c * dy
        lat = la0 + ey / 110.6; lon = lo0 + ex / (111.32 * np.cos(np.radians(la0)))
        # ~0,25 km/piksel kaynak; hedef aralık PX*f km → bulanıklaştırma sigması piksel
        yer = merc_px = None
        hh = K.h.astype(np.float64)
        sig = max(PX * f / 0.25 / 2.2, 0.5) * 0.5
        K.h = ndimage.gaussian_filter(hh, sig).astype(np.float32)
        h = K.ornek(lon, lat, dolu=False)
        r = np.hypot(yy - py, xx - px)
        halka = (r > 0.85 * R) & (r < 1.0 * R)
        taban = np.median(h[halka])
        tepe = h[r < 0.15 * R].max()
        rel = np.clip(h - taban, 0, None)
        k = Hh / max(tepe - taban, 1.0)
        w = sm((1 - r / R) / 0.45)                               # R'de 0, 0,55 R içinde 1
        dk = ndimage.distance_transform_edt(ada)
        rampa = sm(dk / 7.0)
        w = w * rampa * ada
        # mevcut ana düzen (yalnız bu adada alçak geçiren)
        zl = ndimage.gaussian_filter(np.where(ada, zy, 0), 5.0) / np.maximum(ndimage.gaussian_filter(ada.astype(float), 5.0), 1e-3)
        hedef = zl + Hh * np.power(np.clip(rel / max(tepe - taban, 1.0), 0, 1.2), 0.62)   # gerçek doku korunur, yamaçlar geniş (üs < 1)
        yeni = np.where(ada, (1 - w) * zy + w * np.maximum(hedef, zy * 0 + zl), zy)
        rap.append(dict(ad=ad, piksel=int(ada.sum()), once=float(zy[ada].max()), sonra=float(yeni[ada].max()), kaynak_tepe_m=float(tepe), kaynak_taban_m=float(taban),
                        dikey_olcek=float(k), yatay_kucultme=float(f), zirve=[py, px], yaricap_km=R * PX))
        zy = yeni
    # Kül ve lav ovası (sahip: "Volkanın etrafına kül ve lav ovası ekle"): büyük volkanın koni ayağından dışarı, loblu (lav dili) sınırlı alçak, düz, yumuşak bir örtü.
    # Ova yalnız mevcut ada karasında; açısal olarak düzensiz yarıçap (lav dilleri), içinde ana düzen yumuşatılıp alçaltılır, üstüne gerçek lav ovası dokusu (Craters of the Moon) hafifçe eklenir.
    py, px = OVA["merkez"]
    r = np.hypot(yy - py, xx - px); th = np.arctan2(yy - py, xx - px)
    rng = np.random.default_rng(OVA["tohum"])
    kat = rng.normal(size=6); faz = rng.uniform(0, 2 * np.pi, 6)
    gur = sum(kat[i] * np.cos((i + 2) * th + faz[i]) / (i + 2) for i in range(6))
    gur = gur / np.abs(gur).max()
    rext = OVA["yaricap_px"] * (1 + OVA["lob"] * gur)
    w = sm((r - OVA["ic_px"]) / 7.0) * sm((rext - r) / 5.0)
    adaG2 = adaG
    dk2 = ndimage.distance_transform_edt(adaG2)
    w = ndimage.gaussian_filter(w, 1.5) * sm(dk2 / 5.0) * adaG2
    zk = np.where(adaG2, zy, 0)
    zsm = ndimage.gaussian_filter(zk, OVA["sigma_px"]) / np.maximum(ndimage.gaussian_filter(adaG2.astype(float), OVA["sigma_px"]), 1e-3)
    KL = dem.Kaynak(OVA["kaynak"][0] - 0.6, OVA["kaynak"][0] + 0.6, OVA["kaynak"][1] - 0.4, OVA["kaynak"][1] + 0.4, z=Z)
    fo = OVA["f"]; ao = np.radians(OVA["aci"]); co, so = np.cos(ao), np.sin(ao)
    dx = (xx - px) * PX * fo; dy = -(yy - py) * PX * fo
    ex = co * dx - so * dy; ey = so * dx + co * dy
    hl = KL.ornek(OVA["kaynak"][0] + ex / (111.32 * np.cos(np.radians(OVA["kaynak"][1]))), OVA["kaynak"][1] + ey / 110.6, dolu=False)
    hl = hl - ndimage.gaussian_filter(hl, 6.0)
    ova = OVA["alcalt"] * zsm + OVA["doku_m"] * np.clip(hl / max(np.percentile(np.abs(hl), 95), 1.0), -1.5, 1.5)
    ova = np.maximum(ova, 6.0)
    onceki = zy.copy()
    zy = np.where(adaG2, (1 - w) * zy + w * ova, zy)
    zy = np.where(adaG2, np.maximum(zy, 3.0), zy)
    ovam = (w > 0.5)
    rap.append(dict(ad="kül ve lav ovası", ova_piksel=int(ovam.sum()), ova_ortanca_once=float(np.median(onceki[ovam])), ova_ortanca_sonra=float(np.median(zy[ovam])),
                    ova_p90_once=float(np.percentile(onceki[ovam], 90)), ova_p90_sonra=float(np.percentile(zy[ovam], 90))))
    zy = np.where(kara, np.maximum(zy, 3.0), z)
    out = G.copy(); out[y0:y1, x0:x1] = np.where(kara, kodla(zy), b)
    assert ((out > S) == (G > S)).all()
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    json.dump(dict(volkanlar=rap, degisen_piksel=int((out != G).sum())), open("notlar/ada_yay_raporu.json", "w"), ensure_ascii=False, indent=1)
    for q in rap: print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in q.items()})
    if len(sys.argv) > 3:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        from matplotlib.colors import LightSource
        ls = LightSource(315, 45); fig, ax = plt.subplots(1, 2, figsize=(14, 6.5))
        for a_, zz, bas in ((ax[0], z, "v28"), (ax[1], zy, "gerçek volkan dokusu")):
            rgb = ls.shade(np.where(kara, np.clip(zz, 0, 4000), -300), plt.cm.terrain, vmin=-300, vmax=4000, vert_exag=0.06, blend_mode="soft")
            rgb[~kara, :3] = [0.25, 0.42, 0.75]; a_.imshow(rgb, extent=(x0, x1, y1, y0)); a_.set_title(bas)
        plt.tight_layout(); plt.savefig(sys.argv[3], dpi=80)


main()
