"""Tamamen gerçek dünya dokularıyla harita: ilk taslağın (benzer.py karşılıkları) güncel kıyı çizgisiyle yeniden kurulması.

Aşamalar (her biri ayrı çağrılır, ara sonuçlar cikti/ altında):
  taban  GIRDI_16k  : güncel Merak haritasının kara maskesi maske çerçevesine (3808 × 2914) taşınır; benzer.py karşılıkları bu
                      maskeyle, eski tek tip 45 km kıyı rampası kapalı olarak yeniden birleştirilir. Ortadaki ada (6) için Ege
                      yerine Balkan Yarımadası karşılığı (kaynağı neredeyse tamamı kara ve dağlık) kullanılır.
                      Çıktı: cikti/gercek_maske.png, cikti/gercek_taban_z.npy
Sonraki aşamalar kiyi_gercek.py (kıyı biçimlendirmesi) ve gercek_merak.py (yağmur seti, Merak 16k) içindedir.
Kullanım: python3 gercek_harita.py taban GIRDI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz
import benzer as B

Image.MAX_IMAGE_PIXELS = None

# Ortadaki ada (6): Ege karşılığı kıyılara ve parmak yarımadalarına oturur, ama kaynağın ortası Ege Denizi olduğu için adanın içi
# alçak dolgu kalıyordu. Kaynağın deniz olduğu yerde dolgu yerine Balkan Yarımadası'nın iç dağları (Rila, Pirin, Rodoplar, Balkan
# Dağları, Kopaonik) bükülmeden, bire bir ölçekte ve döndürülmeden konur; geçiş, kaynaktaki deniz payının yumuşatılmasıyla olur.
# Hedef 2000 px çerçevesi; benzerlik: (hedef x, hedef y, boylam, enlem, açı, ölçek, ayna).
BALKAN = {
    "ad": "Balkan", "kutu": (17.0, 30.0, 39.0, 46.5), "parca": {"6"}, "carpan": 1.1,
    "benzerlik": (790, 780, 23.6, 42.2, 0.0, 1.0, False),
    "bolge": [(540, 640), (950, 640), (960, 1000), (540, 1000)],
}
ADA_CARPAN = 1.1
# Güneydoğu yarımadanın batı kıyısı (sahibin işaretlediği sorun, 11 Aralık): Hindistan karşılığı yalnız benzerlikle eşlendiği için
# hedef kıyı gerçek Konkan ve Malabar kıyısının 120 ile 230 km açığına düşüyordu; aradaki Arap Denizi ayna dolgusuyla
# doldurulmuştu (düz, keskin çizgili yeşil kuşak). Hedef kıyı noktaları (2000 px çerçevesi) gerçek kıyıya bağlanır; kıyıdan
# HIND_IC px içerideki noktalar eski eşlemesinde tutulur, böylece iç yayla yerinde kalır ve kayma kıyı kuşağında söner.
HINDISTAN_KIYI = [(1072, 1000, 73.193, 17.957), (1059, 1020, 73.110, 17.780), (1056, 1040, 73.161, 17.477),
                  (1062, 1060, 73.242, 17.046), (1064, 1080, 73.305, 16.654), (1076, 1100, 73.440, 16.138),
                  (1089, 1120, 73.710, 15.648), (1101, 1140, 73.943, 15.170), (1113, 1160, 74.198, 14.701),
                  (1135, 1180, 74.493, 14.068), (1163, 1200, 74.704, 13.292), (1176, 1220, 74.871, 12.749),
                  (1193, 1240, 75.111, 12.184), (1212, 1260, 75.531, 11.664), (1235, 1280, 75.851, 11.023),
                  (1267, 1300, 76.126, 10.210)]
# Aynı kıyının asıl dokusu benzer.YARIMADA'dan (Arabistan'ın Kızıldeniz kenarı) gelir ve Hindistan'ın üstüne yazılır. Orada da
# hedef kıyı gerçek Tihama kıyısının 50 ile 250 km açığındaydı; Kızıldeniz şeridi ayna dolgusuyla dolmuş, gerçek kıyının düz
# çizgisi karanın içinde keskin bir sınır olarak kalmıştı. Hedef kıyı noktaları gerçek kıyıya bağlanır (kaynakta kıyı dışı
# adalar sayılmadı: kıyı, en az 8 px kesintisiz kara başlayan yer); kıyıdan ARAB_IC px içeride eski eşleme tutulur. Eski (1050, 1012) noktası kıyı noktalarıyla çakıştığı için çıkar.
ARABISTAN_KIYI = [(1072, 1000, 39.600, 23.811), (1059, 1020, 39.046, 23.470), (1056, 1040, 38.817, 23.098),
                  (1062, 1060, 39.025, 22.766), (1064, 1080, 39.086, 22.431), (1076, 1100, 38.952, 21.902),
                  (1089, 1120, 39.154, 21.467), (1101, 1140, 39.260, 21.022), (1113, 1160, 39.520, 20.632),
                  (1135, 1180, 40.171, 20.232), (1163, 1200, 40.794, 19.709), (1176, 1220, 41.027, 19.249),
                  (1193, 1240, 41.220, 18.679), (1212, 1260, 41.590, 18.065), (1235, 1280, 42.322, 17.418),
                  (1267, 1300, 42.754, 16.423), (1329, 1320, 42.899, 14.636)]
ARAB_IC = 240                      # 150 px ile kıyı yamacı 1,7 kata kadar geriliyordu (dikine çizgiler); 240 ile en çok 1,35
HIND_NORMAL = (0.72, -0.69)
HIND_IC = 180
# Halka ada (7; lagünü lagun_doldur.py ile karaya döndü): Baja karşılığında kaynağın çoğu deniz olduğu için ada düz dolgu
# alıyordu. Karşılık Sokotra: ölçü (hedef 211 × 73 km, Sokotra yaklaşık 130 × 45 km) ve uzunluk/genişlik oranı (2,9) aynı;
# Hajhir dağları (1500 m) adanın ortasına düşer. Uzun eksen hedefte kuzeybatı/güneydoğu; ölçek 2,0 (kaynağın en dolu kesimi).
SOKOTRA = {
    "ad": "Sokotra", "kutu": (52.6, 55.0, 11.9, 13.0), "z": 7, "parca": {"7"}, "oncelik": 6.0, "yumusak_km": 12, "etiket": [], "bukme_kat": 0.0,
    "benzerlik": (1165.8, 1274.2, 53.87, 12.50, 133.0, 2.0, False),   # Sokotra doğusu hedefte kuzeybatıya; dolgu payı 0,18
    "pencere": (2370, 2480, 2165, 2260),   # maske çerçevesi y0, y1, x0, x1
    "bolge": [(1130, 1240), (1205, 1240), (1205, 1310), (1130, 1310)],   # yalnız eşleme çapaları için
}
# Bileşiğe karşılık olarak girmez: bileşiğin ±40 km'lik ağırlık kıvrımı ve alan bükmesi bu küçük adada ağırlığı komşu karaya
# kaydırıyordu (örnekleme denize düşüp dolgu payı 1,0 çıktı). Bileşikten sonra yalnız adanın kendisine uygulanır.
# 3'ün doğu kolu (parça 7; sahibin isteği "Baja kolunu da düzelt"): benzer'deki Baja karşılığı yalnız dört noktayla ve bileşiğin
# ±40 km'lik kıvrımlarıyla eşlendiği için 60 ile 290 km genişliğindeki kolda örnekleme çoğunlukla denize düşüyordu (dolgu payı
# 0,8 ile 0,96; düz kol). Kolun orta hattı (maske çerçevesi) Baja'nın omurgasına (DEM'den, her enlemde yarımada kara kesitinin
# ortası) yay uzunluğuyla bağlanır; hedefte kuzey (kanal) Körfez kıyısına, güney açık okyanusa Pasifik kıyısına düşer. Ölçek
# iki yönde aynı (uzunluk oranı). Bileşikten sonra yalnız kola uygulanır; kökte (x 1940 ile 2010; daha batıda eşleme Vizcaíno körfezinin kıyısını karanın içine taşıyor) mevcut araziye geçer.
BAJA_KOL = {
    # hedef: (x, orta y, yarı genişlik km) maske çerçevesinde, sütun kesitlerinden
    "hedef": [(1940, 2335, 144), (1960, 2377, 102), (1980, 2386, 97), (2000, 2398, 90), (2020, 2402, 92), (2040, 2412, 82),
              (2060, 2424, 56), (2080, 2432, 57), (2100, 2435, 30), (2120, 2434, 27), (2140, 2428, 26), (2160, 2428, 16),
              (2178, 2430, 6)],
    # omurga: (boylam, enlem, yarı genişlik km) DEM'de her enlemde yarımada kara kesitinin ortası ve yarısı (doğu batı kesit)
    "omurga": [(-113.17, 27.5, 84), (-112.99, 27.0, 96), (-112.19, 26.5, 72), (-111.78, 26.0, 43), (-111.57, 25.5, 54),
               (-111.43, 25.0, 68), (-111.17, 24.5, 46), (-110.37, 24.0, 55), (-109.89, 23.5, 41), (-109.91, 23.0, 18)],
    "egik": 0.75,            # yarımada eksene yaklaşık 40° eğik: doğu batı kesiti gerçek genişliğin yaklaşık 1/0,75 katı
    "kutu": (-117.0, -107.5, 21.5, 30.5), "z": 7, "kok_x": (1940, 2010), "kesir": (-1.25, -0.85, -0.45, 0.0, 0.45, 0.85, 1.25),
    "oran": (0.5, 1.1),      # enine kaynak km / hedef km sınırları
    "etkin": False,          # yerini APENIN aldı (sahibin isteği: sırt merkezden, Apeninler)
}


def serit_karsilik(hedef, omurga, egik, kesir, oran, ad, kutu, z, n=24):
    """Hedef orta hattı (maske px x, y, yarı genişlik km) ile kaynak omurgasını (boylam, enlem, yarı genişlik km) yay
    uzunluğuyla eşleyen karşılık (yalnız denetim noktaları); her kesitte enine oran = kaynak / hedef genişlik (sınırlı)."""
    h = np.array(hedef, float); o = np.array(omurga, float)
    la0 = float(o[:, 1].mean()); cl = np.cos(np.radians(la0))
    hk = h[:, :2] / 1.904 * B.O.KM_PX
    ok = np.stack([o[:, 0] * 111.32 * cl, o[:, 1] * 110.6], 1)
    def yeniden(p, w, n):
        t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; u = np.linspace(0, t[-1], n)
        return np.stack([np.interp(u, t, p[:, 0]), np.interp(u, t, p[:, 1])], 1), np.interp(u, t, w), t[-1]
    hp, wh, Lh = yeniden(hk, h[:, 2], n); kp, wk, Lk = yeniden(ok, o[:, 2] * egik, n)
    def birim(p):
        t = np.gradient(p, axis=0); return t / np.hypot(*t.T)[:, None]
    th = birim(hp); tk = birim(kp)
    nh = np.stack([th[:, 1], -th[:, 0]], 1)        # görüntüde (y aşağı) ilerlemenin solu
    nk = np.stack([-tk[:, 1], tk[:, 0]], 1)        # kaynakta (y yukarı) ilerlemenin solu
    r = np.clip(wk / np.maximum(wh, 1), *oran)
    nokta = []
    for f in kesir:
        T = (hp + nh * (f * wh)[:, None]) / B.O.KM_PX; S = kp + nk * (f * wh * r)[:, None]
        nokta += [(float(a), float(b), float(c / (111.32 * cl)), float(e / 110.6)) for (a, b), (c, e) in zip(T, S)]
    bx = hk[:, 0] / B.O.KM_PX; by = hk[:, 1] / B.O.KM_PX
    return {"ad": ad, "kutu": kutu, "z": z, "parca": {"7"}, "etiket": [], "nokta": nokta,
            "bolge": [(bx.min(), by.min()), (bx.max(), by.min()), (bx.max(), by.max()), (bx.min(), by.max())],
            "boy_orani": Lh / Lk, "enine": r}


def baja_kol_karsilik(n=24):
    """BAJA_KOL → benzer.ornekle için karşılık."""
    return serit_karsilik(BAJA_KOL["hedef"], BAJA_KOL["omurga"], BAJA_KOL["egik"], BAJA_KOL["kesir"], BAJA_KOL["oran"],
                          "BajaKol", BAJA_KOL["kutu"], BAJA_KOL["z"], n)


# Uzun Yarımada (parça 7, Sarı'nın doğusu; sahibin isteği "sırtını merkezinden uzanacak şekilde Apeninler ile değiştir"):
# eski sırt kuzey kıyıya yakın tepeler ve kolda Baja sıradağıydı (Baja'da da sıra Körfez kıyısına yakındır). Yeni sırt yarımadanın
# orta hattı boyunca kökten uca Apeninler: orta hat parça 7'nin dikey kesitlerinin ortası (yumuşatılmış), omurga Apenin
# doruk hattı (Ligurya'nın Po yanından Aspromonte'ye). Hedefte kuzey (kanal) Adriyatik yanına düşer. Enine oran 0,75 ile 1,15
# arasında: geniş tabanda Apeninler doğal genişliğinde ortada kalır, iki yanında eski arazi ova olarak sürer. Kaynakta deniz
# olan yerde (İtalya'nın kıyı dışı) eski arazi kalır; eski sırtın kabartısı yarımadanın tamamında ESKI_SIRT_KAT ile bastırılır.
APENIN = {
    "omurga": [(9.6, 44.55, 100), (10.3, 44.35, 100), (11.0, 44.1, 100), (11.7, 43.85, 105), (12.3, 43.55, 110),
               (12.9, 43.1, 110), (13.3, 42.75, 100), (13.7, 42.4, 95), (14.1, 42.05, 95), (14.5, 41.6, 100),
               (15.0, 41.1, 110), (15.5, 40.6, 110), (15.85, 40.2, 70), (16.15, 39.85, 40), (16.45, 39.35, 35),
               (16.3, 38.85, 22), (16.0, 38.35, 25)],
    "kutu": (8.6, 17.6, 37.95, 44.75), "z": 7, "egik": 1.0, "oran": (0.75, 1.15),   # 44,75°K üstü (Po ovası, Alpler) dışarıda
    "kesir": (-1.2, -0.8, -0.4, 0.0, 0.4, 0.8, 1.2), "kok_x": (1735, 1775), "bastir_x": (1680, 1740), "adim": 20, "yumusat": 5, "bas_x": 1745,   # baş, Alpler yayının ucu
    "eski_sirt_esik": 200.0, "eski_sirt_kat": 0.3,
}


def yarimada7(kara):
    """Parça 7'nin halka ada dışındaki ana bileşeni (maske çerçevesi)."""
    lab, adlar = B.parca_etiket(*kara.shape)
    _, (ii, jj) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
    p7 = kara & (lab[ii, jj] == adlar.index("7") + 1)
    y0, y1, x0, x1 = SOKOTRA["pencere"]
    p7[y0:y1, x0:x1] = False
    l, n = ndimage.label(p7)
    return l == int(np.argmax(ndimage.sum(p7, l, range(1, n + 1)))) + 1


