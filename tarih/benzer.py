"""Dünya karşılıklarıyla topografya: her bölgeye gerçek bir yükseklik modelinden (AWS Terrain Tiles) bir parça,
döndürülüp ölçeklenip bükülerek (ince levha eğrisi) yerleştirilir; kıyı sahibin maskesidir.

Bir karşılık: kaynak kutusu, denetim noktaları (hedef görüntü pikseli ↔ kaynak boylam enlem), hedef bölge çokgeni,
hangi parçalara uygulandığı, yükseklik çarpanı ve kaynağa göre adlandırılan yer şekilleri.

Kullanım: python3 benzer.py onizle [AD ...] | bilesik | ciz
"""
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.interpolate import RBFInterpolator

import dem
import olaylar as O

T0 = time.time()
CIKTI = "cikti"
ONIZ = "/tmp/claude-0/-home-user-Tectonic/1cb340b3-df7d-519b-96f4-5170b8cfb37a/scratchpad"
YAZI = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
# başka bir betikten değiştirilebilir ayarlar (gercek_harita.py): kara maskesi, eski tek tip kıyı rampası, çıktı adı öneki
MASKE = "maske.png"
KIYI_RAMPA = True
CIKTI_AD = "benzer"


def log(s):
    print(f"[{time.time() - T0:6.0f} s] {s}", flush=True)


# Parça numaraları: animasyon.parcalar() sırası 1..7 (sahibin numaraları); "serit" 2'ye katılır
KARSILIK = [
    {   # 1: İskandinav dağları batı kıyısında (Ulu Dağlar), Fin kalkanı göllü kuzey, Urallar doğu sınırda (Mavi Dağlar)
        "ad": "Avrupa", "kutu": (-4, 84, 42, 72), "parca": {"1", "2"},
        "etiket": [("ULU DAĞLAR", 13.5, 63.0, 16), ("Ak Kalkan", 30.5, 64.0, 16)],
        "nokta": [(105, 470, 7.0, 58.0), (190, 105, 25.8, 71.1), (800, 110, 59.2, 65.0), (808, 520, 58.3, 54.2)],
        "bolge": [(0, 0), (870, 0), (875, 300), (880, 600), (860, 620), (600, 720), (560, 960), (400, 880), (260, 880), (170, 795), (90, 775), (0, 725)],
    },
    {   # Mavi Dağlar: 430 milyon yıllık 1 ile 2 dikişi. Düz Ural şeridi yerine kıvrımlı, yaşlı Apalaş sırtları (sahibin çizdiği hat).
        "ad": "Mavi", "kutu": (-90, -72, 32, 44), "parca": {"1", "2"}, "oncelik": 2.5, "yumusak_km": 45, "carpan": 1.35,
        "etiket": [("MAVİ DAĞLAR", -79.6, 38.6, 16)],
        # sahibin çizdiği kavisli hat: kuzey kıyıdaki yarığın biraz batısından güneybatıya, iç denize doğru
        "nokta": [(750, 212, -76.3, 41.6), (744, 300, -78.6, 39.6), (744, 360, -80.6, 37.9), (724, 420, -82.9, 36.2),
                  (690, 480, -85.6, 34.4)],
        "bolge": [(715, 180), (785, 180), (790, 300), (790, 365), (770, 430), (735, 500), (650, 495), (685, 410), (700, 360),
                  (700, 300), (710, 230)],
    },
    {   # 2'nin kuzeyi ve ortası: Orta Sibirya; Putorana = Kuzey Tuzakları, Baykal = Derin Göl, Sayanlar = Uzak Sıra
        "ad": "Sibirya", "kutu": (60, 140, 44, 78), "parca": {"2", "serit"},
        "etiket": [("UZAK SIRA", 96.5, 52.6, 17), ("Boz Kalkan", 110.0, 64.0, 16)],
        "nokta": [(1250, 150, 93.0, 69.0), (1680, 240, 106.5, 53.0)],
        "gol": [("Derin Göl", [(103.7, 51.5), (104.9, 51.5), (106.2, 52.1), (107.4, 52.8), (108.6, 53.4), (109.5, 54.4), (110.0, 55.7),
                               (109.4, 55.9), (108.5, 54.9), (107.3, 53.9), (106.3, 53.3), (105.2, 52.6), (104.1, 51.9)])],
        "bolge": [(1550, 0), (2000, 0), (2000, 560), (1780, 450), (1700, 150)],
    },
    {   # 2'nin ortası ve Mor çizgisi tek parça: Kunlun = Mor Sıradağları, Tarım = Tuzak Çanağı (sahibin bozkır platosu),
        # Tanrı Dağları = Çanak Sıraları, Cungarya ve Altay kuzeyde. Tibet dahil değil: Mor'un güneyi 3'tür (Hindistan karşılığı).
        # Yükseklik eğrisi: çanak tabanı 800 ile 1000 m, Mor doruğu 6 km dolayı.
        "ad": "Tarım", "kutu": (66, 106, 33, 52), "parca": {"2", "3", "serit"}, "yumusak_km": 60, "z": 7, "ayna": True, "bukme_kat": 2.5,
        "yukseklik_egri": [(0, 0), (1300, 1000), (3500, 2600), (8000, 6000)],
        "etiket": [("Tuzak Çanağı", 83.0, 39.4, 18), ("ÇANAK SIRALARI", 84.5, 42.6, 14)],
        "nokta": [(1720, 670, 77.0, 36.6), (1500, 614, 81.5, 36.0), (1250, 565, 86.5, 36.4), (1030, 600, 90.5, 37.8),
                  (1350, 230, 81.0, 42.5), (1020, 260, 88.5, 43.0), (1030, 420, 90.3, 40.4)],
        "bolge": [(845, 60), (1550, 40), (1700, 150), (1780, 450), (2000, 560), (2000, 700), (1720, 640), (1500, 580), (1300, 530),
                  (1120, 520), (1040, 560), (900, 600), (855, 560)],
    },
    {   # Tuzak Çanağı'nın batı kenarı: Kaynak Sırası (2 milyar yıllık Kaynak dikişi, Mor çarpışmasıyla yeniden sıkıştı).
        # Atlas oturumunun kararı: atlas koordinatlarında yaklaşık 4°B, 36°K ile 51°K arası kesintisiz; atlasta doruklar 3000 ile 3500 m.
        # Gerçek doku Büyük Kafkas'tan, hafif kıvrılan bir hat boyunca; altında geniş ve alçak bir kabartı (SIRT_TABAN) boşluk bırakmaz.
        "ad": "Kaynak", "kutu": (35, 51, 39, 47.5), "parca": {"2"}, "oncelik": 4.0, "yumusak_km": 35, "bukme_kat": 0.0,
        "yukseklik_egri": [(0, 0), (1000, 900), (2500, 2150), (4000, 3000), (5700, 3500)],
        "etiket": [("KAYNAK SIRASI", 42.4, 43.35, 14)],
        # kuzey kol: Çanak Sıraları'ndan güneybatıya iner, 44°K dolayında güneye döner; güney kesimi SIRT_GUNEY sürdürür
        # (işlev: atlas denemelerinde bozkırı 36 ile 44°K arasında yaklaşık 3°B'deki 3400 m üstü sırt sağlıyor)
        "nokta": [(1150, 241, 48.6, 41.2), (1108, 291, 47.0, 41.8), (1068, 322, 45.6, 42.3), (1020, 342, 44.2, 42.75),
                  (982, 356, 43.2, 43.0), (958, 372, 42.4, 43.2)],
        "bolge": [(1120, 205), (1190, 225), (1150, 300), (1080, 345), (1010, 372), (975, 395), (928, 392), (940, 350),
                  (1000, 322), (1065, 280)],
    },
    {   # Mor Sıradağları: yalnız dar sıra şeridi; karşılığı aynalanmış Himalaya'nın ön kuşağı (arkasındaki yayla dahil değil),
        # yükseklik 6 km dolayına ölçekli. Çanak bölgesinin üstüne baskın yazılır.
        "ad": "Mor", "kutu": (62, 100, 24, 40), "parca": {"2", "3", "serit"}, "ayna": True, "oncelik": 3.0, "yumusak_km": 45,
        "yukseklik_egri": [(0, 0), (1000, 900), (4000, 3300), (8800, 6300)],
        "etiket": [("MOR SIRADAĞLARI", 86.5, 28.6, 19)],
        "nokta": [(1110, 595, 95.0, 29.6), (1300, 565, 88.1, 27.8), (1500, 614, 83.5, 28.7), (1620, 645, 79.6, 30.9),
                  (1715, 674, 74.6, 35.2)],
        "bolge": [(1080, 600), (1150, 565), (1300, 548), (1500, 578), (1715, 638), (1900, 668), (1900, 760), (1715, 735),
                  (1500, 675), (1300, 628), (1150, 628), (1060, 660)],
    },
    {   # 3: Ganj ovası = Mor Ön Ovası, Dekkan = Kızıl Basamaklar, Batı Gatlar = kanal omzu
        "ad": "Hindistan", "kutu": (62, 95, 3, 32), "parca": {"3"},
        "etiket": [("Kızıl Basamaklar", 76.5, 19.0, 17)],
        "benzerlik": (1220, 950, 77.0, 18.0, 18.0, 1.55, False),
        "bolge": [(1000, 620), (1200, 610), (1500, 660), (1750, 720), (1560, 790), (1480, 1000), (1420, 1200), (1360, 1460), (1100, 1360), (980, 1100)],
    },
    {   # 3'ün doğu kıyısı: Sumatra ve Cava yayı (aynalı) = Doğu Yay Dağları ve güneydoğu yarımadası
        "ad": "Sumatra", "kutu": (92, 117, -11, 9), "parca": {"3"}, "ayna": True,
        "etiket": [("DOĞU YAY DAĞLARI", 101.0, -1.5, 14)],
        "nokta": [(1600, 785, 95.3, 5.6), (1515, 965, 100.35, -0.95), (1570, 985, 99.0, -2.2), (1420, 940, 101.6, 0.6),
                  (1500, 1075, 102.3, -3.8), (1515, 1150, 105.7, -5.9), (1475, 1280, 110.4, -7.8), (1440, 1385, 113.8, -8.0)],
        "bolge": [(1600, 730), (1720, 730), (1650, 900), (1580, 1100), (1600, 1300), (1520, 1450), (1350, 1450), (1410, 1300),
                  (1450, 1150), (1470, 1000), (1520, 850)],
    },
    {   # 4'ün kuzeybatısı: İberya (aynalı); Pireneler köprüde = Köprü Dağları, Meseta = Köz Yaylası
        "ad": "İberya", "kutu": (-12, 6, 34, 46), "parca": {"1", "4"},
        "etiket": [("KÖPRÜ DAĞLARI", 0.5, 42.7, 15), ("Köz Yaylası", -3.6, 40.0, 16)],
        "benzerlik": (230, 980, -3.7, 40.4, -30.0, 1.75, True),
        "bolge": [(0, 725), (90, 775), (170, 795), (260, 880), (420, 880), (500, 960), (480, 1150), (300, 1180), (0, 1160)],
    },
    {   # 4'ün güneyi: Fransa (kuzey güney aynalı): Bretanya'nın girintili kıyısı güneybatıda, Masif Santral içeride
        "ad": "Fransa", "kutu": (-6, 5.0, 42.6, 51.5), "parca": {"4"},
        "etiket": [("Köz Masifleri", 2.8, 45.3, 15)],
        "benzerlik": (300, 1310, 2.5, 46.5, 180.0, 1.8, True),
        "bolge": [(0, 1160), (300, 1180), (480, 1150), (560, 1250), (680, 1330), (700, 1530), (0, 1530)],
    },
    {   # 4'ün doğusu ve 5: Zagros = Sarı Sıradağları, Mezopotamya ve Basra = Sarı Ön Havzası, Orta İran = 4'ün doğu yaylası
        "ad": "İran", "kutu": (32, 66, 16, 42), "parca": {"4", "5"},
        "etiket": [("SARI SIRADAĞLARI", 51.5, 30.6, 15), ("Sarı Ön Havzası", 48.5, 29.0, 14)],
        "nokta": [(748, 1370, 45.5, 35.6), (730, 1180, 51.4, 30.9), (785, 975, 56.3, 27.4)],
        # Zagros kıvrım kuşağı Sarı çizgisi boyunca tam yükseklikte; gerisindeki Orta İran yaylası yerinde ama kabartısı yarıya iner
        # (SARI_UC), böylece kalp biçimli kütle yerine dar bir sıra ve alçak, parçalı bir iç yayla olur. Uçlar kıyıya yaklaşırken alçalır.
        "bolge": [(500, 900), (620, 940), (820, 920), (900, 960), (960, 1060), (920, 1120), (900, 1300), (760, 1430), (640, 1400), (560, 1250), (500, 1100)],
    },
    {   # 6: Ege; Yunanistan ve Batı Anadolu, yay ardı gerilmesinin parmak yarımadaları
        "ad": "Ege", "kutu": (17, 32, 33, 44), "parca": {"6"},
        "etiket": [],
        "nokta": [(630, 770, 21.2, 39.8), (740, 715, 24.5, 41.4), (880, 820, 28.3, 38.2), (640, 900, 22.4, 36.9)],
        "bolge": [(540, 640), (950, 640), (960, 1000), (540, 1000)],
    },
    {   # 7: Aşağı Kaliforniya; kanal = Kaliforniya Körfezi, yanal fay boyunca kuzeybatıya kayan yarımada
        "ad": "Baja", "kutu": (-119, -107, 21, 35), "parca": {"7", "5"},
        "etiket": [("Uzun Yarımada Sırtı", -114.5, 29.0, 13)],
        "nokta": [(905, 1140, -116.9, 32.4), (1175, 1285, -109.9, 22.9), (1040, 1190, -113.3, 27.8), (1060, 1240, -113.8, 26.6)],
        "bolge": [(870, 1100), (960, 1100), (1210, 1250), (1210, 1320), (1100, 1330), (880, 1320), (860, 1200)],
    },
]


