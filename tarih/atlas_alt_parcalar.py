"""Bileşik parçaları hikâyedeki alt bloklarına böler (atlas_tektonik_tam/ içine ekler). Sınırlar hikâye metnindeki adlı konumlara dayanır;
dosyada çizgisi olmayanlar 'secim' diye işaretlidir. Kullanım: python3 atlas_alt_parcalar.py ANA_16K.png"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
import olaylar as O
import animasyon as AN
from gercek_merak import kayit

Image.MAX_IMAGE_PIXELS = None
CIK = "atlas_tektonik_tam"
OX, SX, OY, SY = -541.31, 0.322635, -269.93, 0.3232725
TW, TH = 4096, 2048
H16, W16 = 7719, 16000
ANA = {3: "4", 5: "5", 7: "7"}
ileri, geri = kayit(H16, W16)
ksx, ksy = 3808 / O.GEN, 2914 / O.YUK


def fr_ll(lat, lon):                                   # atlas enlem boylam → çerçeve px (x, y)
    X = ((lon + 180) / 360 * TW - OX) / SX; Y = ((90 - lat) / 180 * TH - OY) / SY
    my, mx = geri(np.float32(Y), np.float32(X)); return float(mx / ksx), float(my / ksy)


def ll_fr(x, y):
    y16, x16 = ileri(np.asarray(y, float) * ksy, np.asarray(x, float) * ksx)
    return (OX + SX * x16) / TW * 360 - 180, 90 - (OY + SY * y16) / TH * 180


def yan(P, a, b):                                      # (a→b) doğrusuna göre işaretli uzaklık (çerçeve px), pozitif = sağ taraf (görüntüde aşağı)
    d = np.array(b, float) - np.array(a, float); n = np.hypot(*d)
    return ((P[..., 0] - a[0]) * d[1] - (P[..., 1] - a[1]) * d[0]) / n


def polyline_uzaklik(P, pl):
    pl = np.array(pl, float); en = np.full(P.shape[:2], 1e9); isr = np.zeros(P.shape[:2])
    for a, b in zip(pl[:-1], pl[1:]):
        d = b - a; t = np.clip(((P[..., 0] - a[0]) * d[0] + (P[..., 1] - a[1]) * d[1]) / (d @ d), 0, 1)
        q = a + t[..., None] * d; u = np.hypot(*(P - q).transpose(2, 0, 1))
        s = ((P[..., 0] - a[0]) * d[1] - (P[..., 1] - a[1]) * d[0])
        m = u < en; en = np.where(m, u, en); isr = np.where(m, np.sign(s), isr)
    return en, isr * en


def dalga(P, tohum, genlik, olcek):                    # düz sınırı doğal kıvırmak için düşük frekanslı gürültü (çerçeve px)
    r = np.random.RandomState(tohum); g = ndimage.gaussian_filter(r.randn(*P.shape[:2]), olcek); g /= g.std()
    return g * genlik


def main():
    lab, adlar = AN.parcalar()
    ana = np.asarray(Image.open(f"{CIK}/parcalar_8k.png")).copy()
    y8, x8 = np.mgrid[0:3859, 0:8000]
    y16 = ((y8 + 0.5) * H16 / 3859 - 0.5).astype(np.float32); x16 = ((x8 + 0.5) * W16 / 8000 - 0.5).astype(np.float32)
    my, mx = geri(y16, x16)
    P = np.stack([mx / ksx, my / ksy], -1)             # her 8k pikselin çerçeve koordinatı
    sonuc = ana.copy(); bilgi = {}
    def ata(maske, kid, ad, ust, birlesme, dayanak, guven, **ek):
        sonuc[maske & (sonuc == ana)] = kid if False else sonuc[maske & (sonuc == ana)]
        sonuc[maske] = kid
        bilgi[kid] = dict(kimlik_8k=kid, ad=ad, ust_parca=ust, birlesme_myo=birlesme, dayanak=dayanak, sinir_guveni=guven, piksel_8k=int(maske.sum()), **ek)
    # ---- Parça 1 (kimlik 1): Ak Kalkan çekirdeği (kuzey), güney eklentisi
    p1 = ana == 1
    xs = np.array([100, 300, 500, 700, 800]); ys = np.array([fr_ll(41.5, -30.9)[1]] * 5)
    yc = np.interp(P[..., 0], xs, ys) + dalga(P, 1, 22, 40)
    ata(p1 & (P[..., 1] < yc), 11, "Ak Kalkan çekirdeği", "1", 3400, "3400 MYÖ: Ak Kalkan (46,8°K, −30,9°)", "secim: sınır enlem 41,5° civarı")
    ata(p1 & ~(P[..., 1] < yc), 12, "Ak güney eklentisi", "1", 1850, "1850 MYÖ: Ak Kalkan güney eklentisi (yay kabuğu, küçük kıta parçaları; 1'in bugünkü orta kesimi)", "secim: sınır enlem 41,5° civarı")
    # ---- Parça 2 (kimlik 2): Batı eklentileri, Kır Çekirdeği, Kaçış Bloğu, Boz Kalkan
    p2 = ana == 2
    kay_x = fr_ll(43.9, -2.8)[0]                       # Kaynak Sırası çizgisi (kuzey güney)
    bati = P[..., 0] < kay_x + dalga(P, 2, 25, 35)
    kacis = (P[..., 0] > 1840 + dalga(P, 3, 18, 30)) & (P[..., 1] > 380 + dalga(P, 4, 18, 30))
    kir_y = fr_ll(49.8, 7.6)[1]                        # Çanak Sıraları'nın çerçevedeki yüksekliği: Kır bunun güneyinde
    kir = (~bati) & (~kacis) & (P[..., 1] > kir_y - 20 + dalga(P, 5, 25, 40))
    ata(p2 & bati, 23, "Batı eklentileri (Mavi orojeni yay ve mikro kıta)", "2", 445, "470 MYÖ okyanus yayı, 445 MYÖ mikro kıta, Mavi Dağlar dikişinin doğusu", "secim: Kaynak Sırası'nın batısı")
    ata(p2 & kacis, 24, "Kaçış Bloğu", "2", 26, "26 MYÖ: GD köşe, doğuya 1,2 cm/yıl kayan blok (hareket modeli dosyada yok)", "secim: kutu", hareket_modeli="yok")
    ata(p2 & kir, 21, "Kır Çekirdeği (Tuzak Çanağı)", "2", 2700, "2700 MYÖ: Kır Çekirdeği, Tuzak Çanağı (42,5°K, 14,2°D); Kaynak dikişi (2000 MYÖ) batısında", "secim: metin çelişkili")
    ata(p2 & ~bati & ~kacis & ~kir, 22, "Boz Kalkan", "2", 3100, "3100 MYÖ: Boz Kalkan (57,9°K, 20,0°D)", "secim: kalan kuzey ve doğu")
    # ---- Parça 3 (kimlik 4): Kızıl Kalkan (Kızıl Basamaklar çokgeni), Kızıl kenar
    p3 = ana == 4
    pk = [a for a in O.PLATOLAR if a[0] == "Kızıl Basamaklar"][0][1]
    ic = Path(np.array(pk, float)).contains_points(P.reshape(-1, 2)).reshape(P.shape[:2])
    ic = ndimage.binary_dilation(ic, iterations=3) if False else ic
    ata(p3 & ic, 41, "Kızıl Kalkan çekirdeği", "3", 2900, "2900 MYÖ: Kızıl Kalkan; çokgen = 'Kızıl Basamaklar' platosu (dosyada çizgisi var)", "cizgi dosyada")
    ata(p3 & ~ic, 42, "Kızıl kenar orojeni", "3", 1800, "1800 MYÖ: Kızıl kalkanı saran kenar orojeni", "secim: çekirdek dışı kalan")
    # ---- Parça 4 (kimlik 5): kuzey yay temeli, ofiyolit kuşağı, Köz mikro kıtası
    p4 = ana == 5
    pl = [tuple(p) for p in [a for a in O.KUSAKLAR if a[0] == "Köz Masifleri"][0][1]]
    pl = [(pl[0][0] - 250, pl[0][1] - 125)] + pl + [(pl[-1][0] + 250, pl[-1][1] + 100)]
    uz, isr = polyline_uzaklik(P, pl)
    isr = isr + dalga(P, 6, 6, 30)
    BANT = 30                                           # çerçeve px (4 km) ≈ 120 km toplam değil; ± 30 px = ± 120 km? → 12 8k px ≈ 60 km: 15 çerçeve px
    BANT = 15
    ata(p4 & (isr < -BANT), 51, "Kuzey yay temeli", "4", 370, "370 MYÖ: güney yayı eklenir (kuzey temel)", "secim: Köz Masifleri dikişinin kuzeyi")
    ata(p4 & (isr >= -BANT) & (isr <= BANT), 53, "Köz ofiyolit kuşağı", "4", 335, "335 MYÖ: Köz ofiyolitleri 4'ün üstüne bindirilir; Köz Masifleri (dikiş, 310 MYÖ) çizgisi dosyada", "cizgi dosyada; kuşak genişliği secim")
    ata(p4 & (isr > BANT), 52, "Köz mikro kıtası", "4", 345, "345 MYÖ: Köz mikro kıtası (güney kıyı temeli)", "secim: dikişin güneyi")
    Image.fromarray(sonuc).save(f"{CIK}/alt_parcalar_8k.png")
    # ---- önizleme
    renk = {1: "#8a6", 2: "#bbb", 3: "#c9a", 4: "#a88", 5: "#99a", 6: "#cc7", 7: "#7cc", 8: "#c84", 9: "#444",
            11: "#2a6", 12: "#9d8", 21: "#e84", 22: "#fc6", 23: "#58d", 24: "#d3a", 41: "#b22", 42: "#e99", 51: "#66b", 52: "#6bb", 53: "#222"}
    img = np.full(sonuc.shape + (3,), 255, np.uint8)
    for k, c in renk.items():
        c = "#" + "".join(ch * 2 for ch in c[1:]) if len(c) == 4 else c
        img[sonuc == k] = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    kar = np.nonzero(sonuc > 0); y0, y1, x0, x1 = kar[0].min() - 20, kar[0].max() + 20, kar[1].min() - 20, kar[1].max() + 20
    Image.fromarray(img[y0:y1, x0:x1]).save(f"{CIK}/alt_parcalar_onizleme.png")
    # ---- geçmiş ana hatlar
    mer = {ad: AN.merkez(lab, i) for i, ad in enumerate(adlar, 1)}
    YASLAR = sorted(set(list(range(0, 100, 5)) + list(range(100, 401, 10)) + [3, 8, 12, 15, 18, 22, 25, 30, 40, 42, 66, 70, 130, 150, 270, 320, 340]))
    feats = []
    for kid, b in bilgi.items():
        m = ndimage.gaussian_filter((sonuc == kid).astype(float), 1.0)
        cs = plt.contour(m, levels=[0.5]); sg = [s for s in cs.allsegs[0] if len(s) > 8]; plt.close("all")
        if not sg: continue
        for s in sg:
            s = s[::max(1, len(s) // 120)]
            y16_ = (s[:, 1] + 0.5) * H16 / 3859 - 0.5; x16_ = (s[:, 0] + 0.5) * W16 / 8000 - 0.5
            my_, mx_ = geri(y16_.astype(np.float32), x16_.astype(np.float32)); fr = np.stack([mx_ / ksx, my_ / ksy], 1)
            for t in YASLAR:
                if t > b["birlesme_myo"] and kid not in (11,): continue
                T = AN.donusum(b["ust_parca"], t, mer); q = T(fr); lo, la = ll_fr(q[:, 0], q[:, 1])
                ring = [[round(float(u), 3), round(float(v), 3)] for u, v in zip(lo, la)]
                if ring[0] != ring[-1]: ring.append(ring[0])
                feats.append({"type": "Feature", "properties": {"kimlik_8k": kid, "ad": b["ad"], "ust_parca": b["ust_parca"], "yas_myo": t}, "geometry": {"type": "Polygon", "coordinates": [ring]}})
    json.dump({"type": "FeatureCollection", "features": feats, "_not": "Alt blok, yalnız birlesme_myo'dan genç yaşlarda üst parçanın katı dönüşümüyle çizilir; daha eski konumları bilinmiyor. Kaçış Bloğu için ayrı hareket modeli yok (üst parçayla birlikte)."},
              open(f"{CIK}/alt_parca_gecmis.geojson", "w"), ensure_ascii=False)
    kalan_ust = {"3": "İnce Şerit (bölünmedi)", "6": "Güney Orta (bölünmedi)", "7": "İç deniz adası (bölünmedi)", "8": "Uzun Yarımada Bloğu (bölünmedi)", "9": "Köprü Kıstağı (bölünmedi)"}
    json.dump({"_not": "alt_parcalar_8k.png: bölünen üst parçaların kimlikleri (1, 2, 4, 5) yerine alt blok kimlikleri yazılır; bölünmeyenler (3, 6, 7, 8, 9) aynen kalır.",
               "alt_bloklar": list(bilgi.values()), "bolunmeyen": kalan_ust}, open(f"{CIK}/alt_parcalar.json", "w"), ensure_ascii=False, indent=1)
    for b in bilgi.values(): print(b["kimlik_8k"], b["ad"], b["piksel_8k"])
    print("geojson", len(feats))


main()