def apenin_hedef(p7):
    """Orta hat: dikey kesitlerin ortası ve yarı genişliği (km), kökten uca; merkezler kayan ortalamayla yumuşatılır."""
    xs = np.nonzero(p7.any(0))[0]
    h = []
    for x in range(int(xs.min()) + 6, int(xs.max()) - 2, APENIN["adim"]):
        ys = np.nonzero(p7[:, x])[0]
        h.append((x, (ys.min() + ys.max()) / 2, max((ys.max() - ys.min()) / 2 * 2.1, 8.0)))
    h.append((int(xs.max()), h[-1][1], 5.0))
    h = np.array(h, float)
    k = APENIN["yumusat"]; p = np.pad(h[:, 1], k // 2, mode="edge")
    h[:, 1] = np.convolve(p, np.ones(k) / k, mode="valid")
    return [tuple(map(float, r)) for r in h]


def apenin_sirt(z, kara, s):
    p7 = yarimada7(kara)
    hedef = apenin_hedef(p7)
    hedef = [h for h in hedef if h[0] >= APENIN.get("bas_x", 0)]
    k = serit_karsilik(hedef, APENIN["omurga"], APENIN["egik"], APENIN["kesir"], APENIN["oran"], "Apenin",
                       APENIN["kutu"], APENIN["z"])
    a, b = APENIN["kok_x"]
    u = np.clip((np.arange(kara.shape[1]) - a) / (b - a), 0, 1)[None, :]
    u = u * u * (3 - 2 * u)
    bolge = ndimage.gaussian_filter((p7 * u).astype(np.float32), 5.0) * kara            # komşu parçalara yumuşak geçiş
    a2, b2 = APENIN["bastir_x"]
    u2 = np.clip((np.arange(kara.shape[1]) - a2) / (b2 - a2), 0, 1)[None, :]
    bastir = ndimage.gaussian_filter((p7 * u2 * u2 * (3 - 2 * u2)).astype(np.float32), 5.0) * kara
    alan = (bolge > 1e-3) | (bastir > 1e-3)
    A, deniz = B.ornekle(k, *z.shape, s, alan.astype(np.float32), {}, None)
    kara_k = np.clip(1 - ndimage.gaussian_filter(deniz.astype(np.float32), 3.0) * 1.3, 0, 1)   # kaynak kara payı
    e, kat = APENIN["eski_sirt_esik"], APENIN["eski_sirt_kat"]
    zb = np.where(z > e, e + (z - e) * kat, z)                                          # eski sırt bastırılır
    zb = z * (1 - bastir) + zb * bastir
    W = bolge * kara_k
    m = p7 & (u >= 1)
    print("apenin: orta hat", len(hedef), "nokta, boy oranı", round(float(k["boy_orani"]), 3), "enine", k["enine"].round(2).tolist(),
          flush=True)
    print("apenin: kaynakta dolgu payı", round(float(deniz[m].mean()), 3), "ortanca/p90 önce", np.percentile(z[m], [50, 90]).round(),
          "sonra", np.percentile((zb * (1 - W) + A * W)[m], [50, 90]).round(), "en yüksek", round(float(A[m].max())), flush=True)
    z = np.where(alan, np.maximum(zb * (1 - W) + A * W, 1.0), z).astype(np.float32)
    return z, bolge


# Çarpışma sırası (sahibin isteği: "aynı yarımadanın çarpması sonucu yükselmiş bağlantılı bir sıra"; "Apenin Alpler olayı gibi"):
# yarımada köküyle anakaraya çarptığı yerde, Apeninlerle kesintisiz yükselen yay; yayın içi (Po ovası karşılığı) alçak kalır. Karşılığı Adriya'nın Avrupa'ya
# çarpmasıyla yükselen Batı Alpler yayı (Ligurya Alpleri, Deniz Alpleri, Kotiyen, Graya, Mont Blanc); yay İtalya'daki gibi Po
# ovasına (burada koyun güneyindeki alçak kuşak) içbükey. "Küçük": yükseklik CARPAN ile, yarı genişlik yaklaşık 55 km.
# Yalnız yükseltir (mevcut arazinin üstüne çıkar); uçlarda incelir.
CARPISMA = {
    # Sahibin ikinci çizimi (11 Aralık, "çarpışma yönüne uygun olmalı"): yarımada batıya doğru ilerleyip Sarı önülkesine çarpar.
    # Kuşak, çarpan kütlenin burnunu at nalı gibi sarar; batıya dışbükey. Kuzey kol koyun güneybatı kıyısındaki eski sırttan
    # başlar, batıdaki cephe kuzey güney uzanır (çarpışma yönüne dik, en yüksek kesim), güney kol doğuya dönüp Apeninlere bağlanır.
    # İçerisi Po ovası gibi alçak ön havza kalır. Kaynak: İtalya'da Adria'nın kuzeye itmesiyle oluşan yay, 90° döndürülmüş hali:
    # Dinaridlerin kuzey ucu, Doğu Alpler, Orta Alpler (cephe), Batı Alpler, Deniz ve Ligurya Alpleri, Ligurya Apeninleri.
    "cizgi": [(1795, 2205), (1755, 2195), (1718, 2178), (1688, 2150), (1660, 2118), (1628, 2097), (1597, 2103),
              (1578, 2138), (1571, 2188), (1578, 2240), (1596, 2281), (1626, 2308), (1666, 2318), (1708, 2309),
              (1748, 2292), (1785, 2283), (1815, 2290)],
    "yari_km": 60.0,
    "omurga": [(15.40, 45.60, 70), (14.50, 46.45, 80), (13.20, 46.80, 100), (12.00, 47.00, 110), (10.80, 46.75, 110),
               (9.60, 46.50, 100), (8.30, 46.30, 90), (7.30, 45.95, 85), (6.90, 45.55, 85), (6.95, 45.10, 85),
               (7.05, 44.70, 80), (7.20, 44.30, 70), (7.55, 44.15, 60), (8.10, 44.20, 60), (8.70, 44.45, 70),
               (9.30, 44.55, 90)],
    "kutu": (5.6, 16.4, 43.6, 47.9), "z": 7, "oran": (0.8, 1.15),
    # boy boyunca çarpan (t, kat) ve doğrultuya bağlı çarpan: hat çarpışma yönüne (batı) dik uzandıkça tam, paralel uzandıkça az
    "carpan": ((0.0, 0.6), (0.25, 0.78), (1.0, 0.78)), "cephe": (0.6, 1.0),   # ilk istek "küçük": gerçek Alplerin yaklaşık %78i
    "kesir": (-1.6, -1.0, -0.5, 0.0, 0.5, 1.0, 1.6), "uc_bas": 0.10, "uc_son": 0.12,
    "bel": (0.80, 0.90, 600.0, 30.0),   # Ligurya eşiği: t başlangıç, t tam, ek yükseklik m, yarı genişlik km
}


def carpisma_sirt(z, kara, s):
    from scipy.spatial import cKDTree
    g = CARPISMA
    c = np.array(g["cizgi"], float)
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    u = np.linspace(0, t[-1], 400)
    pts = np.stack([np.interp(u, t, c[:, 0]), np.interp(u, t, c[:, 1])], 1)
    hedef = [(float(x), float(y), g["yari_km"]) for x, y in c]
    k = serit_karsilik(hedef, g["omurga"], 1.0, g["kesir"], g["oran"], "Carpisma", g["kutu"], g["z"])
    k["parca"] = {"5", "7"}
    r0, r1 = int(c[:, 1].min()) - 80, int(c[:, 1].max()) + 80
    c0, c1 = int(c[:, 0].min()) - 80, int(c[:, 0].max()) + 80
    yy, xx = np.mgrid[r0:r1, c0:c1]
    d, i = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1))
    d = d.reshape(xx.shape) * 2.1; tt = (i / (len(pts) - 1)).reshape(xx.shape)
    b = np.clip((1 - tt) / g["uc_son"], 0, 1)
    a = np.clip(tt / g["uc_bas"], 0, 1)
    uc = (a * a * (3 - 2 * a)) * (b * b * (3 - 2 * b))
    W = np.zeros(z.shape, np.float32)
    W[r0:r1, c0:c1] = np.exp(-(d / g["yari_km"]) ** 2) * uc
    W *= kara
    A, deniz = B.ornekle(k, *z.shape, s, (W > 1e-3).astype(np.float32), {}, None)
    cp = np.array(g["carpan"], float)
    Tt = np.zeros(z.shape, np.float32); Tt[r0:r1, c0:c1] = tt
    tg = np.gradient(pts, axis=0); tg /= np.hypot(*tg.T)[:, None] + 1e-9
    ty = ndimage.gaussian_filter1d(np.abs(tg[:, 1]), 12)                     # 1: kuzey güney (çarpışmaya dik), 0: doğu batı
    Ty = np.zeros(z.shape, np.float32); Ty[r0:r1, c0:c1] = ty[i.reshape(xx.shape)]
    A = A * np.interp(Tt, cp[:, 0], cp[:, 1]) * (g["cephe"][0] + (g["cephe"][1] - g["cephe"][0]) * Ty)
    # Bel (Liguria eşiği): kaynakta sırt dar ve denize yakın, Alpler ile Apeninler arası sönük kalıyordu; eksene yakın
    # yumuşak bir taban eklenir, doku A'dan gelir. Yalnız hattın son yarısında (Apenin köküne yaklaşırken) etkin.
    D = np.full(z.shape, 1e9, np.float32); D[r0:r1, c0:c1] = d
    h = np.clip((Tt - g["bel"][0]) / (g["bel"][1] - g["bel"][0]), 0, 1)
    A = A + g["bel"][2] * np.exp(-(D / g["bel"][3]) ** 2) * h * h * (3 - 2 * h)
    m = W > 0.5
    print("çarpışma sırası: kaynakta dolgu payı", round(float(deniz[m].mean()), 3), "ortanca/p90 önce",
          np.percentile(z[m], [50, 90]).round(), "sonra", np.percentile(np.maximum(z, A)[m], [50, 90]).round(),
          "en yüksek", round(float(A[m].max())), flush=True)
    z = np.where(kara, z + W * np.maximum(A - z, 0), z).astype(np.float32)
    return z, W