# ------------------------------------------------------------------ eşleme
def _benzerlik(k):
    """Hedef px → kaynak (boylam, enlem) benzerlik dönüşümü: (tx, ty, boylam, enlem, açı°, ölçek, ayna).
    Açı: kaynak saat yönünün tersine döndürülerek hedefe konur; ölçek: hedef km / kaynak km; ayna: doğu batı."""
    if "benzerlik" in k:
        tx, ty, lo0, la0, aci, olc, ayna = k["benzerlik"]
    else:  # denetim noktalarından en küçük kareler
        n = np.array(k["nokta"], float)
        lo0, la0 = n[:, 2].mean(), n[:, 3].mean(); tx, ty = n[:, 0].mean(), n[:, 1].mean()
        ayna = k.get("ayna", False)
        X = (n[:, 2] - lo0) * 111.32 * np.cos(np.radians(la0)) * (-1 if ayna else 1); Y = (n[:, 3] - la0) * 110.6
        u = (n[:, 0] - tx) * O.KM_PX; v = -(n[:, 1] - ty) * O.KM_PX
        zs = X + 1j * Y; zt = u + 1j * v
        c = (np.conj(zs) @ zt) / (np.conj(zs) @ zs)
        aci, olc = np.degrees(np.angle(c)), abs(c)
    r = np.radians(aci); cl = np.cos(np.radians(la0))
    def f(xy):
        u = (xy[:, 0] - tx) * O.KM_PX / olc; v = -(xy[:, 1] - ty) * O.KM_PX / olc
        X = u * np.cos(-r) - v * np.sin(-r); Y = u * np.sin(-r) + v * np.cos(-r)
        if ayna:
            X = -X
        return np.stack([lo0 + X / (111.32 * cl), la0 + Y / 110.6], 1)
    return f, (aci, olc)


def esleme(k):
    """Hedef görüntü pikseli (x, y) → kaynak (boylam, enlem): benzerlik dönüşümü + denetim noktalarında ince levha bükmesi.
    Bölgenin çevresine benzerlikten çapa noktaları konur; böylece bükme yerel kalır."""
    f, _ = _benzerlik(k)
    xs = [p[0] for p in k.get("capa_bolge", k["bolge"])]; ys = [p[1] for p in k.get("capa_bolge", k["bolge"])]
    x0, x1, y0, y1 = min(xs) - 400, max(xs) + 400, min(ys) - 400, max(ys) + 400
    capa = np.array([(x, y) for x in np.linspace(x0, x1, 5) for y in np.linspace(y0, y1, 5)
                     if x in (x0, x1) or y in (y0, y1)], float)
    n = np.array(k.get("nokta", []), float).reshape(-1, 4)
    hed = np.vstack([capa, n[:, :2]]); kay = np.vstack([f(capa), n[:, 2:]])
    ileri = RBFInterpolator(hed, kay, kernel="thin_plate_spline", degree=1, smoothing=k.get("puruz", 0.0))
    geri = RBFInterpolator(kay, hed, kernel="thin_plate_spline", degree=1)
    return ileri, geri


def parca_etiket(ny, nx):
    import animasyon as A
    lab, adlar = A.parcalar()
    lab = np.asarray(Image.fromarray(lab.astype(np.uint8)).resize((nx, ny), Image.NEAREST))
    return lab, adlar


