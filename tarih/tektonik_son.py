"""Atlas için son tektonik paket (18 Aralık). Tek kaynak olaylar.py; atlas deposuna dokunmaz.

Kurar: (1) bütün alt blokların bugünkü sınırları, (2) okyanuslar dahil küresel bugünkü levha haritası (atlas tuvali 4096 × 2048),
(3) okyanus tabanı yaşı, (4) 3400 MYÖ'den bugüne küre üstünde geri kurgu (bloklar, okyanuslar, sırtlar, hendekler),
(5) tarih, sınır çizelgesi, soy ağacı, denetim. Çıktı: atlas_tektonik_son/
Kullanım: python3 tektonik_son.py ANA_16K.png
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.spatial import cKDTree
from matplotlib.path import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import olaylar as O
import animasyon as AN
import atlas_tarih_paketi as TP
import merak_levha as ML
from atlas_tarih_paketi import parca_kimligi

Image.MAX_IMAGE_PIXELS = None
CIK = "atlas_tektonik_son"
OX, SX, OY, SY = -541.31, 0.322635, -269.93, 0.3232725          # 16k piksel → atlas tuvali (tuval_alan_ortalama.py ile aynı)
TW, TH = 4096, 2048
H16, W16 = 7719, 16000
RKM = 6371.0
KM_PX = 4.88                                                     # çerçeve pikseli (enlemde 0,0439°)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


# ------------------------------------------------------------------------------------------- küre yardımcıları
def birim(lat, lon):
    a, b = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1)


def enboy(v):
    v = v / np.linalg.norm(v, axis=-1, keepdims=True)
    return np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1))), np.degrees(np.arctan2(v[..., 1], v[..., 0]))


def dondurme(eksen, aci_rad):
    k = np.asarray(eksen, float); n = np.linalg.norm(k)
    if n < 1e-12 or abs(aci_rad) < 1e-12: return np.eye(3)
    k = k / n; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(aci_rad) * K + (1 - np.cos(aci_rad)) * K @ K


def yer_degistir(p, dogu_km, kuzey_km):
    """p (birim vektör) noktasını yüzeyde (doğu, kuzey) km kadar taşıyan dönme matrisi."""
    d = np.hypot(dogu_km, kuzey_km)
    if d < 1e-6: return np.eye(3)
    lat, lon = enboy(p)
    b = np.radians(lon); a = np.radians(lat)
    E = np.array([-np.sin(b), np.cos(b), 0.0]); N = np.array([-np.sin(a) * np.cos(b), -np.sin(a) * np.sin(b), np.cos(a)])
    yon = (dogu_km * E + kuzey_km * N) / d
    return dondurme(np.cross(p, yon), d / RKM)


def buyuk_daire(p, q):
    c = np.cross(p, q); s = np.linalg.norm(c)
    return dondurme(c, np.arctan2(s, float(p @ q))) if s > 1e-12 else np.eye(3)


def ara(kf, t):
    ts = np.array([k[0] for k in kf], float)
    return tuple(float(np.interp(t, ts, [k[j] for k in kf])) for j in range(1, len(kf[0])))


# ------------------------------------------------------------------------------------------- çerçeveler
class Cerceve:
    def __init__(self):
        from gercek_merak import kayit
        self.ileri, self.geri = kayit(H16, W16)
        self.ksx, self.ksy = 3808 / O.GEN, 2914 / O.YUK

    def c_ll(self, x, y):                                       # çerçeve px → (enlem, boylam)
        y16, x16 = self.ileri(np.asarray(y, float) * self.ksy, np.asarray(x, float) * self.ksx)
        return self.p16_ll(x16, y16)

    @staticmethod
    def p16_ll(x16, y16):
        c = OX + SX * np.asarray(x16, float); r = OY + SY * np.asarray(y16, float)
        return 90 - (r + 0.5) * 180 / TH, -180 + (c + 0.5) * 360 / TW

    @staticmethod
    def ll_p16(lat, lon):
        r = (90 - np.asarray(lat, float)) * TH / 180 - 0.5; c = (np.asarray(lon, float) + 180) * TW / 360 - 0.5
        return (c - OX) / SX, (r - OY) / SY

    def p8_c(self, x8, y8):                                     # 8k px → çerçeve px
        y16 = (np.asarray(y8, float) + 0.5) * H16 / 3859 - 0.5; x16 = (np.asarray(x8, float) + 0.5) * W16 / 8000 - 0.5
        my, mx = self.geri(y16, x16); return mx / self.ksx, my / self.ksy

    @staticmethod
    def p8_ll(x8, y8):
        y16 = (np.asarray(y8, float) + 0.5) * H16 / 3859 - 0.5; x16 = (np.asarray(x8, float) + 0.5) * W16 / 8000 - 0.5
        return Cerceve.p16_ll(x16, y16)


CF = Cerceve()


def dalga(shape, tohum, genlik, olcek):
    r = np.random.RandomState(tohum); g = ndimage.gaussian_filter(r.randn(*shape), olcek, mode="wrap"); return g / g.std() * genlik


def cizgi_uzaklik(P, pl):
    """P (..., 2) noktalarının çoklu çizgiye uzaklığı ve işareti (+: ilerleme yönünün sağı, görüntüde)."""
    pl = np.array(pl, float); en = np.full(P.shape[:-1], 1e9); isr = np.zeros(P.shape[:-1])
    for a, b in zip(pl[:-1], pl[1:]):
        d = b - a; t = np.clip(((P[..., 0] - a[0]) * d[0] + (P[..., 1] - a[1]) * d[1]) / (d @ d), 0, 1)
        u = np.hypot(P[..., 0] - a[0] - t * d[0], P[..., 1] - a[1] - t * d[1])
        s = (P[..., 0] - a[0]) * d[1] - (P[..., 1] - a[1]) * d[0]
        m = u < en; en = np.where(m, u, en); isr = np.where(m, np.sign(s), isr)
    return en, isr * en


# ------------------------------------------------------------------------------------------- 1. alt bloklar
def alt_bloklar(kimlik):
    """Parça kimliğinden alt blok kimliği (8k). Sınırlar çerçeve pikselinde; adlı yerler benzer.etiketler() konumlarından."""
    y8, x8 = np.mgrid[0:3859, 0:8000]
    fx, fy = CF.p8_c(x8, y8); P = np.stack([fx, fy], -1)
    sh = kimlik.shape
    S = kimlik.copy()
    ALT = O.ALT_BLOKLAR; kid = {k: v["kimlik"] for k, v in ALT.items()}
    guven = {}
    # parça 1: Ulu kuşağı (batı kenarı, Ulu Dağlar çizgisinin 30 px doğusuna kadar), Ata ofiyolit dilimi (mavi çizginin batısında 14 px), Ak sınırı y≈470
    p1 = kimlik == 1
    ulu = [a for a in O.KUSAKLAR if a[0] == "Ulu Dağlar"][0][1]
    ux = np.interp(fy, [p[1] for p in ulu], [p[0] for p in ulu])
    ulu_m = p1 & (fx < ux + 30 + dalga(sh, 11, 7, 25)) & (fy > 150 + dalga(sh, 12, 15, 40)) & (fy < 720 + dalga(sh, 13, 15, 40))
    _, mv = cizgi_uzaklik(P, [(p[0], p[1]) for p in O.CIZGI["mavi"]] + [(816, 700)])
    ata_m = p1 & ~ulu_m & (mv > -16 + dalga(sh, 14, 3, 20)) & (fy < 640)
    ak_m = p1 & ~ulu_m & ~ata_m & (fy < 470 + dalga(sh, 15, 22, 45))
    S[ulu_m] = kid["ulu"]; S[ata_m] = kid["ata_ofiyolit"]; S[ak_m] = kid["ak"]; S[p1 & ~ulu_m & ~ata_m & ~ak_m] = kid["ak_guney"]
    guven.update(ulu="seçimim: Ulu Dağlar çizgisinin 30 çerçeve px (~150 km) doğusuna kadar", ata_ofiyolit="seçimim: mavi çizginin batısında ~70 km",
                 ak="seçimim: Ak Kalkan etiketi (y≈300) ile 1'in orta kesimi arası, y≈470", ak_guney="seçimim: 1'in orta ve güney kesimi")
    # parça 2: Batı eklentileri (mavi çizginin 75 px doğusuna), Kaçış (GD köşe), Kır (Kaynak Sırası doğusu, Uzak Sıra güneyi, Derin Göl yarığı batısı), Boz kalan
    p2 = kimlik == 2
    mx_ = np.interp(fy, [p[1] for p in O.CIZGI["mavi"]], [p[0] for p in O.CIZGI["mavi"]])
    bati = p2 & (fx < mx_ + 75 + dalga(sh, 21, 10, 30))
    kacis = p2 & ~bati & (fx > 1830 + dalga(sh, 22, 15, 30)) & (fy > 395 + dalga(sh, 23, 15, 30))
    uz = [a for a in O.KUSAKLAR if a[0] == "Uzak Sıra"][0][1]
    uy = np.interp(fx, [p[0] for p in uz], [p[1] for p in uz])
    kir = p2 & ~bati & ~kacis & (fx > 952 + dalga(sh, 24, 14, 35)) & (fy > uy + 20 + dalga(sh, 25, 14, 40)) & (fx < 1690 + dalga(sh, 26, 22, 40))
    S[bati] = kid["bati_ek"]; S[kacis] = kid["kacis"]; S[kir] = kid["kir"]; S[p2 & ~bati & ~kacis & ~kir] = kid["boz"]
    guven.update(bati_ek="seçimim: Mavi dikişinin ~370 km doğusuna kadar", kacis="seçimim: 2'nin GD köşesi (x>1830, y>395 çerçeve px)",
                 kir="Kaynak Sırası (x≈952) doğusu, Uzak Sıra çizgisi (dosyada) güneyi, Derin Göl yarığı batısı (x≈1690, seçimim)", boz="2'nin kalanı: kuzey, batı kolu ve doğu")
    # parça 3: Kızıl Basamaklar çokgeni = çekirdek; mor çizgisi boyunca 12 px ofiyolit dilimi; kalan kenar orojeni
    p3 = kimlik == 4
    pk = [a for a in O.PLATOLAR if a[0] == "Kızıl Basamaklar"][0][1]
    ic = Path(np.array(pk, float)).contains_points(P.reshape(-1, 2)).reshape(sh)
    mor_u, _ = cizgi_uzaklik(P, [(1060, 640)] + O.CIZGI["mor"] + [(1745, 705)])
    of = p3 & (mor_u < 12 + dalga(sh, 31, 3, 20))
    S[p3 & ic] = kid["kizil"]; S[p3 & of & ~ic] = kid["yeni_mor_ofiyolit"]; S[p3 & ~ic & ~of] = kid["kizil_kenar"]
    guven.update(kizil="çizgi dosyada (Kızıl Basamaklar platosu)", yeni_mor_ofiyolit="seçimim: 3'ün kuzey kenarında ~60 km", kizil_kenar="çekirdek dışı kalan")
    # parça 4: Köz Masifleri dikişi (dosyada), ±15 px ofiyolit kuşağı
    p4 = kimlik == 5
    pl = [tuple(p) for p in [a for a in O.KUSAKLAR if a[0] == "Köz Masifleri"][0][1]]
    pl = [(pl[0][0] - 250, pl[0][1] - 125)] + pl + [(pl[-1][0] + 250, pl[-1][1] + 100)]
    _, isr = cizgi_uzaklik(P, pl); isr = isr + dalga(sh, 41, 5, 30)
    S[p4 & (isr < -15)] = kid["yay_temeli"]; S[p4 & (isr > 15)] = kid["koz"]; S[p4 & (np.abs(isr) <= 15)] = kid["koz_ofiyolit"]
    guven.update(yay_temeli="Köz Masifleri dikişinin (dosyada) kuzeyi", koz="dikişin güneyi", koz_ofiyolit="dikiş boyunca ±75 km (genişlik seçimim)")
    return S, guven


# ------------------------------------------------------------------------------------------- ana hatlar (8k etiket → enlem boylam)
def ana_hatlar(maske, en_az=40, adim=2):
    m = ndimage.binary_opening(maske, iterations=1) if maske.sum() > 4 * en_az else maske
    lab, n = ndimage.label(m); hatlar = []
    for j, sl in enumerate(ndimage.find_objects(lab), 1):
        if sl is None or (lab[sl] == j).sum() < en_az: continue
        y0, x0 = sl[0].start - 2, sl[1].start - 2
        alt = np.pad((lab[sl] == j).astype(float), 2)
        cs = plt.contour(ndimage.gaussian_filter(alt, 0.8), levels=[0.5]); segs = cs.allsegs[0]; plt.close("all")
        if not segs: continue
        s = max(segs, key=len); s = s[::max(1, len(s) // 220 if adim else 1)]
        la, lo = CF.p8_ll(s[:, 0] + x0, s[:, 1] + y0)
        hatlar.append(np.stack([la, lo], 1))
    return hatlar


# ------------------------------------------------------------------------------------------- 2. bugünkü küresel levhalar
def merdiven(u, f, tohum, en_az, en_cok, oynama):
    """Düzgün sınır fonksiyonunu f(u) sırt parçaları ve aralarındaki dönüşüm faylarına böler (merdiven)."""
    r = np.random.RandomState(tohum); g = f.copy(); i = 0; n = len(u); du = abs(u[1] - u[0])
    while i < n:                                   # her parça eğilimi izler, parçalar arasında sıçrama = dönüşüm fayı
        L = max(1, int(r.uniform(en_az, en_cok) / du)); j = min(n, i + L)
        g[i:j] = f[i:j] + r.uniform(-oynama, oynama); i = j
    return g + ndimage.gaussian_filter1d(r.randn(n), 6) * oynama * 0.15


def zarf(a, x, pencere, en):
    """kıyı zarfı: boşlukları kapatan kayan en büyük/en küçük (pencere derece), dışarıda kenar değeri."""
    ok = ~np.isnan(a); dx = abs(x[1] - x[0]); w = max(1, int(pencere / dx))
    b = np.where(ok, a, -np.inf if en == "max" else np.inf)
    b = (ndimage.maximum_filter1d if en == "max" else ndimage.minimum_filter1d)(b, 2 * w + 1)
    ok2 = np.isfinite(b); return np.interp(x, x[ok2][::-1] if x[0] > x[-1] else x[ok2], b[ok2][::-1] if x[0] > x[-1] else b[ok2])


def kuresel_levhalar(S, kara8):
    lat = 90 - (np.arange(TH) + 0.5) * 180 / TH; lon = -180 + (np.arange(TW) + 0.5) * 360 / TW
    LA, LO = np.meshgrid(lat, lon, indexing="ij")
    X16, Y16 = CF.ll_p16(LA, LO)
    x8 = np.floor((X16 + 0.5) * 8000 / W16).astype(int); y8 = np.floor((Y16 + 0.5) * 3859 / H16).astype(int)
    ic = (x8 >= 0) & (x8 < 8000) & (y8 >= 0) & (y8 < 3859)
    blok = np.zeros((TH, TW), np.uint8); blok[ic] = S[y8[ic], x8[ic]]
    # blok kimliği → bugünkü levha
    lev_of = {1: 1, 3: 1, 9: 1, 11: 1, 12: 1, 13: 1, 14: 1, 21: 1, 22: 1, 23: 1, 51: 1, 52: 1, 53: 1, 41: 2, 42: 2, 43: 2, 6: 3, 8: 4, 7: 5, 24: 12}
    kara = blok > 0
    L = np.zeros((TH, TW), np.uint8)
    for b, l in lev_of.items(): L[blok == b] = l
    # kıta kıyı noktaları: geodezik uzaklık için
    kk = kara & ~ndimage.binary_erosion(kara)
    ky, kx = np.nonzero(kk); KT = cKDTree(birim(lat[ky], lon[kx]))
    V = birim(LA, LO).reshape(-1, 3)
    d_ch, idx = KT.query(V, workers=-1); d = (2 * np.arcsin(np.clip(d_ch / 2, 0, 1)) * RKM).reshape(TH, TW)
    G = O.OKYANUS_GEOMETRI
    # her enlem satırında kıtanın en batı ve en doğu kara boylamı; her boylam sütununda en kuzey ve en güney kara enlemi
    satir_var = kara.any(1); sut_var = kara.any(0)
    batik = np.where(satir_var, lon[np.argmax(kara, 1)], np.nan); dogk = np.where(satir_var, lon[TW - 1 - np.argmax(kara[:, ::-1], 1)], np.nan)
    kuzk = np.where(sut_var, lat[np.argmax(kara, 0)], np.nan); guzk = np.where(sut_var, lat[TH - 1 - np.argmax(kara[::-1], 0)], np.nan)
    def doldur(a, x):
        ok = ~np.isnan(a); return np.interp(x, x[ok], a[ok])
    cos = np.maximum(np.cos(np.radians(lat)), 0.2)
    bk = ndimage.gaussian_filter1d(zarf(batik, lat, 12, "min"), 25)
    lon_B = merdiven(lat, bk - G["bati_sirt_km"] / (111.2 * cos), 101, 3.0, 7.0, 1.2)
    lon_T = ndimage.gaussian_filter1d(bk - G["bati_hendek_km"] / (111.2 * cos), 30) + ndimage.gaussian_filter1d(np.random.RandomState(102).randn(TH), 40) * 1.5
    # Doğu Hendeği: her satırda kıtanın en doğu karasının zarfı + dogu_hendek_km (tarih.json'daki Doğu Hendeği çizgisi kıyıdan 0 ile 200 km);
    # karası olmayan satırlarda son değer korunur (güneyde kuzey güney uzanır)
    # yalnız kıtanın doğu yarısı (boylam > 0): karası batıda biten güney satırlarında hendek Doğu Dil'in güney ucundan dümdüz güneye iner
    kd = kara & (LO > 0); var_d = kd.any(1)
    dogk = np.where(var_d, lon[TW - 1 - np.argmax(kd[:, ::-1], 1)], np.nan)
    dk_ham = zarf(dogk, lat, 0.3, "max")
    tr = ndimage.gaussian_filter1d(zarf(dogk, lat, 2.0, "max"), 4) + G["dogu_hendek_km"] / (111.2 * cos)
    tr = np.maximum(tr, dk_ham + 0.5 * G["dogu_hendek_km"] / (111.2 * cos))
    lon_tr = ndimage.gaussian_filter1d(tr, 3)
    lon_D = merdiven(lat, ndimage.gaussian_filter1d(lon_tr, 20) + G["dogu_sirt_km"] / (111.2 * cos), 103, 3.0, 7.0, 1.2)
    # Kutup ve Güney sırtları (boylama göre enlem): kıtanın üstünde/altında; kıta dışında uzak enlemlere geçiş
    w = np.clip(1 - np.minimum(np.abs(lon - np.clip(lon, -45, 44)) / 35.0, 1), 0, 1); w = w * w * (3 - 2 * w)
    kz = ndimage.gaussian_filter1d(zarf(kuzk, lon, 30, "max"), 30) + G["kutup_sirt_km"] / 111.2
    lat_K = merdiven(lon, w * kz + (1 - w) * G["uzak_kutup_enlem"], 104, 4.0, 9.0, 0.2)
    gz = ndimage.gaussian_filter1d(zarf(guzk, lon, 30, "min"), 30) - G["guney_sirt_km"] / 111.2
    w2 = np.clip(1 - np.minimum(np.abs(lon - np.clip(lon, -45, 44)) / 70.0, 1), 0, 1); w2 = w2 * w2 * (3 - 2 * w2)
    lat_G = merdiven(lon, w2 * gz + (1 - w2) * G["uzak_guney_enlem"], 105, 4.0, 8.0, 0.4)
    # bölgeler
    LB = lon_B[:, None]; LT = lon_T[:, None]; LTR = lon_tr[:, None]; LD = lon_D[:, None]
    kut = LA >= lat_K[None, :]; gny = LA <= lat_G[None, :]
    havza = np.zeros((TH, TW), bool)
    hp = np.array(ML.HAVZA, float); hla_, hlo_ = CF.p8_ll(hp[:, 0], hp[:, 1])
    havza = Path(np.stack([hlo_, hla_], 1)).contains_points(np.stack([LO.ravel(), LA.ravel()], 1)).reshape(TH, TW)
    ep = np.array(O.SEMATIK_BLOKLAR["esik"]["cokgen_16k"], float); ela, elo = CF.p16_ll(ep[:, 0], ep[:, 1])
    esik = Path(np.stack([elo, ela], 1)).contains_points(np.stack([LO.ravel(), LA.ravel()], 1)).reshape(TH, TW)
    buyuk = (LO >= LD) | (LO <= LT)
    dogu = (LO >= LTR) & ~buyuk
    bati_ = (LO <= LB) & ~buyuk
    deniz = ~kara
    # en yakın kıta levhası (edilgen kenar)
    yak = L.copy()
    _, (ii, jj) = ndimage.distance_transform_edt(L == 0, sampling=(1.0, 0.75), return_indices=True)
    yak = L[ii, jj]
    P_ = np.where(kut, 9, np.where(gny, 10, np.where(esik, 13, np.where(havza, 6, np.where(buyuk, 11, np.where(dogu, 7, np.where(bati_, 8, yak))))))).astype(np.uint8)
    L = np.where(deniz, P_, L)
    # Doğu Okyanusu yalnız hendeğin doğusunda ve sırtın batısında; Güney/Kutup önceliği kıyıya yakın yerde kıtayı ezmesin
    L[kara] = np.array([0] + [lev_of.get(b, 0) for b in range(1, 256)], np.uint8)[blok[kara]]
    # Güneydoğu Kanalı: iki omuz (Kanal Omzu 3 ve 5) arasındaki deniz Doğu Havza değil, Doğu Dil / Orta / Uzun'un en yakınına (sırt ortada)
    kp = np.array([(23.6, -5.4), (21.6, -4.9), (19.4, -4.0), (17.2, -3.5), (16.0, -2.0), (14.0, 1.0), (11.5, 5.5), (10.0, 8.6),
                   (13.2, 4.6), (16.3, 2.8), (19.8, 1.7), (22.6, 0.9), (23.6, 0.6)])
    kanal = Path(np.stack([kp[:, 1], kp[:, 0]], 1)).contains_points(np.stack([LO.ravel(), LA.ravel()], 1)).reshape(TH, TW) & deniz
    m234 = np.isin(L, [2, 3, 4]) & kara
    _, (i2, j2) = ndimage.distance_transform_edt(~m234, sampling=(1.0, 0.95), return_indices=True)
    L[kanal] = L[i2, j2][kanal]
    # Ada Hendeği: Ada Bloğu'nun deniz payı kıyısından en çok ada_hendek_km; ötesi (Doğu Havza'ya bağlıysa) Doğu Havza
    ak_ = (L == 5) & kara; ay, ax = np.nonzero(ak_ & ~ndimage.binary_erosion(ak_))
    ad_ = (L == 5) & deniz; ry, rx = np.nonzero(ad_)
    dd, _ = cKDTree(birim(lat[ay], lon[ax])).query(birim(lat[ry], lon[rx]), workers=-1)
    uz = np.zeros(L.shape, bool); uz[ry, rx] = 2 * np.arcsin(np.clip(dd / 2, 0, 1)) * RKM > G["ada_hendek_km"]
    lb, n = ndimage.label(uz); dok = ndimage.binary_dilation(L == 6)
    tas = np.unique(lb[dok & uz]); tas = tas[tas > 0]
    L[np.isin(lb, tas)] = 6
    ciz = dict(lat=lat, lon=lon, lon_B=lon_B, lon_T=lon_T, lon_tr=lon_tr, lon_D=lon_D, lat_K=lat_K, lat_G=lat_G, kanal=kanal)
    return L, blok, d, ciz


def euler(lev, L, lat, lon):
    """Atlasın yöntemiyle: tohumdaki hız vektöründen Euler vektörü (rad/My) + kendi ekseninde dönme."""
    om = {}; tohum = {}
    for v in lev:
        k = v["kimlik"]; m = L == k
        dt = ndimage.distance_transform_edt(np.pad(m, ((0, 0), (1, 1)), mode="wrap"), sampling=(1.0, 0.7))[:, 1:-1]
        r_, c_ = np.unravel_index(np.argmax(dt), dt.shape); la, lo = lat[r_], lon[c_]
        if "tohum" in v: la, lo = v["tohum"]                    # okyanus levhaları: hikâyedeki hızın verildiği yer (seçimim)
        tohum[k] = (float(la), float(lo))
        aci, h = v["hiz"]
        if aci is None: om[k] = np.zeros(3); continue
        b = np.radians(lo); a = np.radians(la)
        E = np.array([-np.sin(b), np.cos(b), 0.0]); N = np.array([-np.sin(a) * np.cos(b), -np.sin(a) * np.sin(b), np.cos(a)])
        vv = (h * np.sin(np.radians(aci)) * E + h * np.cos(np.radians(aci)) * N) * 10.0     # km/My
        om[k] = np.cross(birim(la, lo), vv) / RKM + np.radians(v["donme"]) * birim(la, lo)
    return om, tohum


def bird(L, om, lat, lon, kara):
    """Sınır hücrelerinde göreli hız sınıfı (Bird 2003, 20°): çift → (yanal, yaklaşma, ayrılma, km)."""
    out = {}; hucre = {}
    Lw = np.pad(L, ((0, 0), (1, 1)), mode="wrap").astype(np.int32)
    kara_k = ndimage.binary_dilation(kara, iterations=2)          # kıyıdan ~20 km içindeki sınır hücresi "kara kesimi" sayılır
    dy_km = 180 / TH * 111.2
    for (u, v, dr, dc) in ((Lw[:, 1:-1][:-1], Lw[:, 1:-1][1:], 1, 0), (Lw[:, 1:-1], Lw[:, 2:], 0, 1)):
        f = u != v; rr, cc = np.nonzero(f)
        a = u[f]; b = v[f]
        la = lat[rr] if dr == 0 else (lat[rr] + lat[rr + 1]) / 2
        lo = lon[cc] if dc == 0 else lon[cc] + 180 / TW
        p = birim(la, lo) * RKM
        # sınır normali: komşuluk yönü (dikey komşuda kuzey güney, yatayda doğu batı); a'dan b'ye
        bb = np.radians(lo); aa = np.radians(la)
        E = np.stack([-np.sin(bb), np.cos(bb), np.zeros_like(bb)], -1); N = np.stack([-np.sin(aa) * np.cos(bb), -np.sin(aa) * np.sin(bb), np.cos(aa)], -1)
        nrm = -N if dr else E
        uzun = (360 / TW * 111.2 * np.cos(aa)) if dr else np.full(len(aa), dy_km)   # dikey komşu: yatay kenar; yatay komşu: dikey kenar
        for (x, y) in set(zip(a.tolist(), b.tolist())):
            s = (a == x) & (b == y)
            va = np.cross(om[x], p[s]); vb = np.cross(om[y], p[s]); vr = va - vb          # a'nın b'ye göre hızı (km/My)
            n = nrm[s]; comp = (vr * n).sum(1); sp = np.linalg.norm(vr, axis=1)
            tr = (np.abs(comp) < sp * np.sin(np.radians(20))) | (sp < 0.5)
            key = (min(x, y), max(x, y)); uz = uzun[s] * 0.79                       # raster merdiveninden gerçek uzunluğa (ortalama π/4)
            kk = kara_k[rr[s], cc[s]] | kara_k[rr[s] + dr, (cc[s] + dc) % TW]
            sn = np.where(tr, 0, np.where(comp > 0, 1, 2))
            hucre.setdefault(key, []).append((rr[s], cc[s], sn, uz))
            for kes, m in (("kara", kk), ("deniz", ~kk), ("hepsi", np.ones_like(kk))):
                q = out.setdefault(key, {}).setdefault(kes, np.zeros(4))
                q += [uz[tr & m].sum(), uz[~tr & (comp > 0) & m].sum(), uz[~tr & (comp < 0) & m].sum(), uz[m].sum()]
    res = {k: {kes: dict(yanal=round(v[0] / v[3], 2), yaklasma=round(v[1] / v[3], 2), ayrilma=round(v[2] / v[3], 2), uzunluk_km=int(v[3])) for kes, v in d_.items() if v[3] > 0}
           for k, d_ in out.items()}
    # kesimler: aynı sınıftaki bitişik sınır hücreleri (300 km'den uzun), yerleriyle
    ad3 = ("yanal", "yaklasma", "ayrilma")
    for k, lst in hucre.items():
        r_ = np.concatenate([q[0] for q in lst]); c_ = np.concatenate([q[1] for q in lst]); s_ = np.concatenate([q[2] for q in lst]); u_ = np.concatenate([q[3] for q in lst])
        r0, r1 = r_.min(), r_.max() + 1; kes = []
        for sn in range(3):
            m = s_ == sn
            if u_[m].sum() < 300: continue
            M = np.zeros((r1 - r0, TW), bool); M[r_[m] - r0, c_[m]] = True
            M = ndimage.binary_dilation(M, iterations=4)
            lb, n = ndimage.label(M)
            ids = lb[r_[m] - r0, c_[m]]
            for i in range(1, n + 1):
                q = ids == i; km = float(u_[m][q].sum())
                if km < 300: continue
                la_ = lat[r_[m][q]]; lo_ = lon[c_[m][q]]
                if lo_.max() - lo_.min() > 180: lo_ = np.where(lo_ < 0, lo_ + 360, lo_)
                kes.append(dict(tur=ad3[sn], uzunluk_km=int(km), enlem=[round(float(la_.min()), 1), round(float(la_.max()), 1)],
                                boylam=[round(float(((lo_.min() + 180) % 360) - 180), 1), round(float(((lo_.max() + 180) % 360) - 180), 1)]))
        res[k]["kesimler"] = sorted(kes, key=lambda z: -z["uzunluk_km"])
    return res


Y_, A_, Yk = "yanal", "ayrilma", "yaklasma"
NIYET = {  # bugünkü sınırların amaçlanan türü: (izinli sınıflar, ölçülen kesim, açıklama). kesim "kara": kıyıdan ~20 km içi; "hepsi": bütün sınır
    (1, 2): ((Yk,), "kara", "kıta çarpışması: Mor Sıradağları; Doğu Dil, Kuzey'in (İnce Şerit) altına giriyor"),
    (1, 3): ((Yk,), "kara", "kıta çarpışması: Sarı Sıradağları; Orta Blok, Kuzey'in (4) altına giriyor; güneyde okyanus kabuğu dalıyor"),
    (2, 3): ((A_,), "hepsi", "ayrılma: Güneydoğu Kanalı (8 MYÖ'den beri okyanus kabuğu)"),
    (2, 4): ((A_, Y_), "hepsi", "ayrılma ve yanal: Kanal'ın güney kolu ve Kanal Fayı'nın ucu"),
    (3, 4): ((Y_, A_), "hepsi", "yanal: Kanal Fayı (Ölü Deniz benzeri) ve çekme havzaları"),
    (1, 5): ((A_, Y_), "hepsi", "ayrılma (kuzey kolu) ve yanal (yan kolları): Ada çevresi yay ardı gerilmesi"),
    (5, 6): ((Yk,), "hepsi", "dalma: Ada Hendeği; Doğu Havza, Ada Bloğu'nun altına"),
    (1, 6): ((Y_,), "hepsi", "yanal: iç denizin kuzey kıyısı, Doğu Havza batıya kayar"),
    (2, 6): ((Y_, Yk), "hepsi", "yanal ve yaklaşma: Doğu Havza'nın doğu kenarı; kuzeyde Doğu Dil'in saat yönü tersi dönüşü Havza'yı sıkıştırır"),
    (3, 6): ((A_, Y_), "hepsi", "ayrılma ve yanal: Orta Blok'un kuzey kıyısı, Kanal açılmasının kuzey kolu"),
    (2, 7): ((Yk,), "hepsi", "dalma: Doğu Hendeği; Doğu Okyanusu, Doğu Dil'in altına"),
    (1, 7): ((Yk, Y_), "hepsi", "dalma: Doğu Hendeği'nin kuzey kolu; Doğu Okyanusu, Kuzey'in altına (kuzey ucunda yanal)"),
    (7, 12): ((Yk, Y_), "hepsi", "dalma: Doğu Hendeği; Doğu Okyanusu, Kaçış Bloğu'nun altına (kıyıya paralel kesimde yanal)"),
    (1, 12): ((Y_, A_), "kara", "yanal ve ayrılma: Büyük Kaçış Fayı (kuzey kenarı, sol yanal) ve batı kenarı gerilmesi"),
    (2, 12): ((Yk, Y_), "hepsi", "yaklaşma ve yanal: Kaçış'ın güney ucu, Mor kuşağının doğu düğümü"),
    (1, 13): ((Yk, A_), "hepsi", "dalma (yavaş): Eşik Bloğu, Kuzey'in (2) altına; Dinar tipi kıyıya paralel bindirme sıraları, volkan yayı yok; batı ucunda geri çekilme (ayrılma)"),
    (5, 13): ((A_, Y_), "hepsi", "ayrılma ve yanal: Eşik ile Ada arası sığ yay ardı havzası"),
    (6, 13): ((Y_, A_), "hepsi", "yanal ve ayrılma: Eşik'in doğu kenarı"),
    (1, 8): ((A_, Y_), "hepsi", "ayrılma: Batı Sırtı ve dönüşüm fayları"), (1, 9): ((A_, Y_), "hepsi", "ayrılma: Kutup Sırtı ve dönüşüm fayları"), (1, 10): ((A_, Y_), "hepsi", "ayrılma: Güney Sırtı (4'ün güneyi) ve dönüşüm fayları"),
    (2, 10): ((A_, Y_), "hepsi", "ayrılma: Güney Sırtı (Doğu Dil'in güneyi)"), (3, 10): ((A_, Y_), "hepsi", "ayrılma: Güney Sırtı (Orta Blok'un güneyi)"),
    (4, 10): ((A_, Y_), "hepsi", "ayrılma: Güney Sırtı (Uzun Yarımada'nın güneyi)"), (9, 12): ((A_, Y_), "hepsi", "ayrılma: Kutup Sırtı (Kaçış açığı)"),
    (7, 11): ((A_, Y_), "hepsi", "ayrılma: Doğu Sırtı ve dönüşüm fayları"), (8, 11): ((Yk, Y_), "hepsi", "dalma: Batı Hendeği; Büyük Okyanus, Batı Okyanusu'nun altına (uçlarında yanal)"),
    (9, 11): ((Yk,), "hepsi", "dalma: Kutup Hendeği; Büyük Okyanus, Kutup Levhası'nın altına"), (10, 11): ((A_, Yk), "hepsi", "ayrılma ve dalma: yakın yarıkürede Büyük Okyanus Güney Sırtı; uzak yarıkürede Güney Levhası kutbun öbür yanında kuzeye ilerler ve Büyük Okyanus'un altına dalar"),
    (8, 9): ((Y_, A_), "hepsi", "yanal ve ayrılma (seçimim): Batı ile Kutup arası, üçlü kavşaklar arası"),
    (8, 10): ((Y_, A_), "hepsi", "yanal ve ayrılma (seçimim): Batı ile Güney arası"),
    (7, 9): ((Y_, A_, Yk), "hepsi", "karışık (seçimim): Doğu ile Kutup arası; Doğu Okyanusu batıya, Kutup kuzeye"),
    (7, 10): ((Y_, A_), "hepsi", "yanal ve ayrılma (seçimim): Doğu ile Güney arası"),
}
TUR_AD = {Y_: "yanal", A_: "ayrılma", Yk: "yaklaşma (dalma ya da çarpışma)"}
# kısa ad ve ana tür (atlas yay kuşağını yalnız tur "dalma" ile başlayan sınırlara çizer; karışık sınırların dalma kesimleri "kesimler"de)
SINIR = {
    (1, 2): ("Mor çarpışması", "kıta çarpışması"), (1, 3): ("Sarı çarpışması", "kıta çarpışması"),
    (2, 3): ("Güneydoğu Kanalı", "ayrılma"), (2, 4): ("Güneydoğu Kanalı güney kolu", "ayrılma"), (3, 4): ("Kanal Fayı", "yanal"),
    (1, 5): ("Ada yay ardı ayrılması", "ayrılma"), (5, 6): ("Ada Hendeği", "dalma"), (1, 6): ("İç deniz kuzey fayı", "yanal"),
    (2, 6): ("Havza doğu kenarı", "yanal"), (3, 6): ("Orta Blok kuzey kenarı", "ayrılma"),
    (2, 7): ("Doğu Hendeği", "dalma"), (1, 7): ("Doğu Hendeği kuzey kolu", "dalma"), (7, 12): ("Doğu Hendeği Kaçış kesimi", "dalma"),
    (1, 12): ("Büyük Kaçış Fayı", "yanal"), (2, 12): ("Doğu Düğümü", "kıta çarpışması"),
    (1, 13): ("Eşik dalması", "dalma"), (5, 13): ("Eşik yay ardı havzası", "ayrılma"), (6, 13): ("Eşik doğu kenarı", "yanal"),
    (1, 8): ("Batı Sırtı", "ayrılma"), (1, 9): ("Kutup Sırtı", "ayrılma"), (1, 10): ("Güney Sırtı", "ayrılma"), (2, 10): ("Güney Sırtı", "ayrılma"),
    (3, 10): ("Güney Sırtı", "ayrılma"), (4, 10): ("Güney Sırtı", "ayrılma"), (9, 12): ("Kutup Sırtı", "ayrılma"),
    (7, 11): ("Doğu Sırtı", "ayrılma"), (8, 11): ("Batı Hendeği", "dalma"), (9, 11): ("Kutup Hendeği", "dalma"),
    (10, 11): ("Büyük Güney Sırtı", "ayrılma"), (8, 9): ("Batı Kutup dönüşüm kuşağı", "yanal"), (8, 10): ("Batı Güney dönüşüm kuşağı", "yanal"),
    (7, 9): ("Doğu Kutup kavşağı", "yanal"), (7, 10): ("Doğu Güney dönüşüm kuşağı", "yanal"),
}
# sürümler arasında değişmeyen anahtar (atlas kuralları bununla arar; ad ve açıklama değişebilir)
ANAHTAR = {
    (1, 2): "mor_carpisma", (1, 3): "sari_carpisma", (2, 3): "gd_kanal", (2, 4): "gd_kanal_guney", (3, 4): "kanal_fayi",
    (1, 5): "ada_yay_ardi", (5, 6): "ada_hendegi", (1, 6): "ic_deniz_kuzey_fayi", (2, 6): "havza_dogu_kenari", (3, 6): "orta_kuzey_kenari",
    (2, 7): "dogu_hendegi", (1, 7): "dogu_hendegi_kuzey", (7, 12): "dogu_hendegi_kacis", (1, 12): "buyuk_kacis_fayi", (2, 12): "dogu_dugumu",
    (1, 13): "esik_dalmasi", (5, 13): "esik_yay_ardi", (6, 13): "esik_dogu_kenari",
    (1, 8): "bati_sirti", (1, 9): "kutup_sirti", (1, 10): "guney_sirti_kuzey", (2, 10): "guney_sirti_dogu_dil", (3, 10): "guney_sirti_orta",
    (4, 10): "guney_sirti_uzun", (9, 12): "kutup_sirti_kacis", (7, 11): "dogu_sirti", (8, 11): "bati_hendegi", (9, 11): "kutup_hendegi",
    (10, 11): "buyuk_guney_sirti", (8, 9): "bati_kutup_donusum", (8, 10): "bati_guney_donusum", (7, 9): "dogu_kutup_kavsagi", (7, 10): "dogu_guney_donusum",
}
# hikâyede gerçekten dalma olan yaklaşma kesimleri. "hepsi": bütün yaklaşma kesimleri; işlev: kesime göre karar; yoksa hiçbiri (Bird ölçümü bilgi içindir)
def _uzak(k):  # uzak yarıküre: kesim kıtanın boylamlarına (60°B ile 70°D) değmiyor
    a, b = k["boylam"]; return (b < -60 or a > 70) if a <= b else True
DALMA = {(2, 7): "hepsi", (1, 7): "hepsi", (7, 12): "hepsi", (5, 6): "hepsi", (1, 13): "hepsi", (8, 11): "hepsi", (9, 11): "hepsi",
         (1, 3): lambda k: k["enlem"][0] < 6,           # Sarı: "güneyde okyanus kabuğu dalıyor" (6°K'nin güneyi)
         (10, 11): _uzak}                              # Büyük Güney Sırtı: yalnız uzak yarıkürede Güney Levhası dalar
DALMA_ENLEM = {(1, 3): (-90, 6.0)}   # Sarı: yaklaşma kesimi kuzeyde çarpışma, yalnız 6°K'nin güneyi okyanus dalması


def dalma_kirp(k, q):
    e0, e1 = q["enlem"]; km = q["uzunluk_km"]
    if k in DALMA_ENLEM:
        lo_, hi_ = DALMA_ENLEM[k]; n0, n1 = max(e0, lo_), min(e1, hi_)
        km = int(km * (n1 - n0) / max(e1 - e0, 1e-6)); e0, e1 = n0, n1
        return {"enlem": [e0, e1], "boylam": q["boylam"], "uzunluk_km": km, "not": "enlemle kırpıldı; uzunluk orantıyla yaklaşık"}
    return dict(enlem=[e0, e1], boylam=q["boylam"], uzunluk_km=km)


# kesim adı (sınırın adından farklıysa): kesime göre
KESIM_AD = {(2, 3): lambda k: "Güneydoğu Kanalı" if k["enlem"][0] > 10 else "Orta Doğu Dil güney açığı (Güney Sırtı'na uzanan deniz kesimi)",
            (10, 11): lambda k: "Büyük Güney Hendeği (uzak yarıküre)" if _uzak(k) and k["tur"] == "yaklasma" else "Büyük Güney Sırtı"}
# üst levha (yaklaşan kesimlerde hangisi üstte kalır). Sıra tablosu hikâyeden; açık istisnalar UST_OZEL'de.
UST_SIRA = {1: 10, 12: 8, 5: 7, 2: 6, 3: 5, 4: 4, 13: 4, 6: 3, 7: 2, 8: 2, 9: 2, 10: 2, 11: 1}
UST_OZEL = {(10, 11): 11,      # uzak yarıkürede Güney Okyanusu Levhası, Büyük Okyanus'un altına dalar (olaylar.py)
            (7, 9): 9,         # Doğu Okyanusu bütün sınırlarında dalan levha (seçimim)
            (6, 13): 13,       # Doğu Havza, Eşik'in altına (Eşik ince kıta)
            (3, 4): 3}         # Kanal Fayı'nın sıkışan kıvrımlarında Orta Blok üstte (seçimim)


def taban_yasi(L, d, ciz, kara):
    """Okyanus tabanı yaşı (My). 255 kıta kabuğu, 254 batık kıta, 253 aşırı incelmiş kıta (Batı körfezi). Seçimim: sırttan uzaklık / yarı hız."""
    lat, lon = ciz["lat"], ciz["lon"]; LA, LO = np.meshgrid(lat, lon, indexing="ij")
    cos = np.maximum(np.cos(np.radians(LA)), 0.2)
    km_lon = 111.2 * cos
    Y = np.full(L.shape, 255, np.float32)
    deniz = ~kara
    dB = np.abs(LO - ciz["lon_B"][:, None]) * km_lon; dD = np.abs(LO - ciz["lon_D"][:, None]) * km_lon
    dK = np.abs(LA - ciz["lat_K"][None, :]) * 111.2; dG = np.abs(LA - ciz["lat_G"][None, :]) * 111.2
    yas = {1: None, 8: np.minimum(dB / 12.0, 230), 9: np.minimum(dK / 3.0, 230), 10: np.minimum(dG / 15.0, 230),
           7: np.minimum(dD / 37.5, 90), 11: np.minimum(np.minimum(dD / 37.5, np.abs(LA - O.OKYANUS_GEOMETRI["uzak_guney_enlem"]) * 111.2 / 20.0), 230), 6: 160 + 50 * np.clip(d / 600, 0, 1)}
    for k, v in yas.items():
        m = deniz & (L == k)
        if v is not None: Y[m] = np.asarray(v)[m] if np.ndim(v) else v
    # Kuzey Levhası ve kıta levhalarının okyanus kısmı: en genç komşu sırta göre (batı, kutup, güney); sürekli, sert geçiş yok
    kz = deniz & np.isin(L, [1, 2, 3, 4, 5, 12])
    Y[kz] = np.minimum(np.minimum(np.minimum(dB / 12.0, dK / 3.0), dG / 15.0), 230)[kz]
    # iç deniz: kıyıları 150 km kapatınca açık denizden kopan havzalar → makas havzası 85 ile 115 (100), Eşik havzası 20
    kapa = ndimage.binary_dilation(kara, iterations=15)
    lb, n = ndimage.label(~kapa); acik = np.unique(np.r_[lb[0], lb[-1], lb[:, 0], lb[:, -1]])
    ic = ndimage.binary_dilation(~kapa & ~np.isin(lb, acik), iterations=15) & deniz
    Y[ic & np.isin(L, [1, 5])] = 100; Y[ic & (L == 13)] = 20
    # Güneydoğu Kanalı: 22 MYÖ'de açıldı, 8 MYÖ'den beri okyanus kabuğu; eksenden (2 / 3 ve 2 / 4 sınırı) uzaklaştıkça 0 → 8 My
    eks = np.zeros(L.shape, bool)
    for a_, b_ in ((2, 3), (3, 2), (2, 4), (4, 2)):
        eks[:, :-1] |= (L[:, :-1] == a_) & (L[:, 1:] == b_); eks[:-1, :] |= (L[:-1, :] == a_) & (L[1:, :] == b_)
    de = ndimage.distance_transform_edt(~eks) * 111.2 * 180 / L.shape[0]
    kn = ciz["kanal"] & deniz
    Y[kn] = np.clip(8 * de / 150, 0, 8)[kn]
    # Doğu Okyanusu / Güney Okyanusu sınırı dönüşüm fayıdır (Doğu Güney dönüşüm kuşağı), sırt değil: Güney Levhası'nın yaşı sınırda
    # Doğu Okyanusu'nun yaşından başlar ve güneye doğru Güney Sırtı yarı hızıyla (1,5 cm/yıl) artar; sınırda yaş sıçraması yok
    ust7 = np.zeros(L.shape, bool); ust7[1:] = (L[:-1] == 7) & (L[1:] == 10)
    for c in np.nonzero(ust7.any(0))[0]:
        rb = int(np.argmax(ust7[:, c])); a7 = Y[rb - 1, c]
        m = (np.arange(L.shape[0]) >= rb) & (L[:, c] == 10) & deniz[:, c]
        Y[m, c] = np.minimum(np.maximum(Y[m, c], a7 + (lat[rb] - lat[m]) * 111.2 / 15.0), 230)
    # kıta sahanlığı ve yamacı: kıyıdan 120 km içi kıta kabuğu
    Y[deniz & (d < 120)] = 255
    return np.clip(Y, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------------------------------- 3. geri kurgu
class GeriKurgu:
    def __init__(self, lab, adlar):
        self.mer = {ad: AN.merkez(lab, i) for i, ad in enumerate(adlar, 1)}

    def _duz(self, ad, t):
        """animasyon.donusum (düz) → küre dönmesi."""
        T = AN.donusum(ad, min(t, 400), self.mer)
        c = self.mer[ad]; c2 = c + T.d
        la0, lo0 = CF.c_ll(*c); la1, lo1 = CF.c_ll(*c2); la1 = float(np.clip(la1, -86, 86))
        p0 = birim(la0, lo0); p1 = birim(la1, lo1)
        return dondurme(p1, -np.radians(T.a)) @ buyuk_daire(p0, p1), p0

    def ust(self, ad, t):
        """Üst parçanın dönmesi (3 × 3) ve dayanak noktası."""
        if ad == "2":
            return np.eye(3), birim(*CF.c_ll(*self.mer["2"]))
        if ad == "1":
            p = birim(*CF.c_ll(*self.mer["1"]))
            if t <= 430: return np.eye(3), p
            e, k = ara(O.DERIN_1, t); return yer_degistir(p, e, k), p
        R, p0 = self._duz(ad, t)
        if t > 400 and ad in ("3", "serit", "5", "7"):
            q = R @ p0; e, k = ara(O.DERIN_GK, t); R = yer_degistir(q, e, k) @ R
        return R, p0


def poligon_ciz(d, hat, renk, W, H, cizgi=None):
    for h in hat:
        lo = (h[:, 1] + 180) / 360 * W; la = (90 - h[:, 0]) / 180 * H
        # boylam sarmasını kır
        kes = np.nonzero(np.abs(np.diff(lo)) > W / 2)[0]
        if len(kes):
            lo = np.where(lo < W / 2, lo + W, lo) if np.mean(lo > W / 2) > 0.5 else np.where(lo > W / 2, lo - W, lo)
        for kay in (0, W, -W):
            pts = list(zip(lo + kay, la))
            if len(pts) > 2: d.polygon(pts, fill=renk, outline=cizgi)


def main():
    yol16 = sys.argv[1]
    os.makedirs(f"{CIK}/bugun", exist_ok=True); os.makedirs(f"{CIK}/bloklar", exist_ok=True); os.makedirs(f"{CIK}/gecmis", exist_ok=True)
    kimlik, lab, adlar, geri, ksx, ksy = parca_kimligi(yol16)
    S, guven = alt_bloklar(kimlik)
    Image.fromarray(S).save(f"{CIK}/bloklar/alt_bloklar_8k.png")
    Image.fromarray(kimlik).save(f"{CIK}/bloklar/parcalar_8k.png")
    print("alt bloklar 8k px:", {int(k): int(v) for k, v in zip(*np.unique(S[S > 0], return_counts=True))})
    # ---------------- bugünkü küresel levhalar
    L, blok, d, ciz = kuresel_levhalar(S, kimlik > 0)
    kara = blok > 0
    Image.fromarray(L).save(f"{CIK}/bugun/levha_kimlik_tuval.png")
    lat, lon = ciz["lat"], ciz["lon"]
    om, tohum = euler(O.BUGUN_LEVHALAR, L, lat, lon)
    sin = bird(L, om, lat, lon, kara)
    adk = {v["kimlik"]: v["ad"] for v in O.BUGUN_LEVHALAR}
    sinirlar = []
    for (a, b), v in sorted(sin.items(), key=lambda t: -t[1]["hepsi"]["uzunluk_km"]):
        if v["hepsi"]["uzunluk_km"] < 60: continue
        n = NIYET.get((a, b))
        k_ = dict(levhalar=[adk[a], adk[b]], kimlikler=[a, b], uzunluk_km=v["hepsi"]["uzunluk_km"],
                  hesap_payi={kes: {x: v[kes][x] for x in ("yanal", "yaklasma", "ayrilma", "uzunluk_km")} for kes in ("kara", "deniz", "hepsi") if kes in v})
        ad_, tur_ = SINIR.get((a, b), (None, None))
        ust = UST_OZEL.get((a, b), a if UST_SIRA[a] >= UST_SIRA[b] else b)
        kesl = v.get("kesimler", []); dk_ = DALMA.get((a, b))
        for kk_ in kesl:
            kk_["dalma"] = bool(kk_["tur"] == "yaklasma" and dk_ is not None and (dk_ == "hepsi" or dk_(kk_)))
            kk_["ad"] = KESIM_AD[(a, b)](kk_) if (a, b) in KESIM_AD else ad_
        k_ = dict(anahtar=ANAHTAR.get((a, b), f"levha_{a}_{b}"), **k_)
        k_.update(ad=ad_, ust=adk[ust], alt=adk[b if ust == a else a], ust_kimlik=int(ust), kesimler=kesl,
                  dalma_kesimleri=[dalma_kirp((a, b), q) for q in kesl if q["dalma"]])
        if n:
            kes = n[1] if n[1] in v else "hepsi"
            k_.update(amaclanan=[TUR_AD[t] for t in n[0]], tur=tur_, olculen_kesim=kes, aciklama=n[2].split(": ", 1)[-1], uyum=round(sum(v[kes][t] for t in n[0]), 2))
        else:
            hb = max(("yanal", "yaklasma", "ayrilma"), key=lambda t: v["hepsi"][t])
            k_.update(amaclanan=None, tur="hesaptan: " + TUR_AD[hb], aciklama="hikâyede adı yok; kıta levhalarının okyanus içindeki devamı ya da küçük temas")
        sinirlar.append(k_)
    json.dump(sinirlar, open(f"{CIK}/bugun/sinirlar.json", "w"), ensure_ascii=False, indent=1)
    # hendek sınırlarının üst levha karasına uzaklığı (atlasın ölçtüğü gibi); "kıyı karşısı": aynı satırda üst levhanın karası olan hücreler
    olc = {}
    for (u_, a_, ad_) in ((2, 7, "Doğu Hendeği (Doğu Dil)"), (1, 7, "Doğu Hendeği kuzey kolu (Kuzey)"), (12, 7, "Doğu Hendeği (Kaçış)"), (5, 6, "Ada Hendeği (Ada)")):
        sb = np.zeros(L.shape, bool)
        sb[:, :-1] |= ((L[:, :-1] == u_) & (L[:, 1:] == a_)) | ((L[:, :-1] == a_) & (L[:, 1:] == u_))
        sb[:-1, :] |= ((L[:-1, :] == u_) & (L[1:, :] == a_)) | ((L[:-1, :] == a_) & (L[1:, :] == u_))
        uk = (L == u_) & kara
        if not sb.any() or not uk.any(): continue
        ky_, kx_ = np.nonzero(uk & ~ndimage.binary_erosion(uk)); sy, sx = np.nonzero(sb)
        dd, _ = cKDTree(birim(lat[ky_], lon[kx_])).query(birim(lat[sy], lon[sx]), workers=-1); dkm = 2 * np.arcsin(np.clip(dd / 2, 0, 1)) * RKM
        satir = uk.any(1)[sy]
        q = lambda x: dict(p10=int(np.percentile(x, 10)), p50=int(np.percentile(x, 50)), p90=int(np.percentile(x, 90)), hucre=int(len(x))) if len(x) else None
        olc[ad_] = dict(hepsi=q(dkm), kiyi_karsisi=q(dkm[satir]))
    json.dump(olc, open(f"{CIK}/bugun/hendek_olcum.json", "w"), ensure_ascii=False, indent=1)
    print("hendek ölçümü:", olc)
    lev_json = {}
    for v in O.BUGUN_LEVHALAR:
        k = v["kimlik"]; aci, h = v["hiz"]; la, lo = tohum[k]
        x16, y16 = CF.ll_p16(la, lo)
        de, ku = (0.0, 0.0) if aci is None else (round(h * np.sin(np.radians(aci)), 2), round(h * np.cos(np.radians(aci)), 2))
        lev_json[v["ad"]] = dict(kimlik=k, kabuk=v["kabuk"], yon_pusula_derece=aci, hiz_cm_yil=h, hiz_dogu_kuzey_cm_yil=[de, ku], donme_derece_my_saat_tersi=v["donme"],
                                 tohum_enlem_boylam=[round(la, 2), round(lo, 2)], tohum_16k_px=[int(round(float(x16))), int(round(float(y16)))],
                                 euler_rad_my=[round(float(x), 6) for x in om[k]], renk=list(v["renk"]),
                                 alan_milyon_km2=round(float(((L == k) * np.cos(np.radians(lat))[:, None]).sum() * (180 / TH * 111.2) * (360 / TW * 111.2) / 1e6), 2),
                                 kara_payi=round(float(kara[L == k].mean()), 3))
    json.dump(dict(cerceve="Kuzey Levhası sabit; hız cm/yıl tohumda; yön pusula açısı; Euler vektörü atlasın yöntemiyle (tohum × hız / R + dönme)",
                   tuval="levha_kimlik_tuval.png: 4096 × 2048 eşit dikdörtgen, atlas tuvaliyle aynı (satır r: enlem 90 − (r + 0,5) × 180 / 2048)",
                   levhalar=lev_json), open(f"{CIK}/bugun/levhalar.json", "w"), ensure_ascii=False, indent=1)
    Y = taban_yasi(L, d, ciz, kara)
    Image.fromarray(Y).save(f"{CIK}/bugun/okyanus_tabani_yasi_tuval.png")
    # atlas uyumlu 8k levha kimliği (kara 8k etiketten, deniz küresel haritadan)
    y8, x8 = np.mgrid[0:3859, 0:8000]
    la8, lo8 = CF.p8_ll(x8, y8)
    r8 = np.clip(((90 - la8) / 180 * TH).astype(int), 0, TH - 1); c8 = (((lo8 + 180) % 360) / 360 * TW).astype(int) % TW
    L8 = L[r8, c8]
    lev_of = {1: 1, 3: 1, 9: 1, 11: 1, 12: 1, 13: 1, 14: 1, 21: 1, 22: 1, 23: 1, 51: 1, 52: 1, 53: 1, 41: 2, 42: 2, 43: 2, 6: 3, 8: 4, 7: 5, 24: 12}
    for b, l in lev_of.items(): L8[S == b] = l
    Image.fromarray(L8.astype(np.uint8)).save(f"{CIK}/bugun/levha_kimlik_8k.png")
    json.dump({k: v.tolist() if hasattr(v, "tolist") else v for k, v in ciz.items()}, open("/tmp/claude-0/s/253270868118/scratchpad/ciz.json", "w"))
    # ---------------- blok ana hatları (bugün)
    bloklar = {}
    for k, v in O.ALT_BLOKLAR.items():
        bloklar[k] = dict(v, ust_parca=v["ust"], hat=ana_hatlar(S == v["kimlik"]))
    for k, v in O.TEK_BLOKLAR.items():
        ust = {"serit": "serit", "orta": "5", "ada": "6", "uzun": "7", "kopru": "kopru"}[k]
        bloklar[k] = dict(v, ust=ust, ust_parca=ust, birlesme=v["dogum"], goreli=[], hat=ana_hatlar(S == v["kimlik"], en_az=20))
    # Batı Kıtası: 1'in ve 4'ün (190 MYÖ konumunda) batı kenarına yapışık şerit (çerçeve px'te kurulur)
    GK_ = GeriKurgu(lab, adlar)
    i1, i4 = adlar.index("1") + 1, adlar.index("4") + 1
    y1, x1 = np.nonzero(lab == i1); bat1 = {}
    for x, y in zip(x1, y1): bat1[y] = min(bat1.get(y, 1e9), x)
    T4 = AN.donusum("4", 190, GK_.mer); y4, x4 = np.nonzero(lab == i4); q4 = T4(np.stack([x4, y4], 1))
    for x, y in q4:
        yy = int(round(y)); bat1[yy] = min(bat1.get(yy, 1e9), x)
    ys = np.arange(60, 1250); bx = np.array([bat1.get(int(y), np.nan) for y in ys], float)
    ok = ~np.isnan(bx); bx = ndimage.minimum_filter1d(np.interp(ys, ys[ok], bx[ok]), 40); bx = ndimage.gaussian_filter1d(bx, 15) - 6
    gen = O.SEMATIK_BLOKLAR["bati_kita"]["genislik_km"] / KM_PX * (0.75 + 0.25 * np.sin(ys / 140.0)) + ndimage.gaussian_filter1d(np.random.RandomState(7).randn(len(ys)), 25) * 20
    poly = np.concatenate([np.stack([bx, ys], 1), np.stack([bx - gen, ys], 1)[::-1]])[::6]
    la_, lo_ = CF.c_ll(poly[:, 0], poly[:, 1]); bk_hat = [np.stack([la_, lo_], 1)]
    # Güney Kıtası (160 MYÖ konumu): 4'ün o zamanki güney kenarından güneye; 3'ün 160 MYÖ konumu kuzeydoğusunda
    T4b = AN.donusum("4", 200, GK_.mer); q = T4b(np.stack([x4, y4], 1))
    xs_ = np.arange(-150, 2250, 10); ust_k = np.full(len(xs_), np.nan)
    for x, y in q:
        j = int((x + 150) // 10)
        if 0 <= j < len(xs_): ust_k[j] = np.nanmax([ust_k[j], y])
    okk = ~np.isnan(ust_k); bas, son = xs_[okk].min(), xs_[okk].max()
    alt_k = O.SEMATIK_BLOKLAR["guney_kita"]["guney_kenar_y"] + ndimage.gaussian_filter1d(np.random.RandomState(8).randn(len(xs_)), 4) * 60
    # doğu ucu: 4'ün doğusunda 300 px içinde güney kenarına incelerek biter (Zelandiya benzeri sivri uç)
    ust_k = np.interp(xs_, np.r_[xs_[okk], son + 300], np.r_[ust_k[okk] + 4, alt_k[min(len(xs_) - 1, int((son + 300 + 150) // 10))] - 40])
    ust_k = ndimage.gaussian_filter1d(ndimage.maximum_filter1d(ust_k, 6), 2)
    tut = (xs_ >= bas - 60) & (xs_ <= son + 300); xs_, ust_k, alt_k = xs_[tut], ust_k[tut], alt_k[tut]
    gpoly = np.concatenate([np.stack([xs_, ust_k], 1), np.stack([xs_, alt_k], 1)[::-1]])
    la_, lo_ = CF.c_ll(gpoly[:, 0], gpoly[:, 1]); gk_hat = [np.stack([la_, lo_], 1)]
    gk_c = birim(*CF.c_ll(gpoly[:, 0].mean(), (ust_k.mean() + alt_k.mean()) / 2))
    bk_c = birim(*CF.c_ll(poly[:, 0].mean(), poly[:, 1].mean()))
    ep = np.array(O.SEMATIK_BLOKLAR["esik"]["cokgen_16k"], float); la_, lo_ = CF.p16_ll(ep[:, 0], ep[:, 1]); es_hat = [np.stack([la_, lo_], 1)]

    def R_blok(k, t):
        """blok k'nin t yaşındaki dönmesi (bugünden geçmişe) ya da None (o yaşta yok)."""
        if k == "bati_kita":
            if t > O.SEMATIK_BLOKLAR[k]["dogum"]: return None
            R1, _ = GK_.ust("1", t)
            if t <= 190:
                return yer_degistir(bk_c, -O.SEMATIK_BLOKLAR[k]["bugun_bati_km"] * (1 - t / 190), 0)
            R = R1
            if t > 1100:
                e, n = ara(O.SEMATIK_BLOKLAR[k]["yaklasma"], t); R = yer_degistir(R1 @ bk_c, e, n) @ R1
            return R
        if k == "guney_kita":
            if t > O.SEMATIK_BLOKLAR[k]["dogum"]: return None
            gy = np.interp(min(t, 400), [g[0] for g in O.GUNEY_KITA], [g[2] for g in O.GUNEY_KITA])
            R = yer_degistir(gk_c, 0, -gy * KM_PX)
            if t > 400:
                e, n = ara(O.DERIN_GK, t); R = yer_degistir(R @ gk_c, e, n) @ R
            return R
        if k == "esik":
            if t > 25: return None
            e, n = ara(O.SEMATIK_BLOKLAR["esik"]["goreli"], t)
            c = birim(*enboy(np.mean(birim(es_hat[0][:, 0], es_hat[0][:, 1]), 0)))
            return yer_degistir(c, e, n)
        b = bloklar[k]
        if t > b["dogum"]: return None
        if k == "kopru": return np.eye(3) if t <= 3 else None
        if k == "ada" and t > 370: return None
        if k == "koz_ofiyolit" and t > 335: return None
        ust = b["ust"] if k not in O.TEK_BLOKLAR else {"serit": "serit", "orta": "5", "ada": "6", "uzun": "7"}[k]
        R, p0 = GK_.ust(ust, t)
        if k == "kacis":
            e, n = ara(O.ALT_BLOKLAR[k]["kayma"], t); c = birim(*enboy(np.mean(birim(b["hat"][0][:, 0], b["hat"][0][:, 1]), 0)))
            return yer_degistir(c, e, n)
        if b.get("goreli") == "bati_kita":
            if t > 1100:
                e, n = ara(O.SEMATIK_BLOKLAR["bati_kita"]["yaklasma"], t); R = yer_degistir(R @ bk_c, e, n) @ R
            return R
        if b.get("goreli") and t > b["birlesme"]:
            c = birim(*enboy(np.mean(np.concatenate([birim(h[:, 0], h[:, 1]) for h in b["hat"]]), 0)))
            e, n = ara(b["goreli"], t); R = yer_degistir(R @ c, e, n) @ R
        return R

    hatlar = {k: v["hat"] for k, v in bloklar.items()}
    hatlar.update(bati_kita=bk_hat, guney_kita=gk_hat, esik=es_hat)
    adlar_b = {k: v["ad"] for k, v in bloklar.items()}
    adlar_b.update({k: v["ad"] for k, v in O.SEMATIK_BLOKLAR.items()})
    kimlik_b = {k: v["kimlik"] for k, v in bloklar.items()}; kimlik_b.update({k: v["kimlik"] for k, v in O.SEMATIK_BLOKLAR.items()})
    YASLAR = sorted(set([0, 3, 5, 8, 10, 12, 15, 18, 20, 22, 25, 26, 30, 32, 35, 40, 45, 50, 55, 60, 66, 70, 75, 80, 85, 90, 95, 100, 110, 115, 120, 130, 140, 150, 160, 170,
                         180, 190, 200, 210, 220, 230, 240, 252, 260, 270, 280, 295, 300, 310, 320, 335, 345, 360, 370, 380, 390, 400, 410, 430, 445, 470, 490, 500, 520, 540,
                         600, 640, 700, 750, 790, 800, 900, 1000, 1100, 1200, 1300, 1500, 1750, 1800, 1850, 1900, 1950, 2000, 2050, 2100, 2400, 2700, 2900, 3100, 3400]))
    feats = []; gecmis = {}
    for t in YASLAR:
        g = {}
        for k in hatlar:
            R = R_blok(k, t)
            if R is None: continue
            g[k] = [np.stack(enboy(birim(h[:, 0], h[:, 1]) @ R.T), 1) for h in hatlar[k]]
            for h in g[k]:
                ring = [[round(float(b_), 3), round(float(a_), 3)] for a_, b_ in h]; ring.append(ring[0])
                feats.append({"type": "Feature", "properties": {"tur": "blok", "anahtar": k, "kimlik": kimlik_b[k], "ad": adlar_b[k], "yas_myo": t},
                              "geometry": {"type": "Polygon", "coordinates": [ring]}})
        gecmis[t] = g
        # okyanuslar: iki yaka arası en yakın kenarlar; etiket, sırt (orta çizgi), hendek (üst yakanın önü)
        for oc in O.OKYANUSLAR:
            if not (oc["kapanis"] < t <= oc["acilis"]): continue
            A = [h for k in oc["A"] if k in g for h in g[k]]; B = [h for k in oc["B"] if k in g for h in g[k]]
            if not A or not B: continue
            va = birim(*np.concatenate(A).T); vb = birim(*np.concatenate(B).T)
            ta = cKDTree(vb); dd, jj = ta.query(va); dkm = 2 * np.arcsin(np.clip(dd / 2, 0, 1)) * RKM
            if dkm.min() < 80: continue
            esik_ = dkm.min() + max(500.0, 0.6 * dkm.min())
            s = dkm < esik_
            pa, pb = va[s], vb[jj[s]]
            orta = pa + pb; orta /= np.linalg.norm(orta, axis=1, keepdims=True)
            i0 = int(np.argmin(dkm)); m0 = va[i0] + vb[jj[i0]]; m0 /= np.linalg.norm(m0)
            la0, lo0 = enboy(m0)
            feats.append({"type": "Feature", "properties": {"tur": "okyanus", "ad": oc["ad"], "yas_myo": t, "en_dar_km": int(dkm.min())},
                          "geometry": {"type": "Point", "coordinates": [round(float(lo0), 3), round(float(la0), 3)]}})
            def sirala(v):
                c = v.mean(0); u, s_, vt = np.linalg.svd(v - c); ek = (v - c) @ vt[0]; o = np.argsort(ek)
                w = v[o]
                if len(w) > 9: w = ndimage.uniform_filter1d(w, 9, axis=0)
                return np.stack(enboy(w), 1)[::max(1, len(w) // 60)]
            if oc["sirt"] and oc["sirt"][1] <= t <= oc["sirt"][0] and len(orta) > 5:
                cz = sirala(orta)
                feats.append({"type": "Feature", "properties": {"tur": "sirt", "ad": oc["ad"] + " sırtı", "yas_myo": t},
                              "geometry": {"type": "LineString", "coordinates": [[round(float(b_), 3), round(float(a_), 3)] for a_, b_ in cz]}})
            for bas, yaka in oc["dalma"]:
                if t <= bas and len(pa) > 5:
                    ust_ = pa if yaka == "A" else pb; kar_ = pb if yaka == "A" else pa
                    f = np.clip(90.0 / np.maximum(dkm[s], 90.0), 0, 0.5)[:, None]
                    h_ = ust_ * (1 - f) + kar_ * f; h_ /= np.linalg.norm(h_, axis=1, keepdims=True)
                    cz = sirala(h_)
                    feats.append({"type": "Feature", "properties": {"tur": "hendek", "ad": oc["ad"] + " hendeği", "yas_myo": t, "ust_yaka": oc[yaka]},
                                  "geometry": {"type": "LineString", "coordinates": [[round(float(b_), 3), round(float(a_), 3)] for a_, b_ in cz]}})
        # tek yakalı hendekler: Doğu Hendeği (60 MYÖ'den beri 3'ün doğusu), Kuzey kenar dalması (215 ile 160, kuzey kıyısı)
        for ad, bas, son, yaka, yon in (("Doğu Hendeği", 60, 0, ["kizil_kenar"], "dogu"), ("Kuzey kenar hendeği", 215, 160, ["boz", "ak", "kacis"], "kuzey")):
            if not (son <= t <= bas): continue
            A = [h for k in yaka if k in g for h in g[k]]
            if not A: continue
            v = np.concatenate(A); i = np.argsort(-v[:, 1] if yon == "dogu" else -v[:, 0])[: max(10, len(v) // 6)]
            q_ = v[i]; q_ = q_[np.argsort(q_[:, 0] if yon == "dogu" else q_[:, 1])]
            q_ = q_ + (np.array([0, 1.2]) if yon == "dogu" else np.array([1.2, 0]))
            feats.append({"type": "Feature", "properties": {"tur": "hendek", "ad": ad, "yas_myo": t},
                          "geometry": {"type": "LineString", "coordinates": [[round(float(b_), 3), round(float(a_), 3)] for a_, b_ in q_]}})
    json.dump({"type": "FeatureCollection", "features": feats,
               "_not": "boylam, enlem (atlas tuvali). tur: blok | okyanus (etiket noktası) | sirt | hendek. Bloklar küre üstünde katı dönmeyle geri kurgulandı; 400 MYÖ'den eski konumlar şematik."},
              open(f"{CIK}/gecmis/gecmis.geojson", "w"), ensure_ascii=False)
    print("geçmiş: yaş", len(YASLAR), "öğe", len(feats))
    # batık kıtalar (bugünkü konumları geri kurgudan): taban yaşı 254
    bm = Image.new("L", (TW, TH), 0); dm = ImageDraw.Draw(bm)
    for k in ("bati_kita", "guney_kita"):
        for h in gecmis[0].get(k, []):
            dm.polygon([(float((b_ + 180) / 360 * TW), float((90 - a_) / 180 * TH)) for a_, b_ in h], fill=1)
    bm = np.array(bm, bool) & ~kara & (Y != 255)
    Y[bm] = 254; Image.fromarray(Y).save(f"{CIK}/bugun/okyanus_tabani_yasi_tuval.png")
    print("batık kıta tuval px:", int(bm.sum()))
    # ---------------- önizlemeler
    onizle_bugun(L, Y, kara, ciz, sinirlar, lev_json)
    onizle_gecmis(gecmis, feats, adlar_b, kimlik_b)
    onizle_bloklar(S)
    # ---------------- JSON belgeleri
    yaz_belgeler(bloklar, guven, adlar_b, kimlik_b, sinirlar, lev_json, YASLAR, ksx, ksy)


RENK_B = {11: (40, 160, 90), 12: (150, 215, 130), 13: (90, 120, 60), 14: (30, 30, 30), 21: (230, 130, 60), 22: (250, 200, 100), 23: (90, 130, 220), 24: (220, 50, 160),
          41: (180, 30, 30), 42: (235, 150, 150), 43: (60, 20, 20), 51: (100, 100, 190), 52: (100, 190, 190), 53: (25, 25, 60), 3: (200, 160, 200), 6: (205, 205, 110),
          7: (120, 205, 205), 8: (205, 130, 60), 9: (70, 70, 70), 61: (150, 150, 120), 62: (170, 150, 120), 64: (150, 200, 200)}


def onizle_bloklar(S):
    img = np.full(S.shape + (3,), 255, np.uint8)
    for k, c in RENK_B.items(): img[S == k] = c
    ys, xs = np.nonzero(S > 0); y0, y1, x0, x1 = ys.min() - 20, ys.max() + 20, xs.min() - 20, xs.max() + 20
    im = Image.fromarray(img[y0:y1, x0:x1]); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 22)
    ad = {v["kimlik"]: v["ad"] for v in list(O.ALT_BLOKLAR.values()) + list(O.TEK_BLOKLAR.values())}
    for k in np.unique(S[S > 0]):
        m = S[y0:y1, x0:x1] == k
        if m.sum() < 400: continue
        dt = ndimage.distance_transform_edt(m); r, c = np.unravel_index(np.argmax(dt), dt.shape)
        d.text((c, r), f"{k} {ad.get(int(k), '')}".split(" (")[0], font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0), anchor="mm")
    im.save(f"{CIK}/bloklar/onizleme.png")


def onizle_bugun(L, Y, kara, ciz, sinirlar, lev_json):
    renk = np.zeros((256, 3), np.uint8)
    for v in O.BUGUN_LEVHALAR: renk[v["kimlik"]] = v["renk"]
    rgb = renk[L].astype(np.float32)
    rgb[~kara] *= 0.6
    tur = {}
    for s in sinirlar: tur[tuple(s["kimlikler"])] = s["tur"].replace("hesaptan: ", "").split(" ")[0].replace("yaklaşma", "dalma")
    TR = {"kıta": (230, 40, 40), "dalma": (255, 130, 0), "yanal": (255, 255, 255), "ayrılma": (255, 230, 0), "karışık": (120, 255, 120)}
    Lw = L.astype(np.int32)
    for (u, v) in ((Lw[:, :-1], Lw[:, 1:]), (Lw[:-1, :], Lw[1:, :])):
        f = u != v; rr, cc = np.nonzero(f)
        for r_, c_ in zip(rr, cc):
            a, b = sorted((u[r_, c_], v[r_, c_])); rgb[r_, c_] = TR.get(tur.get((a, b)), (255, 0, 255))
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    im = im.resize((2048, 1024), Image.NEAREST)
    d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 15)
    for ad, v in lev_json.items():
        la, lo = v["tohum_enlem_boylam"]; x = (lo + 180) / 360 * 2048; y = (90 - la) / 180 * 1024
        d.text((x, y), f"{v['kimlik']}. {ad}\n{'sabit' if v['yon_pusula_derece'] is None else str(v['yon_pusula_derece']) + '°'} {v['hiz_cm_yil']} cm/yıl",
               font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0), anchor="mm")
    for i, (k, c) in enumerate(TR.items()):
        d.rectangle([20, 20 + i * 24, 44, 38 + i * 24], fill=c); d.text((52, 18 + i * 24), k, font=f, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(f"{CIK}/bugun/onizleme_levhalar.png")
    # yaş
    cm = plt.get_cmap("turbo")
    y = Y.astype(float); rgb = (np.array(cm(np.clip(y / 230, 0, 1)))[..., :3] * 255).astype(np.uint8)
    rgb[Y == 255] = (230, 220, 200); rgb[Y == 254] = (160, 150, 130); rgb[Y == 253] = (190, 180, 160)
    im = Image.fromarray(rgb).resize((2048, 1024), Image.BILINEAR); d = ImageDraw.Draw(im)
    for i, a in enumerate([0, 50, 100, 150, 200]):
        c = tuple(int(255 * x) for x in cm(a / 230)[:3]); d.rectangle([20, 20 + i * 24, 44, 38 + i * 24], fill=c)
        d.text((52, 18 + i * 24), f"{a} My", font=f, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(f"{CIK}/bugun/onizleme_taban_yasi.png")


def onizle_gecmis(gecmis, feats, adlar_b, kimlik_b):
    secim = [0, 25, 50, 85, 130, 160, 210, 270, 320, 370, 430, 500, 540, 750, 1000, 1850, 2000, 2700]
    W, H = 720, 360; kare = []
    f = ImageFont.truetype(FONT, 16); fk = ImageFont.truetype(FONT, 11)
    for t in secim:
        im = Image.new("RGB", (W, H), (25, 45, 85)); d = ImageDraw.Draw(im)
        for la in range(-60, 90, 30): d.line([(0, (90 - la) / 180 * H), (W, (90 - la) / 180 * H)], fill=(45, 65, 105))
        sira = ["guney_kita", "bati_kita"] + [k for k in gecmis[t] if k not in ("guney_kita", "bati_kita")]
        for k in sira:
            if k in gecmis[t]: poligon_ciz(d, gecmis[t][k], RENK_B.get(kimlik_b[k], (200, 200, 200)), W, H, cizgi=(20, 20, 20))
        for ft in feats:
            p = ft["properties"]
            if p["yas_myo"] != t or p["tur"] == "blok": continue
            c = np.array(ft["geometry"]["coordinates"], float)
            if p["tur"] == "okyanus":
                x, y = (c[0] + 180) / 360 * W, (90 - c[1]) / 180 * H
                d.text((x, y), p["ad"], font=fk, fill=(200, 230, 255), anchor="mm", stroke_width=2, stroke_fill=(10, 20, 40))
            else:
                pts = [((a + 180) / 360 * W, (90 - b) / 180 * H) for a, b in c]
                d.line(pts, fill=(255, 230, 0) if p["tur"] == "sirt" else (255, 110, 0), width=3)
        d.text((10, 8), f"{t} MYÖ", font=f, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        kare.append(im)
    n = 3; M = Image.new("RGB", (W * n, H * ((len(kare) + n - 1) // n)), (0, 0, 0))
    for i, im in enumerate(kare): M.paste(im, ((i % n) * W, (i // n) * H))
    M.save(f"{CIK}/gecmis/onizleme_secili_yaslar.png")


HIKAYE_NO = {  # olay metinlerindeki parça numaraları ile levha kimlikleri farklıdır
    "_not": "Olay metinlerinde '1', '2', ... kıta parçası numarasıdır (sahibin çizdiği parçalar), levha kimliği değil. Levha kimlikleri levhalar.json'da.",
    "1": dict(ad="kuzeybatı", bugunku_levha="Kuzey Levhası (1)"), "2": dict(ad="kuzeydoğu (kuzey)", bugunku_levha="Kuzey Levhası (1); güneydoğu köşesi Kaçış Bloğu (12)"),
    "şerit": dict(ad="İnce Şerit, 2'nin güney kuşağı", bugunku_levha="Kuzey Levhası (1)"), "3": dict(ad="doğu dil", bugunku_levha="Doğu Dil Levhası (2)"),
    "4": dict(ad="güneybatı", bugunku_levha="Kuzey Levhası (1)"), "5": dict(ad="güney orta (Sarı'nın doğusu)", bugunku_levha="Orta Blok (3)"),
    "6": dict(ad="iç denizdeki ada", bugunku_levha="Ada Bloğu (5)"), "7": dict(ad="Uzun Yarımada", bugunku_levha="Uzun Yarımada Bloğu (4)"),
    "Doğu Havza": dict(ad="doğu iç denizin tabanı", bugunku_levha="Doğu Havza Levhası (6)"),
}


def yer_adlari(ksx, ksy):
    """Haritadaki ad yerleri (eski HIKAYE.md tablosunun yerine): enlem boylam atlas tuvalinde."""
    import benzer as B
    sek = TP.sekiller(ksx, ksy); out = []
    def merkez(x, y):
        a = np.array([[x, y]], float); la, lo = CF.c_ll(a[:, 0], a[:, 1]); return [round(float(la[0]), 2), round(float(lo[0]), 2)]
    for t, (x, y), n in B.etiketler():
        out.append(dict(ad=t, tur="harita etiketi", enlem_boylam=merkez(x, y)))
    sabit = [("İç Deniz", 900, 700, "deniz"), ("Batı Körfezi", 215, 790, "deniz"), ("Güneydoğu Kanalı", 1060, 1150, "deniz"),
             ("Kuzey Okyanusu", 1100, 18, "okyanus"), ("Doğu Okyanusu", 1660, 1100, "okyanus"), ("Güney Okyanusu", 800, 1470, "okyanus")]
    for t, x, y, tr in sabit:
        out.append(dict(ad=t, tur=tr, enlem_boylam=merkez(x, y)))
    for grup, tr in (("kusaklar", "dağ kuşağı"), ("platolar", "plato"), ("ovalar", "ova"), ("hendekler", "hendek"), ("havzalar", "havza")):
        for g in sek[grup]:
            p = np.array(g["enlem_boylam"]); out.append(dict(ad=g["ad"], tur=tr, enlem_boylam=[round(float(p[:, 0].mean()), 2), round(float(p[:, 1].mean()), 2)]))
    seen = set(); uniq = []
    for o in out:
        if (o["ad"].lower(), o["tur"]) in seen: continue
        seen.add((o["ad"].lower(), o["tur"])); uniq.append(o)
    return uniq


def yaz_belgeler(bloklar, guven, adlar_b, kimlik_b, sinirlar, lev_json, YASLAR, ksx, ksy):
    bl = []
    lev = {1: "Kuzey Levhası", 2: "Doğu Dil Levhası", 3: "Orta Blok", 4: "Uzun Yarımada Bloğu", 5: "Ada Bloğu", 12: "Kaçış Bloğu"}
    lev_of = {1: 1, 3: 1, 9: 1, 11: 1, 12: 1, 13: 1, 14: 1, 21: 1, 22: 1, 23: 1, 51: 1, 52: 1, 53: 1, 41: 2, 42: 2, 43: 2, 6: 3, 8: 4, 7: 5, 24: 12}
    for k, v in bloklar.items():
        bl.append(dict(anahtar=k, kimlik=v["kimlik"], ad=v["ad"], ust_parca=v["ust_parca"], dogum_myo=v["dogum"], birlesme_myo=v["birlesme"],
                       bugunku_levha=lev[lev_of[v["kimlik"]]], dayanak=v["olay"], sinir_guveni=guven.get(k, "parça sınırı (sahibin çizgisi)"),
                       goreli_konum=(v["goreli"] if isinstance(v["goreli"], list) else "Batı Kıtası ile birlikte"),
                       birlesme_aciklama=("baştan üst parçanın içinde (o parçanın kalkanının kabuğu); ayrı bir birleşme olayı yok" if v["birlesme"] == v["dogum"]
                                          else "birleşme olayı yok: doğduğu yerde, üst parçanın üstünde oluştu" if v["birlesme"] is None
                                          else f"{v['birlesme']} MYÖ'de üst parçaya eklendi"),
                       kopma_myo=(26 if k == "kacis" else None)))
    for k, v in O.SEMATIK_BLOKLAR.items():
        bl.append(dict(anahtar=k, kimlik=v["kimlik"], ad=v["ad"], ust_parca=None, dogum_myo=v["dogum"], bugunku_levha={"bati_kita": "Batı Okyanusu Levhası", "guney_kita": "Güney Okyanusu Levhası", "esik": "Eşik Bloğu"}[k],
                       dayanak={"bati_kita": "1100 Ulu orojeni, 195 Batı yarığı", "guney_kita": "320 Güney Kıtası çarpışması, 160 Güney Okyanusu açılır", "esik": "25 Eşik Bloğu kopar"}[k],
                       sinir_guveni="şematik (bugün karası yok)" if k != "esik" else "seçimim: notlar/MIKRO_LEVHA_ONERISI.md kutusu",
                       birlesme_myo=None, birlesme_aciklama="birleşmedi: bugün ayrı blok (batık kıta ya da mikro levha); alan eksik veri değil",
                       kopma_myo={"bati_kita": 190, "guney_kita": 160, "esik": 25}[k]))
    json.dump(dict(_not="alt_bloklar_8k.png değerleri 'kimlik'. Şematik bloklar (61, 62, 64) rasterde yok, yalnız geri kurguda.", bloklar=bl),
              open(f"{CIK}/bloklar/bloklar.json", "w"), ensure_ascii=False, indent=1)
    # soy ağacı
    soy = []
    for b in bl:
        soy.append(dict(ad=b["ad"], tur="blok", dogum_myo=b["dogum_myo"], katildigi=(b["ust_parca"] and f"parça {b['ust_parca']}") or "-", katilma_myo=b.get("birlesme_myo"), bugun=b["bugunku_levha"]))
    for oc in O.OKYANUSLAR:
        soy.append(dict(ad=oc["ad"], tur="okyanus", dogum_myo=oc["acilis"], kapanis_myo=oc["kapanis"], yakalar=[oc["A"], oc["B"]],
                        bugun=("açık" if oc["kapanis"] == 0 else ("Doğu Havza Levhası (kalıntı)" if oc["ad"] == "Yeni Mor Okyanusu" else "kapandı, dikişi: " + {
                            "Kaynak Okyanusu": "Kaynak Sırası ve Uzak Sıra", "Ata Okyanusu": "Mavi Dağlar", "Orta Okyanus": "Köz Masifleri", "Mor Okyanusu (kama)": "Eski ve Yeni Mor'a bölündü",
                            "Eski Mor Okyanusu": "Şerit dikişi (Şerit Yaylası'nın kuzeyi)"}.get(oc["ad"], "")))))
    for ad, d_, n in (("Büyük Okyanus", 3400, "Büyük Okyanus Levhası"), ("Doğu Okyanusu", 90, "Doğu Okyanusu Levhası"), ("Kutup Okyanusu", 160, "Kutup Levhası")):
        soy.append(dict(ad=ad, tur="okyanus", dogum_myo=d_, kapanis_myo=0, bugun=n))
    for sc in [("İlk Birlik", 1000, 750), ("Büyük Birlik", 295, 190), ("Kuzey Kıtası", 430, 0), ("Doğu Parça", 150, 22)]:
        soy.append(dict(ad=sc[0], tur="kıta topluluğu", dogum_myo=sc[1], dagilma_myo=sc[2]))
    json.dump(soy, open(f"{CIK}/soy_agaci.json", "w"), ensure_ascii=False, indent=1)
    # tarih
    tarih = dict(
        _not="Tek kaynak olaylar.py. Zaman MYÖ. Koordinatlar atlas tuvali enlem boylam.",
        donemler=[{"ad": d["ad"], "aralik_myo": list(d["aralik"]), "ozet": d["ozet"], "olaylar": [dict(yas_myo=o[0], baslik=o[1], aciklama=o[2]) for o in d["olaylar"]]} for d in O.DONEMLER],
        sinir_cizelgesi=[dict(ad=a, tur=b.split(" (")[0], tur_notu=(b.split(" (", 1)[1].rstrip(")") if " (" in b else None), yakalar=c, baslangic_myo=e, bitis_myo=f, dayanak=g)
                         for a, b, c, e, f, g in O.SINIR_CIZELGESI],
        okyanuslar=[dict(ad=o["ad"], acilis_myo=o["acilis"], kapanis_myo=o["kapanis"], yaka_A=o["A"], yaka_B=o["B"],
                         dalma=[dict(baslangic_myo=a, ustteki_yaka=b) for a, b in o["dalma"]], sirt_myo=o["sirt"]) for o in O.OKYANUSLAR],
        bugunku_levhalar_metin=[dict(ad=a, boyut=b, kapsam=c, hareket=d) for a, b, c, d in O.LEVHALAR],
        yaslar_geri_kurgu=YASLAR,
        hareket_anahtar_kareleri=dict(parcalar=O.HAREKET, bagli_3=O.BAGLI_3, kopma_5_7=O.KOPMA_5_7, guney_kita_cerceve_px=O.GUNEY_KITA, derin_1_km=O.DERIN_1, derin_guney_kita_km=O.DERIN_GK),
        okyanus_geometri=O.OKYANUS_GEOMETRI,
        yer_sekilleri=TP.sekiller(ksx, ksy),
        yer_adlari=yer_adlari(ksx, ksy),
        hikaye_numaralari=HIKAYE_NO,
    )
    json.dump(tarih, open(f"{CIK}/tarih.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