# Kaynak Sırası'nın güney kolu (sahibin isteği, 11 Aralık): birleşme noktasından dümdüz güneye inmek yerine güneybatıya kıvrılarak
# iç denizin kuzey kıyısına iner (sahibin çizdiği yay). 2000 px çerçevesi. Kafkas dokusu yeni hat boyunca aynı sırayla örneklenir.
# İkinci istek (11 Aralık): kol denize ulaşmaz; doğusundaki platonun kenarını biraz güneye geçtikten sonra incelerek biter.
# Üçüncü istek: biraz daha güneybatıya, sahibin çizdiği noktaya (836, 504) kadar uzar; yine incelerek biter.
KAYNAK_GUNEY_HAT = [(958, 368), (941, 408), (922, 440), (895, 467), (868, 483), (848, 496), (836, 504)]
# Güney kol ucuna doğru incelir (sahibin isteği, 11 Aralık): hattın ilk %30'unda tam genişlik, uca doğru genişlik %30'a iner;
# eksendeki doruk yüksekliği korunur, Kafkas dokusu yana doğru sıkıştırılır (kesilmez).
KAYNAK_INCEL = {"bas": 0.30, "en_dar": 0.30, "son_bas": 0.72, "son_kalan": 0.08}   # son %28: yükseklik de söner