def agirlik(k, lab, adlar, ny, nx, s):
    """Bölge çokgeni ∩ izinli parçalar; yumuşatılmış; parça dışına taşma kesilir."""
    im = Image.new("L", (nx, ny), 0)
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in k["bolge"]], fill=255)
    p = np.asarray(im) > 0
    izin = np.isin(lab, [adlar.index(a) + 1 for a in k["parca"]])
    sig = k.get("yumusak_km", 80) / (O.KM_PX / s)
    w = ndimage.gaussian_filter((p & izin).astype(np.float32), sig)
    # suyu aşmadan, yalnız kara üzerinden genişletilmiş izin: kara sınırlarında yumuşak geçiş, boğaz ötesine taşma yok
    kara = lab > 0
    izin_g = ndimage.binary_dilation(izin, iterations=int(2 * sig), mask=kara)
    w *= ndimage.gaussian_filter(izin_g.astype(np.float32), 2.0)
    return w


def ornekle(k, ny, nx, s, maske_w, kaynaklar, bukme=None):
    """Ağırlığı sıfır olmayan hücrelerde kaynak yüksekliği; parçalı değerlendirme. bukme: (WX, WY) görüntü pikseli."""
    ileri, _ = esleme(k)
    if k["ad"] not in kaynaklar:
        kaynaklar[k["ad"]] = dem.Kaynak(*k["kutu"], z=k.get("z", 6)).doldur(kutu=k["kutu"], kes=k.get("kes"))
    K = kaynaklar[k["ad"]]
    out = np.zeros((ny, nx), np.float32); deniz = np.zeros((ny, nx), np.float32)
    ii, jj = np.nonzero(maske_w > 1e-3)
    for a in range(0, len(ii), 400000):
        i, j = ii[a:a + 400000], jj[a:a + 400000]
        x, y = j / s, i / s
        if bukme is not None:
            kb = k.get("bukme_kat", 1.0)
            x = x + kb * bukme[0][i, j]; y = y + kb * bukme[1][i, j]
        ll = ileri(np.stack([x, y], 1))
        h = K.ornek(ll[:, 0], ll[:, 1]) * k.get("carpan", 1.0)
        if k.get("yukseklik_egri"):
            e = np.array(k["yukseklik_egri"], float)
            h = np.interp(h, e[:, 0], e[:, 1])
        out[i, j] = h
        deniz[i, j] = K.deniz_ornek(ll[:, 0], ll[:, 1])
        if k.get("gol"):
            if not hasattr(K, "golm"):
                K.golm = np.zeros(K.h.shape, np.float32)
                for ad, cokgen in k["gol"]:
                    px, py = dem.merc(np.array([p[0] for p in cokgen]), np.array([p[1] for p in cokgen]), K.z)
                    im = Image.new("L", (K.h.shape[1], K.h.shape[0]), 0)
                    ImageDraw.Draw(im).polygon(list(zip(px - K.tx0 * 256, py - K.ty0 * 256)), fill=1)
                    K.golm = np.maximum(K.golm, np.asarray(im, np.float32))
            px, py = dem.merc(ll[:, 0], ll[:, 1], K.z)
            GOL[i, j] = np.maximum(GOL[i, j], ndimage.map_coordinates(K.golm, [py - K.ty0 * 256, px - K.tx0 * 256], order=1))
    return out, deniz



# ------------------------------------------------------------------ tasarlanan bölge
# 2'nin ortası ve Mor kuşağı: büyük şekil elle tasarlanır (kopya olmasın), gerçek veriden yalnız küçük ölçekli doku alınır
# (Tarım karşılığının 25 km'den küçük sırt ve vadileri). Görüntü pikseli; yükseklik m.
TASARIM = {
    "etkin": False,  # denendi, kenar sıraları yapay kaldı; yerine aynalı ve güçlü bükülmüş Tarım karşılığı
    "alan": [(900, 40), (1560, 20), (1730, 250), (1800, 480), (2000, 560), (2000, 770), (1760, 745), (1500, 705), (1080, 668),
             (960, 610), (900, 400)],
    "taban": ([(1000, 330), (1040, 200), (1110, 150), (1210, 130), (1340, 135), (1430, 205), (1470, 300), (1500, 420),
               (1420, 480), (1250, 470), (1100, 470), (1010, 430)], (1000, 820)),   # çanak tabanı: batıda 1000, doğuda 820
    "siralar": [
        # ad, çizgi, köşe yükseklikleri, yarı genişlik km (kuzey/batı yanı, güney/doğu yanı)
        ("Çanak Sıraları", [(985, 340), (1015, 190), (1090, 110), (1210, 82), (1350, 88), (1460, 160), (1515, 280)],
         [1800, 2700, 3300, 3600, 3400, 3000, 2600], (85, 70)),
        ("Doğu Kolu", [(1515, 280), (1555, 400), (1600, 520), (1640, 630)], [2600, 2900, 3500, 4600], (75, 75)),
        ("Batı Kolu", [(985, 340), (975, 450), (1010, 560), (1080, 610)], [1800, 1600, 2200, 3600], (45, 45)),
        ("Mor Sıradağları", [(1075, 615), (1150, 562), (1300, 562), (1500, 614), (1715, 674), (1870, 700)],
         [3600, 4600, 5200, 5600, 4900, 3200], (115, 75)),
        ("Şerit Sırtları", [(1180, 510), (1350, 505), (1520, 545), (1640, 590)], [1700, 2000, 2300, 2600], (40, 40)),
    ],
    # doku kaynağı: engebeli bir iç yayla (aynalı Tibet içi); yalnız 25 km'den küçük sırt ve vadileri kullanılır
    "doku": {"ad": "doku", "kutu": (76, 102, 28, 38), "benzerlik": (1400, 380, 89.0, 33.0, 0.0, 1.0, True), "bolge": [(0, 0)]},
    "etiket": [("MOR SIRADAĞLARI", (1330, 590), 19), ("Tuzak Çanağı", (1230, 300), 18), ("ÇANAK SIRALARI", (1150, 70), 14),
               ("Şerit Yaylası", (1360, 488), 14)],
}


def tasarla(z, kara, s, doku):
    """Tasarlanan bölgeyi bileşiğe işler. doku: aynı ızgarada Tarım karşılığından örneklenen yükseklik (yalnız ayrıntısı alınır)."""
    ny, nx = z.shape
    hk = O.KM_PX / s
    r = np.random.default_rng(77)
    def gur(km, kok):
        g = ndimage.gaussian_filter(np.random.default_rng(kok).standard_normal((ny // 4, nx // 4)), km / hk / 4, mode="wrap")
        return ndimage.zoom(g / g.std(), (ny / g.shape[0], nx / g.shape[1]), order=1)[:ny, :nx]
    II, JJ = np.indices((ny, nx), dtype=np.float32)
    # çizgiler düz durmasın: alan bükmesi (yaklaşık ±45 km)
    bx = (gur(400, 1) * 9 + gur(120, 2) * 3) * s; by = (gur(400, 3) * 9 + gur(120, 4) * 3) * s
    def cokgen_al(p, sig_km):
        im = Image.new("F", (nx, ny), 0.0)
        ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in p], fill=1.0)
        a = ndimage.map_coordinates(np.asarray(im), [II + by, JJ + bx], order=1)
        return ndimage.gaussian_filter(a, sig_km / hk)
    W = cokgen_al(TASARIM["alan"], 60) * kara
    # arka plan: bileşiğin çok yumuşatılmışı
    makro = ndimage.gaussian_filter(np.where(kara, z, 0.0), 120 / hk)
    tp, (h0, h1) = TASARIM["taban"]
    tb = cokgen_al(tp, 70)
    xs = np.array([p[0] for p in tp]); egim = h0 + (h1 - h0) * np.clip((JJ / s - xs.min()) / (xs.max() - xs.min()), 0, 1)
    makro = makro * (1 - tb) + egim * tb
    from scipy.spatial import cKDTree
    sirt = np.zeros((ny, nx), np.float32)
    for ad, c, hs, (wk, wg) in TASARIM["siralar"]:
        c = np.array(c, float)
        pts, val, nrm = [], [], []
        for i in range(len(c) - 1):
            n = max(2, int(np.hypot(*(c[i + 1] - c[i])) * s / 2))
            t = np.linspace(0, 1, n, endpoint=False)
            pts.append(c[i] + (c[i + 1] - c[i]) * t[:, None]); val.append(hs[i] + (hs[i + 1] - hs[i]) * t)
            d = (c[i + 1] - c[i]) / np.hypot(*(c[i + 1] - c[i])); nrm.append(np.repeat([[-d[1], d[0]]], n, 0))
        pts = np.vstack(pts) * s; val = np.concatenate(val); nrm = np.vstack(nrm)
        # yalnız çevresinde hesapla
        x0, y0 = pts.min(0) - 250 * s / O.KM_PX * 4; x1, y1 = pts.max(0) + 250 * s / O.KM_PX * 4
        r0, r1 = int(max(y0, 0)), int(min(y1, ny)); c0, c1 = int(max(x0, 0)), int(min(x1, nx))
        qy = II[r0:r1, c0:c1] + by[r0:r1, c0:c1]; qx = JJ[r0:r1, c0:c1] + bx[r0:r1, c0:c1]
        dist, idx = cKDTree(pts).query(np.stack([qx.ravel(), qy.ravel()], 1))
        dist = dist.reshape(qx.shape) * hk
        yan = ((qx.ravel() - pts[idx, 0]) * nrm[idx, 0] + (qy.ravel() - pts[idx, 1]) * nrm[idx, 1]).reshape(qx.shape)
        w = np.where(yan < 0, wk, wg)   # çizgi yönünün solu (kuzey ya da batı) ile sağı ayrı genişlikte
        H = val[idx].reshape(qx.shape) * (0.85 + 0.15 * gur(60, 9)[r0:r1, c0:c1])
        prof = H * np.exp(-(dist / w) ** 2)
        sirt[r0:r1, c0:c1] = np.maximum(sirt[r0:r1, c0:c1], prof)
    makro = np.maximum(makro, sirt)
    # doku: Tarım karşılığının küçük ölçekli kısmı, yerel yüksekliğe göre genlik
    ince = doku - ndimage.gaussian_filter(doku, 22 / hk)
    ince = np.clip(ince / (ndimage.gaussian_filter(np.abs(ince), 60 / hk) + 30), -2.2, 2.2)  # birim genliğe yakın
    genlik = 50 + 380 * np.clip((makro - 900) / 2500, 0, 1.3)
    yeni = makro + ince * genlik
    return np.where(kara, z * (1 - W) + np.maximum(yeni, 5) * W, z)


# ------------------------------------------------------------------ sahibin son düzeltmeleri (14 Kasım)
def _gur(ny, nx, hk, km, kok):
    g = ndimage.gaussian_filter(np.random.default_rng(kok).standard_normal((ny // 4, nx // 4)), km / hk / 4)
    return ndimage.zoom(g / g.std(), (ny / g.shape[0], nx / g.shape[1]), order=1)[:ny, :nx]


def dogu_mor(z, kara, s):
    """Mor'un doğu ucu: Tibet benzeri düğüm alçak yaylaya iner; sıra aynı karşılığın (aynalanmış Himalaya ön kuşağı, Hindukuş'a
    kadar) devamıyla sahibin çizdiği kıvrımda kuzeydoğuya döner ve incelerek biter; güneyi ön ülke ovası."""
    from scipy.spatial import cKDTree
    import copy
    ny, nx = z.shape; hk = O.KM_PX / s
    im = Image.new("F", (nx, ny), 0.0)
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in [(1650, 420), (2000, 420), (2000, 740), (1700, 740), (1630, 650)]], fill=1.0)
    W = ndimage.gaussian_filter(np.asarray(im), 60 / hk)
    b0 = 500.0
    z2 = np.where(kara & (z > b0), b0 + (z - b0) * (1 - W * 0.67), z)
    k = copy.deepcopy([q for q in KARSILIK if q["ad"] == "Mor"][0])
    k["nokta"] = [(1110, 595, 95.0, 29.6), (1300, 565, 88.1, 27.8), (1500, 614, 83.5, 28.7), (1630, 628, 79.6, 30.9),
                  (1700, 628, 77.6, 32.0), (1760, 600, 75.9, 33.4), (1820, 540, 74.4, 34.9), (1870, 515, 72.6, 35.9),
                  (1920, 505, 70.9, 36.2), (1955, 482, 69.4, 35.7), (1985, 455, 67.9, 35.0)]
    c = np.array([p[:2] for p in k["nokta"][2:]], float)
    pts = np.vstack([c[i] + (c[i + 1] - c[i]) * t for i in range(len(c) - 1) for t in np.linspace(0, 1, 80)[:, None]]) * s
    gur = lambda km, kok: _gur(ny, nx, hk, km, kok)
    bx = (gur(300, 51) * 25 + gur(80, 52) * 10) / hk; by = (gur(300, 53) * 25 + gur(80, 54) * 10) / hk
    yy, xx = np.mgrid[0:ny, 0:nx].astype(np.float32)
    qx = (xx + bx)[::4, ::4]; qy = (yy + by)[::4, ::4]
    dd, ii = cKDTree(pts).query(np.stack([qx.ravel(), qy.ravel()], 1))
    yon = (qy.ravel() - pts[ii, 1])
    sh = (ny / qx.shape[0], nx / qx.shape[1])
    d = ndimage.zoom(dd.reshape(qx.shape) * hk, sh, order=1)[:ny, :nx]
    guney = ndimage.zoom(yon.reshape(qx.shape) * hk, sh, order=1)[:ny, :nx]
    xr = xx / s
    tt = ndimage.zoom((ii / (len(pts) - 1)).reshape(qx.shape), sh, order=1)[:ny, :nx]
    incel = np.clip((tt - 0.40) / 0.60, 0, 1) ** 1.1
    genis = (105 + 45 * np.clip(gur(220, 55), -1.5, 1.5)) * (1 - 0.93 * incel)
    Wb = np.clip((genis - d) / 55, 0, 1) * np.clip((xr - 1560) / 80, 0, 1)
    A, _ = ornekle(k, ny, nx, s, (Wb > 0).astype(np.float32), {}, None)
    uc = 1 - incel; uc = 0.12 + 0.88 * uc * uc * (3 - 2 * uc)
    A = 300 + (A - 300) * uc
    z2 = np.where(kara, z2 * (1 - Wb) + np.maximum(A, z2) * Wb, z2)
    bas = 65 + 30 * np.clip(gur(180, 56), -1.5, 1.5)
    Wo = np.clip((guney - bas) / 60, 0, 1) * np.clip((xr - 1540) / 80, 0, 1) * (guney < 900)
    return np.where(kara & (z2 > 40), 40 + (z2 - 40) * (1 - 0.8 * Wo), z2)


# 3'ün güney yarımadası: yarık omzu. Güneydoğu Kanalı açılırken batı kenar yükseldi; kanala bakan basamak, kuzeydoğuya eğik yayla.
# Karşılığı Arabistan'ın Kızıldeniz kenarı (Asir ve Yemen dağları). Doğu yarımadası (volkanik yay) değişmez.
YARIMADA = {"ad": "Arabistan", "kutu": (34, 56, 11, 29),
            "bolge": [(1020, 960), (1200, 940), (1420, 980), (1440, 1100), (1420, 1250), (1470, 1430), (1350, 1420), (1150, 1250), (1030, 1080)],
            "nokta": [(1050, 1012, 38.9, 23.7), (1250, 1203, 41.9, 18.6), (1380, 1332, 43.9, 13.6), (1330, 1050, 46.0, 21.0)]}


def guney_yarimada(z, kara, s):
    ny, nx = z.shape; hk = O.KM_PX / s
    im = Image.new("F", (nx, ny), 0.0)
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in YARIMADA["bolge"]], fill=1.0)
    W = ndimage.gaussian_filter(np.asarray(im), 45 / hk) * kara
    A, _ = ornekle(YARIMADA, ny, nx, s, (W > 1e-3).astype(np.float32), {}, None)
    dk = ndimage.distance_transform_edt(kara) * hk
    u = np.clip(dk / 30.0, 0, 1); rampa = 0.35 + 0.65 * u * u * (3 - 2 * u)
    return np.where(kara, z * (1 - W) + np.maximum(A * rampa, 5) * W, z)


GOL = None
# Kaynak Sırası: dokunun altına geniş ve alçak kabartı (boşluk kalmasın); doruklar yumuşak sınırla 3500 m dolayında tutulur
SIRT_TABAN = {"cizgi": [(1150, 241), (1108, 291), (1068, 322), (1020, 342), (982, 356), (958, 372)],
              "kabarti": [900, 900, 900, 950, 1000, 1000], "yari_km": [60, 60, 56, 52, 50, 48], "ust": 3750.0,
              "son_incel": False}   # güney ucu incelmez: SIRT_GUNEY kesintisiz devam eder