# Kaynakta gerçek veri olmayan yerler (deniz ya da kaynak kutusunun dışı) yansıtma dolgusuyla doluyordu; dolgu düz dikiş çizgileri
# ve sürtülmüş doku bırakıyordu (sahibin işaretlediği bozulmalar, 11 Aralık). Kutular gerçek karaya genişletilir:
#   Sibirya güneye 36°K'ye (2'nin doğu kıyısı Moğolistan ve Ordos'a düşüyordu), Mor kuzeye 43°K'ye (doğu ucu).
KUTU_GENIS = {"Sibirya": (60, 140, 36, 78), "Mor": (62, 100, 24, 43)}
# 2'nin kuzey kıyısı (Boz Kalkan'ın batısı): hiçbir karşılığın bölgesine girmiyordu, birkaç karşılığın bulanık karışımıyla
# doluyordu; Tarım'ın büyütülmüş Cungarya yelpazeleri de çapraz sürtülme gibi görünüyordu. Orta Sibirya platosu dokusuyla dolar.
# 2'nin doğu kıyısı ve Mor'un doğu ucu: Sibirya karşılığı burada Gobi ve Tengger kum tepelerine düşüyordu (çizgi çizgi doku),
# Mor'un ucundaki kıyı hiçbir karşılığa girmiyordu (bulanık karışım). Yerine Sihote-Alin ve Primorye kıyısı, kuzeydoğu Kore kıyısına
# kadar: kıyı noktaları yay uzunluğuyla eşlendi (hedef kıyıdan 10 px, kaynak kıyıdan yaklaşık 30 km içeride).
DOGU_KIYI = {
    "ad": "DoguKiyi", "kutu": (126, 143, 39, 52), "parca": {"2", "3", "serit"}, "oncelik": 3.0, "yumusak_km": 45, "etiket": [],
    "nokta": [(1897, 262, 139.95, 49.1), (1934, 300, 138.82, 47.9), (1964, 340, 137.78, 46.81), (1984, 420, 136.07, 45.05),
              (1988, 500, 134.04, 43.6), (1981, 540, 132.85, 43.0), (1910, 580, 130.13, 42.44), (1920, 620, 129.45, 41.5)],
    "bolge": [(1740, 300), (1790, 260), (1880, 215), (1960, 240), (2000, 300), (2000, 700), (1925, 710), (1895, 650), (1850, 570),
              (1780, 450)],
}
# İç denizin kuzey kıyısı, Kaynak Sırası'nın ucu ile yağmur seti yarımadası arası (sahibin isteği, 11 Aralık: kıyı ovası geniş
# olsun; şablonla biçimlenen plato yamacı yapmacık durdu). Gerçek karşılık: Asir ve Yemen'in Kızıldeniz kıyısı. 2000 ile 3000 m
# plato, vadilerle parçalanmış basamak, 30 ile 60 km genişliğinde Tihame ovası. Kıyı noktaları yay uzunluğuyla eşlendi;
# 100 km ve 240 km içerideki noktalar kaynağın kıyıya dik iç yönüne. Bu bölgede kiyi_gercek.py şablon uygulamaz.
BASAMAK = {
    "ad": "Yemen", "kutu": (38, 47, 12, 22), "carpan": 0.9, "parca": {"2"}, "bolge": [(0, 0)],
    "kiyi": [((800, 527), (40.2, 20.0)), ((850, 532), (41.105, 18.733)), ((890, 556), (41.97, 17.59)),
             ((930, 566), (42.557, 16.515)), ((970, 564), (42.826, 15.361)), ((1010, 567), (43.067, 14.206)),
             ((1030, 572), (43.2, 13.6))],
    # batı sınırı Kaynak Sırası'nın ucunun doğusu (sıra kısaldıktan sonra batıdaki kıyı sahibin platosuyla kalır)
    "alan": [(858, 505), (900, 505), (1035, 520), (1040, 600), (850, 600), (842, 545)],
    # Basamak eteği kıyıya paralel düz bir çizgi olmasın (sahibin isteği): kıyı kuşağı (yaklaşık 50 km) kıyı boyunca değişen bir
    # çarpanla (f: hedef km başına kaynak km) dikine esner; f < 1 ova geniş, f > 1 dağ kıyıya yakın. Noktalar (x, f), 2000 px çerçevesi: batıda dağ kıyıya
    # iner (Kaynak eteği), doğuya doğru geniş ova girintileri ile denize yaklaşan dağ çıkıntıları sırayla gelir.
    "kivrim_nokta": [(790, 1.0), (835, 1.3), (870, 0.45), (900, 0.6), (925, 1.9), (950, 1.2), (980, 0.4), (1005, 0.7), (1030, 1.6),
                     (1045, 1.0)],
    "kivrim_derinlik_px": 20.0,
    # Batı uç: basamak Kaynak Sırası'nın eteğine bağlansın; x 850'den batıya basamak kıyıya doğru en çok 14 px çekilir ve sıranın
    # yüksekliği (taban haritasındaki) korunur.
    "bati_x": (850.0, 790.0), "bati_cek_px": 0.0,     # Kaynak Sırası artık denize inmiyor: batı uç çekilmez
    "sira_koru": [],   # sıra artık bu bölgeye girmiyor; eski dikdörtgen koruma alanı blok bırakıyordu
}
# Kaynak Sırası'nın ucu ile plato kenarı arasındaki eşik (sahibin isteği, 11 Aralık: yağmur kaçmasın). Sıranın ucundan doğu
# kuzeydoğuya, platonun basamak kenarına bağlanan kısa bir sırt; doku sıranın kendi karşılığından (Kafkas orta kesimi).
# 2000 px çerçevesi; kaynak noktaları yaklaşık aynı ölçekte Büyük Kafkas sırtı boyunca.
BAGLANTI = {
    "etkin": False,   # sahip istemedi (ekstra sıra gibi durdu); yerine plato köprüsü (PLATO_KOPRU)
    "cizgi": [(856, 499), (868, 500), (886, 494), (906, 487)],
    "kaynak": [(42.0, 43.3), (42.5, 43.2), (43.3, 43.0), (44.2, 42.75)],
    "kabarti": 550.0, "yari_km": 22.0, "taban": 1900.0, "taban_km": 11.0, "serit_km": 42.0, "dogu_sonum": 0.35, "bati_sonum": 0.2,
}
# Kaynak Sırası'nın ucu ile doğudaki plato arasındaki boğaz (500 ile 900 m) plato kenarı düzeyine kaldırılır; yeni sıra eklenmez,
# yerin kendi dokusu korunur: yumuşatılmış yüzey plato kenarı düzeyine (yaklaşık 1500 m) dolar, ince doku üstüne eklenir;
# zaten yüksek olan yer kaldırılmaz. Sahibin isteği, 11 Aralık.
PLATO_KOPRU = {"cokgen": [(854, 487), (866, 485), (885, 492), (893, 505), (889, 519), (868, 523), (857, 515), (851, 501)],
               "duzey": 1500.0, "c": 0.5, "yumusak_px": 4.0}   # düzeyin altındaki yer düzeye dolar; yüksek yer değişmez