def sirt_taban(z, kara, s):
    from scipy.spatial import cKDTree
    c = np.array(SIRT_TABAN["cizgi"], float)
    n = 80
    pts = np.vstack([c[i] + (c[i + 1] - c[i]) * t for i in range(len(c) - 1) for t in np.linspace(0, 1, n)[:, None]]) * s
    def boyunca(v):
        v = np.array(v, float)
        return np.concatenate([v[i] + (v[i + 1] - v[i]) * np.linspace(0, 1, n) for i in range(len(v) - 1)])
    A = boyunca(SIRT_TABAN["kabarti"]); Wk = boyunca(SIRT_TABAN["yari_km"])
    ny, nx = z.shape
    r0, r1 = max(int(c[:, 1].min() * s) - 250, 0), min(int(c[:, 1].max() * s) + 250, ny)
    c0, c1 = max(int(c[:, 0].min() * s) - 250, 0), min(int(c[:, 0].max() * s) + 250, nx)
    yy, xx = np.mgrid[r0:r1, c0:c1]
    d, i = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1))
    d = d.reshape(xx.shape) * O.KM_PX / s; i = i.reshape(xx.shape)
    t = i / (len(pts) - 1)
    uc = np.clip(t / 0.03, 0, 1) * (np.clip((1 - t) / 0.06, 0, 1) if SIRT_TABAN.get("son_incel", True) else 1.0)
    k = A[i] * np.exp(-(d / Wk[i]) ** 2) * uc
    alt = z[r0:r1, c0:c1] + k
    u = SIRT_TABAN["ust"] - 300
    alt = np.where(alt > u, u + 300 * np.tanh((alt - u) / 300), alt)
    z = z.copy()
    z[r0:r1, c0:c1] = np.where(kara[r0:r1, c0:c1], alt, z[r0:r1, c0:c1])
    return z



# Kaynak Sırası'nın 44°K ile 36°K arası (atlas oturumunun kararı: gedik kapansın, kesim en az 3000 m, genişlik kuzeyle aynı,
# hat 44°K 2,7°B ile 36°K 3,6°B arası). Doku Kafkas'ın yüksek orta bölümünden (ters yönde); kıyı alçaltmasından sonra uygulanır ki sıra kıyıya kadar yüksek kalsın.
SIRT_GUNEY = {
    "etkin": True,   # 15 Kasım: işlev için geri açıldı; kuzey kolla 44°K dolayında birleşir
    "cizgi": [(958, 368), (950, 410), (946, 456), (940, 501), (934, 549)],
    "karsilik": {"ad": "KafkasGüney", "kutu": (38, 50, 39.5, 46), "bolge": [(0, 0)],
                 "yukseklik_egri": [(0, 0), (1000, 900), (2500, 2150), (4000, 3000), (5700, 3500)],
                 "nokta": [(958, 368, 47.3, 41.6), (950, 410, 46.0, 42.2), (946, 456, 44.6, 42.7), (940, 501, 43.3, 43.0),
                           (934, 549, 41.8, 43.4)]},
    "kabarti": 1250.0, "yari_km": 55.0, "serit_km": 150.0, "taban": 2700.0, "taban_km": 22.0, "ust": 3800.0,
}


def sirt_guney(z, kara, s, kaynaklar):
    from scipy.spatial import cKDTree
    g = SIRT_GUNEY
    c = np.array(g["cizgi"], float)
    pts = np.vstack([c[i] + (c[i + 1] - c[i]) * t for i in range(len(c) - 1) for t in np.linspace(0, 1, 60)[:, None]]) * s
    ny, nx = z.shape
    r0, r1 = max(int(c[:, 1].min() * s) - 30, 0), min(int(c[:, 1].max() * s) + 120, ny)
    c0, c1 = max(int(c[:, 0].min() * s) - 250, 0), min(int(c[:, 0].max() * s) + 250, nx)
    yy, xx = np.mgrid[r0:r1, c0:c1]
    d, _ = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1))
    d = d.reshape(xx.shape) * O.KM_PX / s
    alan = np.zeros((ny, nx), np.float32); alan[r0:r1, c0:c1] = (d < g["serit_km"] * 1.4)
    tex, _ = ornekle(g["karsilik"], ny, nx, s, alan, kaynaklar, None)
    tex = tex[r0:r1, c0:c1]
    sirt = tex + g["kabarti"] * np.exp(-(d / g["yari_km"]) ** 2)
    sirt = np.maximum(sirt, g["taban"] * np.exp(-(d / g["taban_km"]) ** 2))
    u = g["ust"] - 300
    sirt = np.where(sirt > u, u + 300 * np.tanh((sirt - u) / 300), sirt)
    w = np.clip((g["serit_km"] - d) / 60, 0, 1)                      # şeridin kenarında yumuşak geçiş
    w = w * np.clip((yy / s - 356) / 9, 0, 1)                       # 44°K kuzeyine dokunma; yalnız birleşme için 44,25°K.ye kadar yumuşak geçiş
    alt = z[r0:r1, c0:c1]
    yeni = alt * (1 - w) + np.maximum(sirt, alt) * w
    z = z.copy()
    z[r0:r1, c0:c1] = np.where(kara[r0:r1, c0:c1], yeni, alt)
    return z


# Ekvator kuşağı kalkan yükselmesi (atlas oturumunun isteği: tropikal alçak karada savan fazlası). Atlas enleminde 2,5°G ile 12,5°K
# arası tam, 10°G ve 20°K'ye doğru doğrusal söner; kıyıdan içeri yükselir, dağlar kaldırılmaz. Atlas kaydı: tuval satırı =
# maske satırı × sy + oy (atlas_cikti.py), enlem = 90 − satır × 180 / 2048. 20°K kuzeyine dokunmaz.
EKVATOR = {"sy": 0.262088002, "oy": 341.325717, "genlik": 480.0, "ic_km": 140.0, "dag_m": (1000.0, 2500.0)}


def atlas_enlem(satir):
    return 90 - (satir * EKVATOR["sy"] + EKVATOR["oy"]) * 180 / 2048


def ekvator_kalkan(z, kara, s):
    e = EKVATOR
    ny, nx = z.shape
    lat = atlas_enlem(np.arange(ny) * (2914 / ny))[:, None]
    U = np.interp(lat, [-10, -2.5, 12.5, 20], [0, 1, 1, 0], left=0, right=0)
    dk = ndimage.distance_transform_edt(kara) * O.KM_PX / s
    u = np.clip(dk / e["ic_km"], 0, 1)
    R = u * u * (3 - 2 * u)
    d0, d1 = e["dag_m"]
    H = np.clip((d1 - z) / (d1 - d0), 0, 1)            # yüksek dağlara eklenmez
    g = ndimage.gaussian_filter(np.random.default_rng(23).standard_normal((ny // 8, nx // 8)), 6)
    g = ndimage.zoom(g / g.std(), (ny / g.shape[0], nx / g.shape[1]), order=1)[:ny, :nx]
    yuk = e["genlik"] * U * R * H * (1 + 0.25 * np.clip(g, -2, 2))   # kubbe düz olmasın
    return np.where(kara, z + yuk, z)


# Kaynak Sırası'nın güney uzantısına doku: Kafkas'ın yüksek orta bölümü (yalnız 25 km'den küçük sırt ve vadiler eklenir)
KAYNAK_DOKU = {"ad": "KafkasOrta", "kutu": (39, 49, 40.5, 45), "bolge": [(1060, 400), (1060, 520), (890, 520), (890, 400)],
               "nokta": [(1050, 423, 45.6, 42.4), (1003, 451, 44.0, 42.9), (961, 475, 42.6, 43.2), (929, 491, 41.6, 43.4), (908, 503, 40.8, 43.7),
                         (898, 525, 40.0, 44.0), (893, 545, 39.4, 44.3)]}


def kaynak_guney_doku(z, kara, s):
    from scipy.spatial import cKDTree
    ny, nx = z.shape; hk = O.KM_PX / s
    c = np.array([p[:2] for p in KAYNAK_DOKU["nokta"]], float)
    pts = np.vstack([c[i] + (c[i + 1] - c[i]) * t for i in range(len(c) - 1) for t in np.linspace(0, 1, 60)[:, None]]) * s
    x0, y0 = (pts.min(0) - 120).astype(int); x1, y1 = (pts.max(0) + 120).astype(int)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d, i = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1))
    d = d.reshape(xx.shape) * hk; t = (i / (len(pts) - 1)).reshape(xx.shape)
    genis = 55 * (1 - 0.6 * t)
    w = np.clip((genis - d) / (0.6 * genis), 0, 1) * np.clip(t / 0.15, 0, 1)
    m = np.zeros((ny, nx), np.float32); m[y0:y1, x0:x1] = d < 80
    A, _ = ornekle(KAYNAK_DOKU, ny, nx, s, m, {}, None)
    A = A[y0:y1, x0:x1]
    ince = A - ndimage.gaussian_filter(A, 25 / hk)
    z = z.copy()
    z[y0:y1, x0:x1] = np.where(kara[y0:y1, x0:x1], z[y0:y1, x0:x1] + 0.9 * ince * w * (1 - 0.6 * t), z[y0:y1, x0:x1])
    return z


# Kaynak Sırası çevresindeki büyük çukurlar (kaynaktaki alçak ovalar ve göl yerleri): bölgesel düzeyin 150 m altına kadar doldurulur
CUKUR = {"bolge": [(860, 230), (1180, 230), (1180, 560), (860, 560)], "olcek_km": 90.0, "pay": 150.0}


def cukur_doldur(z, kara, s):
    ny, nx = z.shape; hk = O.KM_PX / s
    im = Image.new("F", (nx, ny), 0.0)
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in CUKUR["bolge"]], fill=1.0)
    W = ndimage.gaussian_filter(np.asarray(im), 40 / hk)
    k = kara.astype(float)
    duz = ndimage.gaussian_filter(np.where(kara, z, 0.0), CUKUR["olcek_km"] / hk) / np.maximum(ndimage.gaussian_filter(k, CUKUR["olcek_km"] / hk), 1e-3)
    taban = duz - CUKUR["pay"]
    yeni = np.where(z < taban, taban - 0.3 * (taban - z) ** 0.8, z)   # çukurun içi tamamen düzleşmesin
    return np.where(kara, z * (1 - W) + np.maximum(yeni, z) * W, z)