SIBIRYA_BOLGE = [(1550, 0), (2000, 0), (2000, 250), (1880, 215), (1790, 260), (1740, 300), (1700, 150)]
SIBIRYA_KUZEY_BOLGE = [(1080, 0), (1560, 0), (1560, 25), (1460, 45), (1400, 62), (1330, 80), (1290, 100), (1270, 130),
                       (1240, 170), (1150, 170), (1080, 120)]


def maske_cercevesi(yol16):
    """Merak 16k haritası → maske çerçevesi (harita_son.py ile aynı kayıt). Döner: kara (bool), yükseklik (m), (y16, x16)."""
    g = np.asarray(Image.open(yol16)).astype(np.int32); H, W = g.shape
    m16 = coz(g)
    v = json.load(open("merak/v2_olcek.json")); c0, r0 = v["kita_kutusu_px"][:2]; ksy, ksx, koy, kox = v["kayit"]
    s, sy, ox, oy = json.load(open("merak/birlesik_olcek.json"))["kayit"]
    kt0 = np.asarray(Image.open("maske.png").convert("L")) > 127
    ny, nx = kt0.shape
    my, mx = np.mgrid[0:ny, 0:nx].astype(np.float64)
    ky, kx = (my - koy) / ksy, (mx - kox) / ksx
    y8, x8 = (ky + r0 - oy) / sy, (kx + c0 - ox) / s
    y16, x16 = (y8 + 0.5) * H / 3859 - 0.5, (x8 + 0.5) * W / 8000 - 0.5
    kt = ndimage.map_coordinates((m16 > 0).astype(np.float32), [y16, x16], order=1, mode="nearest") > 0.5
    zt = ndimage.map_coordinates(m16, [y16, x16], order=1, mode="nearest").astype(np.float32)
    return kt, zt, (y16, x16), (H, W)