# Mavi Dağlar ve çevresi Mor çarpışmasından az etkilenip hafifçe kabarır: kuzeyde yaklaşık 150 m, güneyde (Mor'a yakın) 350 m
MAVI = {"cizgi": [(750, 212), (744, 300), (744, 360), (724, 420), (690, 480)], "kabarti": [150, 190, 240, 300, 350], "yari_km": 160.0}


def mavi_kabarti(z, kara, s):
    from scipy.spatial import cKDTree
    c = np.array(MAVI["cizgi"], float); n = 60
    pts = np.vstack([c[i] + (c[i + 1] - c[i]) * t for i in range(len(c) - 1) for t in np.linspace(0, 1, n)[:, None]]) * s
    v = np.array(MAVI["kabarti"], float)
    A = np.concatenate([v[i] + (v[i + 1] - v[i]) * np.linspace(0, 1, n) for i in range(len(v) - 1)])
    ny, nx = z.shape
    yy, xx = np.mgrid[0:ny:4, 0:nx:4]
    d, i = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1))
    k = (A[i] * np.exp(-(d * O.KM_PX / s / MAVI["yari_km"]) ** 2)).reshape(xx.shape)
    k = ndimage.zoom(k, (ny / k.shape[0], nx / k.shape[1]), order=1)[:ny, :nx]
    return np.where(kara, z + k, z)


# Sarı Sıradağları'nın uçları: kuzeyde iç denize, güneyde okyanusa yaklaşırken alçalır (kıyıya dik kesilmiş görünmesin)
SARI = {"cizgi": [(800, 930), (785, 965), (755, 1005), (735, 1060), (725, 1130), (722, 1200), (728, 1250), (745, 1330), (755, 1400)],
        "serit_km": 110.0, "kuzey": (925, 1070), "guney": (1290, 1420), "en_az": 0.3, "taban": 350.0,
        "yayla": [(500, 900), (620, 940), (760, 930), (700, 1060), (690, 1200), (700, 1340), (640, 1400), (560, 1250), (500, 1100)],
        "yayla_kat": 0.5}


def sari_uc(z, kara, s):
    from scipy.spatial import cKDTree
    g = SARI
    c = np.array(g["cizgi"], float)
    pts = np.vstack([c[i] + (c[i + 1] - c[i]) * t for i in range(len(c) - 1) for t in np.linspace(0, 1, 40)[:, None]]) * s
    ny, nx = z.shape
    yy, xx = np.mgrid[0:ny:4, 0:nx:4]
    d, _ = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1))
    W = np.clip((g["serit_km"] - d.reshape(xx.shape) * O.KM_PX / s) / 60, 0, 1)
    W = ndimage.zoom(W, (ny / W.shape[0], nx / W.shape[1]), order=1)[:ny, :nx]
    y = np.arange(ny)[:, None] / s
    k0, k1 = g["kuzey"]; g0, g1 = g["guney"]
    f = np.clip((y - k0) / (k1 - k0), 0, 1) * np.clip((g1 - y) / (g1 - g0), 0, 1)
    f = g["en_az"] + (1 - g["en_az"]) * f * f * (3 - 2 * f)
    b = g["taban"]
    z = np.where(kara & (z > b), b + (z - b) * (1 - W * (1 - f)), z)
    # Orta İran karşılığı (4'ün doğusu): şeridin dışında kabartı yarıya
    im = Image.new("F", (nx, ny), 0.0)
    ImageDraw.Draw(im).polygon([(x * s, y_ * s) for x, y_ in g["yayla"]], fill=1.0)
    Y = ndimage.gaussian_filter(np.asarray(im), 50 / (O.KM_PX / s)) * (1 - W)
    return np.where(kara & (z > b), b + (z - b) * (1 - Y * (1 - g["yayla_kat"])), z)


# Avrupa karşılığındaki Urallar düz bir çizgi halinde Mavi çizgisine düşüyor; Mavi Dağlar başka yere taşındığı için bastırılır
URAL = {"cizgi": [(800, 100), (808, 530)], "yari_km": 110.0, "taban": 150.0, "kat": 0.2}


def ural_bastir(z, kara, s):
    from scipy.spatial import cKDTree
    c = np.array(URAL["cizgi"], float)
    pts = np.vstack([c[0] + (c[1] - c[0]) * t for t in np.linspace(0, 1, 300)[:, None]]) * s
    ny, nx = z.shape
    yy, xx = np.mgrid[0:ny:4, 0:nx:4]
    d, _ = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1))
    W = np.clip((URAL["yari_km"] - d.reshape(xx.shape) * O.KM_PX / s) / 50, 0, 1)
    W = ndimage.zoom(W, (ny / W.shape[0], nx / W.shape[1]), order=1)[:ny, :nx]
    b = URAL["taban"]
    return np.where(kara & (z > b), b + (z - b) * (1 - W * (1 - URAL["kat"])), z)


MOR_SIRT = [(1075, 615), (1150, 562), (1300, 562), (1500, 614), (1715, 674), (1870, 700)]


def on_ova_agirlik(ny, nx, s, lab, adlar):
    """Mor sırtının güneyinde, 3 üzerinde ön ülke havzası: sırttan 30 ile 80 km sonra başlar, 630 ile 850 km arasında söner."""
    from scipy.spatial import cKDTree
    c = np.array(MOR_SIRT, float)
    pts = np.vstack([c[i] + (c[i + 1] - c[i]) * t for i in range(len(c) - 1) for t in np.linspace(0, 1, 60)[:, None]])
    yy, xx = np.mgrid[0:ny:4, 0:nx:4]
    d, _ = cKDTree(pts * s).query(np.stack([xx.ravel(), yy.ravel()], 1))
    d = d.reshape(xx.shape) * O.KM_PX / s
    w = np.clip((d - 30) / 50, 0, 1) * np.clip((850 - d) / 220, 0, 1)
    w = ndimage.zoom(w, (ny / w.shape[0], nx / w.shape[1]), order=1)[:ny, :nx]
    uc = lab == adlar.index("3") + 1
    return ndimage.gaussian_filter(w * uc, 15 / (O.KM_PX / s))


def on_ova(z, kara, s, lab, adlar):
    """Mor Ön Ovası: 3'ün kuzeyi sıradağın yükü altında esner (tarihte 42 MYÖ); yüzey 40 ile 200 m'ye iner, doku kalır."""
    w = on_ova_agirlik(*z.shape, s, lab, adlar)
    return np.where(kara & (z > 40), 40 + (z - 40) * (1 - 0.82 * w), z)