def taban(yol16):
    kt, _, _, _ = maske_cercevesi(yol16)
    Image.fromarray(kt.astype(np.uint8) * 255).save("cikti/gercek_maske.png")
    print("kara hücresi", int(kt.sum()), "eski maskeyle fark", int((kt ^ (np.asarray(Image.open("maske.png").convert("L")) > 127)).sum()))
    eski = B.parca_etiket
    def parca_etiket(ny, nx):                      # parçalar eski maskeden; yeni kara en yakın parçaya katılır
        lab, adlar = eski(ny, nx)
        bos = kt & (lab == 0)
        _, (ii, jj) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
        lab = np.where(bos, lab[ii, jj], lab)
        return np.where(kt, lab, 0).astype(lab.dtype), adlar
    B.parca_etiket = parca_etiket
    B.MASKE = "cikti/gercek_maske.png"
    B.KIYI_RAMPA = False
    B.CIKTI_AD = "gercek_taban"
    g = B.SIRT_GUNEY
    eski_kay = np.array([p[2:] for p in g["karsilik"]["nokta"]], float)
    yeni = np.array(KAYNAK_GUNEY_HAT, float)
    t_y = np.r_[0, np.cumsum(np.hypot(*np.diff(yeni, axis=0).T))]; t_y /= t_y[-1]
    t_e = np.linspace(0, 1, len(eski_kay))
    kay = np.stack([np.interp(t_y, t_e, eski_kay[:, 0]), np.interp(t_y, t_e, eski_kay[:, 1])], 1)
    g["cizgi"] = KAYNAK_GUNEY_HAT
    g["karsilik"]["nokta"] = [(float(x), float(y), float(lo), float(la)) for (x, y), (lo, la) in zip(yeni, kay)]
    eski_ornekle = B.ornekle
    def ornekle(k, ny, nx, s, maske_w, kaynaklar, bukme=None):
        z, deniz = eski_ornekle(k, ny, nx, s, maske_w, kaynaklar, bukme)
        m = maske_w > 0.3
        if m.any() and maske_w.max() <= 10:
            print(f"  {k['ad']}: kaynakta dolgu payı {float((deniz * maske_w)[m].sum() / maske_w[m].sum()):.3f}", flush=True)
        if k["ad"] != "Ege":
            return z, deniz
        zb, _ = eski_ornekle(BALKAN, ny, nx, s, maske_w, kaynaklar, None)
        w = np.clip(ndimage.gaussian_filter(deniz.astype(np.float32), 10 * s / 2) * 1.4, 0, 1)   # yaklaşık 20 km geçiş
        w = np.where(maske_w > 1e-3, w, 0)
        print("ada 6: Balkan dokusu alan payı", round(float((w * (maske_w > 0.5)).sum() / max((maske_w > 0.5).sum(), 1)), 3))
        return (z * ADA_CARPAN * (1 - w) + zb * w).astype(np.float32), deniz * 0
    B.ornekle = ornekle
    for k in B.KARSILIK:
        if k["ad"] in KUTU_GENIS:
            k["kutu"] = KUTU_GENIS[k["ad"]]
        if k["ad"] == "Sibirya":
            k["bolge"] = SIBIRYA_BOLGE
        if k["ad"] == "Hindistan":
            ileri0, _ = B.esleme(k)
            nr = np.array(HIND_NORMAL)
            ic = np.array([(x, y) for x, y, _, _ in HINDISTAN_KIYI], float) + HIND_IC * nr
            ic_ll = ileri0(ic)
            k["nokta"] = [tuple(map(float, p)) for p in HINDISTAN_KIYI] + \
                         [(float(a), float(b), float(c), float(d)) for (a, b), (c, d) in zip(ic, ic_ll)]
    Y = B.YARIMADA
    Y["z"] = 7                                   # z=6'da (2,4 km) Tihama vadileri bulanık dikine şeritlere dönüşüyordu
    ileri0, _ = B.esleme(Y)
    ic = np.array([(x, y) for x, y, _, _ in ARABISTAN_KIYI], float) + ARAB_IC * np.array(HIND_NORMAL)
    eski_n = [p for p in Y["nokta"] if p[:2] != (1050, 1012)]
    ic = np.array([p for p in ic if min(np.hypot(p[0] - q[0], p[1] - q[1]) for q in eski_n) > 25])
    Y["nokta"] = eski_n + [tuple(map(float, p)) for p in ARABISTAN_KIYI] + \
                 [(float(a), float(b), float(c), float(d)) for (a, b), (c, d) in zip(ic, ileri0(ic))]
    B.KARSILIK.append(DOGU_KIYI)
    import copy
    sk = copy.deepcopy([q for q in B.KARSILIK if q["ad"] == "Sibirya"][0])
    sk.update({"bolge": SIBIRYA_KUZEY_BOLGE, "oncelik": 4.0, "yumusak_km": 35, "etiket": [], "parca": {"2", "serit"}})
    B.KARSILIK.append(sk)
    B.sirt_guney = sirt_guney_incelen
    dogu_mor_duzelt()
    B.bilesik()
    import shutil
    shutil.copy("cikti/gercek_taban_z.npy", "cikti/gercek_taban_ham_z.npy")
    basamak()


def basamak():
    """cikti/gercek_taban_ham_z.npy → BASAMAK bölgesinde Yemen kıyı dokusu → cikti/gercek_taban_z.npy, ağırlık cikti/gercek_basamak_w.npy."""
    from PIL import ImageDraw
    z = np.load("cikti/gercek_taban_ham_z.npy"); kara = z > 0; ny, nx = z.shape; s = nx / B.O.GEN
    k = dict(BASAMAK)
    n = []
    for (x, y), (lo, la) in k["kiyi"]:
        n += [(x, y, lo, la), (x, y - 25, lo + 0.66, la + 0.36), (x, y - 60, lo + 1.58, la + 0.87)]
    k["nokta"] = n
    im = Image.new("F", (nx, ny), 0.0)
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in k["alan"]], fill=1.0)
    W = ndimage.gaussian_filter(np.asarray(im), 12.0) * kara
    # kıvrım: hedefte kuzey güney yönünde örnekleme kayması (2000 px çerçevesinde px)
    dk = ndimage.distance_transform_edt(kara) / s                                    # kıyıdan uzaklık, 2000 px
    rng = np.random.default_rng(77)
    xo = np.arange(nx) / s
    kn = np.array(k["kivrim_nokta"], float)
    from scipy.interpolate import PchipInterpolator
    f = np.exp(PchipInterpolator(kn[:, 0], np.log(kn[:, 1]), extrapolate=False)(np.clip(xo, kn[0, 0], kn[-1, 0])))
    x0, x1 = k["bati_x"]; u = np.clip((x0 - xo) / (x0 - x1), 0, 1); bati = -k["bati_cek_px"] * u * u * (3 - 2 * u)
    dmin = k["kivrim_derinlik_px"] * (1 - np.exp(-dk / k["kivrim_derinlik_px"]))     # yalnız kıyı kuşağı esner; içerisi kayar
    DY = ((1 - f[None, :]) * dmin + bati[None, :] * np.clip(dk / 4.0, 0.3, 1)).astype(np.float32)
    A, deniz = B.ornekle(k, ny, nx, s, (W > 1e-3).astype(np.float32), {}, (np.zeros_like(DY), DY))
    im2 = Image.new("F", (nx, ny), 0.0)
    if k["sira_koru"]:
        ImageDraw.Draw(im2).polygon([(x * s, y * s) for x, y in k["sira_koru"]], fill=1.0)
    Wk = ndimage.gaussian_filter(np.asarray(im2), 8.0)
    A = np.maximum(A, z * Wk)
    m = W > 0.5
    print("basamak: kaynakta dolgu payı", round(float(deniz[m].mean()), 3), "ortanca/p90 önce", np.percentile(z[m], [50, 90]).round(),
          "sonra", np.percentile(A[m], [50, 90]).round(), flush=True)
    z = np.where(kara, np.maximum(z * (1 - W) + A * W, 1.0), z).astype(np.float32)
    if BAGLANTI.get("etkin", True):
        z = baglanti(z, kara, s)
    z = plato_kopru(z, kara, s)
    if BAJA_KOL.get("etkin", True):
        z, Wb = baja_kol(z, kara, s)
        W = np.maximum(W, Wb)
    z, Wa = apenin_sirt(z, kara, s)
    W = np.maximum(W, Wa)
    z, Wc = carpisma_sirt(z, kara, s)
    W = np.maximum(W, Wc)
    z, Ws = sokotra_ada(z, kara, s)
    W = np.maximum(W, Ws)
    np.save("cikti/gercek_taban_z.npy", z)
    np.save("cikti/gercek_basamak_w.npy", W.astype(np.float32))


def baja_kol(z, kara, s):
    """Parça 7'nin kolu: BAJA_KOL eşlemesiyle Baja dokusu; kökte kok_x boyunca mevcut araziye geçiş, kıyıda 2 hücrelik geçiş."""
    lab, adlar = B.parca_etiket(*kara.shape)
    _, (ii, jj) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
    p7 = kara & (lab[ii, jj] == adlar.index("7") + 1)
    y0, y1, x0, x1 = SOKOTRA["pencere"]
    p7[y0:y1, x0:x1] = False
    l, n = ndimage.label(p7)
    p7 = l == int(np.argmax(ndimage.sum(p7, l, range(1, n + 1)))) + 1
    a, b = BAJA_KOL["kok_x"]
    u = np.clip((np.arange(kara.shape[1]) - a) / (b - a), 0, 1)[None, :]
    kol = p7 & (u > 0)
    W = (ndimage.gaussian_filter(ndimage.binary_dilation(kol, iterations=2).astype(np.float32), 1.5) * kol).clip(0, 1)
    W = np.clip(W * 1.6, 0, 1) * (u * u * (3 - 2 * u))
    k = baja_kol_karsilik()
    A, deniz = B.ornekle(k, *z.shape, s, kol.astype(np.float32), {}, None)
    m = kol & (u >= 1)
    print("baja kolu: kaynakta dolgu payı", round(float(deniz[m].mean()), 3), "ortanca/p90 önce", np.percentile(z[m], [50, 90]).round(),
          "sonra", np.percentile(A[m], [50, 90]).round(), "en yüksek", round(float(A[m].max())), flush=True)
    z = np.where(kol, np.maximum(z * (1 - W) + A * W, 1.0), z).astype(np.float32)
    return z, W


def sokotra_ada(z, kara, s):
    """Halka ada (7): Sokotra dokusu yalnız adanın kendi kara hücrelerine, kıyıda 2 hücrelik geçişle konur."""
    y0, y1, x0, x1 = SOKOTRA["pencere"]
    lab, n = ndimage.label(kara[y0:y1, x0:x1])
    ada = np.zeros_like(kara)
    i = int(np.argmax(ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)))) + 1
    ada[y0:y1, x0:x1] = lab == i
    W = (ndimage.gaussian_filter(ndimage.binary_dilation(ada, iterations=2).astype(np.float32), 1.5) * ada).clip(0, 1)
    W = np.clip(W * 1.6, 0, 1)
    A, deniz = B.ornekle(SOKOTRA, *z.shape, s, ada.astype(np.float32), {}, None)
    print("sokotra: kaynakta dolgu payı", round(float(deniz[ada].mean()), 3), "ortanca/p90 önce", np.percentile(z[ada], [50, 90]).round(),
          "sonra", np.percentile(A[ada], [50, 90]).round(), "en yüksek", round(float(A[ada].max())), flush=True)
    z = np.where(ada, np.maximum(z * (1 - W) + A * W, 1.0), z).astype(np.float32)
    return z, W


def dogu_mor_duzelt():
    """benzer.dogu_mor'un ucu: son iki denetim noktası (1955, 482) ve (1985, 455) eşlemeyi kuzey güney yönünde 5 ile 20 kat
    esnetiyordu (ucta dikey çizgiler, sahibin işaretlediği bozulma). Eşlemeden çıkarılır; sıranın hedef hattı aynı kalır."""
    import inspect, textwrap
    kod = textwrap.dedent(inspect.getsource(B.dogu_mor))
    eski_n = """(1920, 505, 70.9, 36.2), (1955, 482, 69.4, 35.7), (1985, 455, 67.9, 35.0)]"""
    assert eski_n in kod
    kod = kod.replace(eski_n, "(1920, 505, 70.9, 36.2)]")
    eski_c = """c = np.array([p[:2] for p in k["nokta"][2:]], float)"""
    assert eski_c in kod
    kod = kod.replace(eski_c, """c = np.array([(1500, 614), (1630, 628), (1700, 628), (1760, 600), (1820, 540), (1870, 515), (1920, 505), (1955, 482),
                  (1985, 455)], float)""")
    exec(compile(kod, "dogu_mor_duzelt", "exec"), B.__dict__)


def plato_kopru(z, kara, s):
    from PIL import ImageDraw
    g = PLATO_KOPRU; ny, nx = z.shape
    im = Image.new("F", (nx, ny), 0.0)
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in g["cokgen"]], fill=1.0)
    w = np.clip(ndimage.gaussian_filter(np.asarray(im), g["yumusak_px"] * s) * 1.5, 0, 1) * kara
    def suz(f, sg):
        return ndimage.gaussian_filter(np.where(kara, f, 0), sg) / np.maximum(ndimage.gaussian_filter(kara.astype(np.float32), sg), 1e-3)
    taban = suz(z, 4.4); ince = z - taban
    y = taban + w * np.maximum(g["duzey"] - taban, 0) + ince * (1 + g["c"] * w)
    m = w > 0.5
    once = np.percentile(z[m], [10, 50, 90]).round()
    z = np.where(kara, np.maximum(z, y), z).astype(np.float32)
    print("plato köprüsü: p10/50/90 önce", once, "sonra", np.percentile(z[m], [10, 50, 90]).round(), flush=True)
    return z