def bilesik():
    """Tam çözünürlükte (maske boyutu, 2,1 km) karşılıkların ağırlıklı birleşimi."""
    global GOL
    kara = np.asarray(Image.open(MASKE).convert("L")) > 127
    ny, nx = kara.shape; s = nx / O.GEN
    GOL = np.zeros((ny, nx), np.float32)
    lab, adlar = parca_etiket(ny, nx)
    r = np.random.default_rng(14)
    def gur(km):
        g = ndimage.gaussian_filter(r.standard_normal((ny // 4, nx // 4)), km / (O.KM_PX / s) / 4, mode="wrap")
        return ndimage.zoom(g / g.std(), (ny / g.shape[0], nx / g.shape[1]), order=1)[:ny, :nx]
    # hafif alan bükmesi: karşılıklar birebir kopya olmasın (görüntü pikseli; yaklaşık 40 km)
    bukme = (gur(500) * 8 + gur(150) * 3, gur(500) * 8 + gur(150) * 3)
    toplam = np.zeros((ny, nx), np.float32); wtop = np.zeros((ny, nx), np.float32)
    genis = []
    kaynaklar = {}
    # ağırlık sınırlarını kıvır: karşılıklar arasındaki geçiş düz çizgi olmasın (yaklaşık ±70 km)
    II, JJ = np.indices((ny, nx), dtype=np.float32)
    kd = (gur(350) * 22 + gur(90) * 7) * s, (gur(350) * 22 + gur(90) * 7) * s
    for k in KARSILIK:
        w = agirlik(k, lab, adlar, ny, nx, s)
        w = ndimage.map_coordinates(w, [II + kd[1], JJ + kd[0]], order=1, mode="nearest").astype(np.float32) * kara * k.get("oncelik", 1.0)
        z, _ = ornekle(k, ny, nx, s, w, kaynaklar, bukme)
        toplam += w * z; wtop += w
        genis.append((k, w))
        if k["ad"] == "Tarım":
            doku_t = z.copy()
        log(f"{k['ad']}: tamam (en yüksek {z.max():.0f} m)")
    # boşluk kalan kara: en yakın karşılığın geniş yumuşatılmış ağırlığıyla
    bos = kara & (wtop < 0.05)
    if bos.any():
        log(f"boş kara hücresi {bos.sum()}")
        for k, w in genis:
            wb = ndimage.gaussian_filter(w, 40) * bos
            z, _ = ornekle(k, ny, nx, s, wb, kaynaklar, bukme)
            toplam += wb * z; wtop += wb
    z = toplam / np.maximum(wtop, 1e-6)
    # Tarım dokusu tasarlanan alanın tamamında gerekir
    # Mor'un batı ucu: çarpışma oraya geç ve yavaş ulaştı (35 MYÖ), kabuk az kalınlaştı; kuşak batıya doğru incelir ve alçalır
    im = Image.new("F", (nx, ny), 0.0)
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in [(960, 420), (1380, 420), (1380, 700), (960, 700)]], fill=1.0)
    Wb = ndimage.gaussian_filter(np.asarray(im), 70 / (O.KM_PX / s))
    fx = np.clip((np.arange(nx) / s - 1020) / (1380 - 1020), 0, 1)[None, :]
    f = 0.42 + 0.58 * fx * fx * (3 - 2 * fx)
    z = np.where(z > 400, 400 + (z - 400) * (1 - Wb * (1 - f)), z)
    # sıranın kuzeyindeki loba çanak tabanı gibi davran: doku kalır, kabartı dörtte bire iner
    im = Image.new("F", (nx, ny), 0.0)
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in [(1040, 420), (1320, 420), (1320, 540), (1150, 560), (1040, 590)]], fill=1.0)
    Wl = ndimage.gaussian_filter(np.asarray(im), 40 / (O.KM_PX / s))
    z = np.where(z > 850, 850 + (z - 850) * (1 - 0.75 * Wl), z)
    z = on_ova(z, kara, s, lab, adlar)
    z = sirt_taban(z, kara, s)
    z = cukur_doldur(z, kara, s)
    z = ural_bastir(z, kara, s)
    z = mavi_kabarti(z, kara, s)
    z = sari_uc(z, kara, s)
    if TASARIM.get("etkin"):
        k_t = TASARIM["doku"]
        im = Image.new("L", (nx, ny), 0)
        ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in TASARIM["alan"]], fill=1)
        alan = ndimage.binary_dilation(np.asarray(im) > 0, iterations=int(80 * s))
        doku_t, _ = ornekle(k_t, ny, nx, s, alan.astype(np.float32), kaynaklar, bukme)
        z = tasarla(z, kara, s, doku_t)
        log("tasarlanan bölge işlendi")
    # kıyı rampası: kaynakta iç kesim olan yer hedefte kıyıya düşerse yumuşak iniş
    if KIYI_RAMPA:
        dk = ndimage.distance_transform_edt(kara) * O.KM_PX / s
        u = np.clip(dk / 45.0, 0, 1)
        z = z * (0.3 + 0.7 * u * u * (3 - 2 * u))
    if SIRT_GUNEY.get("etkin", True):
        z = sirt_guney(z, kara, s, kaynaklar)
    z = ekvator_kalkan(z, kara, s)
    z = np.where(kara, np.maximum(z, 1.0), 0.0)
    z = dogu_mor(z, kara, s)
    z = guney_yarimada(z, kara, s)
    z = np.where(kara, np.maximum(z, 1.0), 0.0)
    log("doğu Mor ve güney yarımada işlendi")
    np.save(f"{CIKTI}/{CIKTI_AD}_z.npy", z.astype(np.float32))
    np.save(f"{CIKTI}/{CIKTI_AD}_gol.npy", (GOL > 0.5) & kara)
    log(f"bileşik en yüksek {z.max():.0f} m")


def golge(z, h_m):
    gy, gx = np.gradient(ndimage.gaussian_filter(z, 0.6), h_m)
    a, e = np.radians(315), np.radians(40)
    lx, ly, lz = np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)
    nx_, ny_ = -gx * 3, gy * 3
    return np.clip(0.45 + 0.7 * (nx_ * lx + ny_ * ly + lz) / np.sqrt(nx_ ** 2 + ny_ ** 2 + 1), 0.25, 1.1)


def onizle(adlar_sec):
    s = 0.5
    ny, nx = int(O.YUK * s), int(O.GEN * s)
    kara = np.asarray(Image.open("maske.png").convert("L").resize((nx, ny), Image.BOX)) > 127
    lab, adlar = parca_etiket(ny, nx)
    kaynaklar = {}
    for k in KARSILIK:
        if adlar_sec and k["ad"] not in adlar_sec:
            continue
        im = Image.new("L", (nx, ny), 0)
        ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in k["bolge"]], fill=255)
        alan = ndimage.binary_dilation(np.asarray(im) > 0, iterations=60)
        z, deniz = ornekle(k, ny, nx, s, alan.astype(float), kaynaklar)
        g = golge(z, O.KM_PX / s * 1e3)
        rgb = np.stack([np.interp(z, [0, 500, 1500, 3000, 6000], c) for c in
                        ([90, 170, 200, 160, 240], [140, 170, 160, 130, 240], [80, 100, 110, 110, 240])], -1) * g[..., None]
        rgb = np.where((deniz > 0.5)[..., None], np.array([70, 110, 170]) * g[..., None], rgb)
        rgb = np.where(alan[..., None], rgb, 30)
        kenar = kara ^ ndimage.binary_erosion(kara)
        rgb[kenar] = [255, 40, 40]
        img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        d.line([(x * s, y * s) for x, y in k["bolge"] + k["bolge"][:1]], fill=(255, 255, 0), width=1)
        for tx, ty, _, _ in k.get("nokta", []) + ([k["benzerlik"][:4]] if "benzerlik" in k else []):
            d.ellipse([tx * s - 4, ty * s - 4, tx * s + 4, ty * s + 4], outline=(0, 255, 255), width=2)
        # kırp
        xs = [p[0] * s for p in k["bolge"]]; ys = [p[1] * s for p in k["bolge"]]
        img = img.crop((max(0, min(xs) - 80), max(0, min(ys) - 80), min(nx, max(xs) + 80), min(ny, max(ys) + 80)))
        img.save(f"{ONIZ}/oniz_{k['ad']}.png")
        log(f"{k['ad']}: önizleme")


def etiketler():
    """Karşılıkların yer şekli adları: kaynak (boylam, enlem) → hedef görüntü pikseli (bükmesiz yaklaşık)."""
    out = []
    for k in KARSILIK:
        if not k.get("etiket"):
            continue
        _, geri = esleme(k)
        xy = geri(np.array([[e[1], e[2]] for e in k["etiket"]], float))
        out += [(e[0], (float(x), float(y)), e[3]) for e, (x, y) in zip(k["etiket"], xy)]
    return out