def baglanti(z, kara, s):
    """BAGLANTI hattı boyunca Kafkas dokulu kısa sırt; batıda Kaynak Sırası'nın ucuna kaynaşır, doğu ucunda platoya karışır."""
    from scipy.spatial import cKDTree
    g = BAGLANTI; O = B.O; hk = O.KM_PX / s
    c = np.array(g["cizgi"], float)
    pts = np.vstack([c[i] + (c[i + 1] - c[i]) * t for i in range(len(c) - 1) for t in np.linspace(0, 1, 60)[:, None]]) * s
    pts = pts[np.r_[True, np.any(np.diff(pts, axis=0) != 0, axis=1)]]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; T = L / L[-1]
    ny, nx = z.shape
    r0, r1 = max(int(c[:, 1].min() * s) - 80, 0), min(int(c[:, 1].max() * s) + 80, ny)
    c0, c1 = max(int(c[:, 0].min() * s) - 80, 0), min(int(c[:, 0].max() * s) + 80, nx)
    yy, xx = np.mgrid[r0:r1, c0:c1]
    d, i = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1))
    d = d.reshape(xx.shape) * hk; t = T[i.reshape(xx.shape)]
    k = dict(B.SIRT_GUNEY["karsilik"]); k["ad"] = "KafkasBaglanti"
    k["nokta"] = [(x, y, lo, la) for (x, y), (lo, la) in zip(g["cizgi"], g["kaynak"])]
    alan = np.zeros((ny, nx), np.float32); alan[r0:r1, c0:c1] = d < g["serit_km"] * 1.3
    tex, _ = B.ornekle(k, ny, nx, s, alan, {}, None)
    tex = tex[r0:r1, c0:c1]
    sirt = tex + g["kabarti"] * np.exp(-(d / g["yari_km"]) ** 2)
    sirt = np.maximum(sirt, g["taban"] * np.exp(-(d / g["taban_km"]) ** 2))
    ust = B.SIRT_GUNEY["ust"] - 300
    sirt = np.where(sirt > ust, ust + 300 * np.tanh((sirt - ust) / 300), sirt)
    u = np.clip((t - (1 - g["dogu_sonum"])) / g["dogu_sonum"], 0, 1)
    ub = np.clip(t / g["bati_sonum"], 0, 1)                         # batı ucu sıranın içinde başlar, yuvarlak baş bırakmasın
    ote = (i.reshape(xx.shape) == 0)
    w = np.clip((g["serit_km"] - d) / 25, 0, 1) * (1 - 0.6 * u * u * (3 - 2 * u)) * (0.3 + 0.7 * ub * ub * (3 - 2 * ub))
    w = np.where(ote, w * np.exp(-d / 12.0), w)
    w = ndimage.gaussian_filter(w, 2)
    alt = z[r0:r1, c0:c1]
    yeni = alt * (1 - w) + np.maximum(sirt, alt) * w
    m = (d < 15) & kara[r0:r1, c0:c1]
    print("bağlantı sırtı: hat üstü ortanca/en düşük önce", np.percentile(alt[m], [50, 0]).round(), "sonra",
          np.percentile(yeni[m], [50, 0]).round(), flush=True)
    z = z.copy(); z[r0:r1, c0:c1] = np.where(kara[r0:r1, c0:c1], yeni, alt)
    return z


def sirt_guney_incelen(z, kara, s, kaynaklar):
    """benzer.sirt_guney ile aynı, ama genişlik hat boyunca uca doğru daralır ve doku yana doğru sıkıştırılır."""
    from scipy.spatial import cKDTree
    g = B.SIRT_GUNEY; O = B.O
    c = np.array(g["cizgi"], float)
    pts = np.vstack([c[i] + (c[i + 1] - c[i]) * t for i in range(len(c) - 1) for t in np.linspace(0, 1, 60)[:, None]]) * s
    pts = pts[np.r_[True, np.any(np.diff(pts, axis=0) != 0, axis=1)]]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; T = L / L[-1]
    ny, nx = z.shape; hk = O.KM_PX / s
    r0, r1 = max(int(c[:, 1].min() * s) - 30, 0), min(int(c[:, 1].max() * s) + 160, ny)
    c0, c1 = max(int(c[:, 0].min() * s) - 300, 0), min(int(c[:, 0].max() * s) + 300, nx)
    yy, xx = np.mgrid[r0:r1, c0:c1]
    d, i = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1))
    d = d.reshape(xx.shape) * hk; i = i.reshape(xx.shape); t = T[i]
    u = np.clip((t - KAYNAK_INCEL["bas"]) / (1 - KAYNAK_INCEL["bas"]), 0, 1)
    f = 1 - (1 - KAYNAK_INCEL["en_dar"]) * u * u * (3 - 2 * u)
    f = ndimage.gaussian_filter(f, 6)                                 # en yakın nokta sıçramaları yumuşasın
    alan = np.zeros((ny, nx), np.float32); alan[r0:r1, c0:c1] = (d < g["serit_km"] * 1.4)
    tex, _ = B.ornekle(g["karsilik"], ny, nx, s, alan, kaynaklar, None)
    tex = tex[r0:r1, c0:c1]
    # yana sıkıştırma: p' = q + (p − q) / f
    qy, qx = pts[i, 1], pts[i, 0]
    py = qy + (yy - qy) / f; px = qx + (xx - qx) / f
    tex = ndimage.map_coordinates(tex, [py - r0, px - c0], order=1, mode="nearest")
    de = d / f
    sirt = tex + g["kabarti"] * np.exp(-(de / g["yari_km"]) ** 2)
    sirt = np.maximum(sirt, g["taban"] * np.exp(-(de / g["taban_km"]) ** 2))
    ust = g["ust"] - 300
    sirt = np.where(sirt > ust, ust + 300 * np.tanh((sirt - ust) / 300), sirt)
    w = np.clip((g["serit_km"] - de) / 60, 0, 1)
    w = w * np.clip((yy / s - 356) / 9, 0, 1)
    # uç: hattın son kısmında sıra tabana karışarak söner; ucun ötesinde (en yakın nokta son nokta) hızla biter
    v = np.clip((t - KAYNAK_INCEL["son_bas"]) / (1 - KAYNAK_INCEL["son_bas"]), 0, 1)
    son = 1 - (1 - KAYNAK_INCEL["son_kalan"]) * v * v * (3 - 2 * v)
    ote = (i == len(pts) - 1)
    son = np.where(ote, KAYNAK_INCEL["son_kalan"] * np.exp(-d / 15.0), son)
    w = w * ndimage.gaussian_filter(son, 4)
    alt = z[r0:r1, c0:c1]
    yeni = alt * (1 - w) + np.maximum(sirt, alt) * w
    z = z.copy()
    z[r0:r1, c0:c1] = np.where(kara[r0:r1, c0:c1], yeni, alt)
    print("Kaynak güney kolu: uca doğru incelen sürüm", flush=True)
    return z


if __name__ == "__main__":
    if sys.argv[1] == "taban":
        taban(sys.argv[2])
    elif sys.argv[1] == "basamak":
        basamak()