def etiketle(im, enlem_y=None, km_px=None, cikar=(), ekle=()):
    """enlem_y: enlem → çizim çerçevesi (2000 px) satırı; km_px: çizim pikseli km (ölçek çubuğu). Verilmezse tarihin ölçeği."""
    W, H = im.size; s = W / O.GEN
    enlem_y = enlem_y or (lambda la: (50 - la) * 111.2 / O.KM_PX)
    km_px = km_px or O.KM_PX
    d = ImageDraw.Draw(im)
    YK = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    f = lambda n, k=False: ImageFont.truetype(YK if k else YAZI, int(n * s))
    import arazi as AR
    for la in range(-30, 90, 5):
        y = enlem_y(la) * s
        if 0 < y < H:
            for x in range(0, W, int(24 * s)):
                d.line([(x, y), (x + 10 * s, y)], fill=(255, 255, 255), width=max(1, int(s)))
            d.text((6 * s, y + 2 * s), f"{abs(la)}°{'K' if la >= 0 else 'G'}", fill=(255, 255, 255), font=f(13))
    yazi = [("1", (380, 330), 46, True), ("2", (1560, 120), 46, True), ("3", (1260, 1080), 46, True), ("4", (330, 1150), 46, True),
            ("5", (885, 1075), 34, True), ("6", (720, 790), 32, True), ("7", (1040, 1255), 30, True),
            ("İÇ DENİZ", (900, 700), 22, False), ("Batı Körfezi", (215, 790), 15, False), ("Güneydoğu Kanalı", (1060, 1150), 14, False),
            ("KUZEY OKYANUSU", (1100, 18), 22, False), ("DOĞU OKYANUSU", (1660, 1100), 22, False),
            ("GÜNEY OKYANUSU", (800, 1470), 22, False), ("Doğu Hendeği", (1590, 1250), 14, False)]
    yazi += [(t, (x - len(t) * n * 0.3, y - n * 0.6), n, False) for t, (x, y), n in etiketler() + (TASARIM["etiket"] if TASARIM.get("etkin") else [])]
    yazi = [q for q in yazi if q[0] not in cikar]
    yazi += [(t, (x - len(t) * n * 0.3, y - n * 0.6), n, k) for t, (x, y), n, k in ekle]   # ekle: metnin ortası
    for t, (x, y), n, k in yazi:
        d.text((x * s, y * s), t, fill=(25, 25, 25), font=f(n, k), stroke_width=max(1, int(2.5 * s)), stroke_fill=(250, 250, 245))
    kat = Image.new("RGBA", (int(260 * s), int(40 * s)), (0, 0, 0, 0))
    ImageDraw.Draw(kat).text((0, 0), "BATI OKYANUSU", fill=(25, 25, 25), font=f(20), stroke_width=max(1, int(2.5 * s)), stroke_fill=(250, 250, 245))
    kat = kat.rotate(90, expand=True)
    im.paste(kat, (int(4 * s), int(380 * s)), kat)
    x0, y0, gw, gh = 1640 * s, 1380 * s, 300 * s, 14 * s
    for kk in range(int(gw)):
        zz = -4000 + 13000 * kk / gw
        c = AR.renk(AR.HIPSO, np.array([max(zz, 0)]))[0] if zz >= 0 else AR.renk(AR.DENIZ, np.array([zz]))[0]
        d.line([(x0 + kk, y0), (x0 + kk, y0 + gh)], fill=tuple(int(v) for v in c))
    for zz in (-4000, 0, 2000, 4000, 6000, 8000):
        xx = x0 + (zz + 4000) / 13000 * gw
        d.line([(xx, y0 + gh), (xx, y0 + gh + 4 * s)], fill=(255, 255, 255))
        d.text((xx - 10 * s, y0 + gh + 5 * s), f"{zz}", fill=(255, 255, 255), font=f(9))
    d.text((x0, y0 - 16 * s), "yükseklik (m)", fill=(255, 255, 255), font=f(11))
    x0, y0 = 1650 * s, 1480 * s; L = 1000 / km_px * s
    d.rectangle([x0, y0, x0 + L, y0 + 6 * s], fill=(255, 255, 255)); d.rectangle([x0, y0, x0 + L / 2, y0 + 6 * s], fill=(30, 30, 30))
    d.text((x0, y0 - 18 * s), "0        500      1000 km", fill=(255, 255, 255), font=f(12))
    return im


def buzul_golleri(z, kara):
    """1'in kuzeyindeki kalkanda (Ak Kalkan) buzulların kazıdığı küçük göller: alçak, düz, nemli kesimde."""
    ny, nx = kara.shape; s = nx / O.GEN
    r = np.random.default_rng(31)
    gol = np.zeros((ny, nx), bool)
    egim = ndimage.generic_gradient_magnitude(ndimage.gaussian_filter(z, 2), ndimage.sobel) / 8
    say, deneme = 0, 0
    while say < 380 and deneme < 200000:
        deneme += 1
        x = r.uniform(120, 820); y = r.uniform(60, 470)
        if x > 520 and y > 330:
            continue
        i, j = int(y * s), int(x * s)
        if not kara[i, j] or z[i, j] > 350 or egim[i, j] > 25:
            continue
        L = r.uniform(1.5, 6.5) * s; B = L * r.uniform(0.25, 0.5); a = np.radians(-40 + r.normal(0, 12))
        r0, r1 = max(i - 20, 0), min(i + 21, ny); c0, c1 = max(j - 20, 0), min(j + 21, nx)
        dy, dx = np.mgrid[r0:r1, c0:c1]; dy = dy - i; dx = dx - j
        u = (dx * np.cos(a) + dy * np.sin(a)) / L; v = (-dx * np.sin(a) + dy * np.cos(a)) / B
        m = (u * u + v * v < 1) & kara[r0:r1, c0:c1]
        if m.sum() < 3:
            continue
        gol[r0:r1, c0:c1] |= m
        say += 1
    return gol


def ciz():
    import arazi as AR
    z = np.load(f"{CIKTI}/benzer_z.npy").astype(float)
    kt = np.asarray(Image.open("maske.png").convert("L")) > 127
    nyt, nxt = kt.shape
    kara = AR.maske()
    zg = ndimage.zoom(z, (AR.NY / nyt, AR.NX / nxt), order=1)[:AR.NY, :AR.NX]
    lat = O.enlem(AR.RR / AR.G)
    P = AR.yagis(kara, np.where(kara, zg, 0.0), lat)
    # sıradağın önü nemli (dağa çarpan nemli hava): ön ova kuşağında yağış artar
    lab_g, adlar_g = parca_etiket(AR.NY, AR.NX)
    P = P + 0.6 * ndimage.gaussian_filter(on_ova_agirlik(AR.NY, AR.NX, AR.NX / O.GEN, lab_g, adlar_g), 160 / AR.H_KM)
    np.save(f"{CIKTI}/benzer_yagis.npy", P.astype(np.float32))
    Pt = ndimage.zoom(P, (nyt / AR.NY, nxt / AR.NX), order=1)[:nyt, :nxt]
    dk = ndimage.distance_transform_edt(kara) * AR.H_KM
    zd = AR.batimetri(kara, dk)
    zdt = ndimage.zoom(zd, (nyt / AR.NY, nxt / AR.NX), order=1)[:nyt, :nxt]
    zt = np.where(kt, z, np.minimum(zdt, -5.0))
    np.save(f"{CIKTI}/benzer_son_z.npy", zt.astype(np.float32))
    log("nehirler")
    # düz yüzeylerde (kaynaktaki göl ve tuz düzlükleri) akış yönü kararsız: hafif pürüzle düz çizgi nehirler önlenir
    pur = ndimage.gaussian_filter(np.random.default_rng(12).standard_normal(z.shape), 3.0)
    nh = AR.nehirler(z + 4.0 * pur / pur.std(), kt, Pt, AR.H_M / 2)
    log(f"nehir parçası {len(nh)}")
    gol = np.zeros_like(kt)  # göller şimdilik çizilmez (sahip: su kaynaklarına şu an gerek yok)
    im, _, _ = AR.ciz(zt, kt, Pt, None, gol, 1, AR.H_M / 2, nh, kar_kurak=0.0, kar_bolge=True)
    im.save(f"{CIKTI}/topografya.png")
    duz, _, _ = AR.ciz(zt, kt, Pt, None, gol, 1, AR.H_M / 2, None, kar_kurak=0.0, kar_bolge=True, kenar_ciz=False)
    duz.save(f"{CIKTI}/topografya_duz.png")  # kontursuz: kıyı çizgisi ve nehir yok (atlas kabartma kaynağı)
    etiketle(im.copy()).save(f"{CIKTI}/topografya_etiketli.png")
    np.save(f"{CIKTI}/son_z_tam.npy", np.where(gol, zt, zt).astype(np.float32))
    np.save(f"{CIKTI}/son_z.npy", ndimage.zoom(zt, (AR.NY / nyt, AR.NX / nxt), order=1)[:AR.NY, :AR.NX].astype(np.float32))
    log("çizim tamam")


if __name__ == "__main__":
    adim = sys.argv[1] if len(sys.argv) > 1 else "onizle"
    if adim == "onizle":
        onizle(sys.argv[2:])
    if adim == "bilesik":
        bilesik()
    if adim == "ciz":
        ciz()
