"""Gerçekçi deniz tabanı: sahibin son Merak haritasının karasına dokunmadan bütün denizi yeniden kurar (16000 × 7719, Merak kodlaması).

Model (Merak 16k pikseli ≈ 2,5 km):
1. Açık okyanus tabanı yaştan: her sırta uzaklık / yarı açılma hızı = yaş (milyon yıl); derinlik Stein ve Stein (1992) GDH1:
   t < 20: 2600 + 365·√t, t ≥ 20: 5651 − 2473·e^(−0,0278 t). Sırtlar hikâyeye göre: Batı (yavaş, 1,2 cm/yıl), Doğu (hızlı, 5),
   Kutup (çok yavaş, 0,3; derin yarık vadisi), Güney (1,5), ve uzak okyanusta iki sırt. Sırtlar dönüşüm faylarıyla kesik parçalar;
   yaş alanındaki basamaklar kırık zonları olarak kalır. Yavaş sırtlarda eksen vadisi.
2. Kıta kenarı her kıyı tipine göre (kiyi_duzelt.tipler, gerçek karşılıklar): sahanlık genişliği, sahanlık kırığı derinliği, yamaç
   genişliği; ardından yükseliş (continental rise) okyanus tabanına iner. Kıyıdan uzaklık yalnız açık suya göre.
3. Etkin kenarlar (olaylar.py): Doğu Hendeği 2'nin doğu kıyısı ve 3'ün kuzeydoğusunda açık ve derin (6,7 km), 3'ün doğusunda tortuyla
   dolu (4,6 km; 6 MYÖ olayı); kıyıdan yaklaşık 130 km açıkta, dış kabarıklıkla. Ada Hendeği sahibin çizdiği yerde (5,2 km).
4. İç denizler bölge bölge: Doğu Havzası (eski Mor Okyanusu kalıntısı, 3,3 km), batı havzası (makas açılması, Biscay benzeri, 3 km),
   Ada çevresi (yay ardı gerilmesi, Ege benzeri, 1,2 ile 1,8 km), Batı Körfezi (dönme merkezine yakın, 0,7 km), Güneydoğu Kanalı
   (Kızıldeniz benzeri: 1,1 km ana oluk, eksende 2,3 ile 2,8 km), 3'ün doğu körfezi (sığ, 150 m).
5. Doku: sahanlıkta hafif dalga ve buzul kıyılarında sahanlığı kesen oluklar, yamaçta denizaltı kanyonları, okyanus tabanında sırta
   paralel uzanan abisal tepeler (yavaş sırtta kaba, hızlıda düz; kıta yakınında tortuyla örtülü), sıcak nokta izi (3'ün güneyinde,
   62 MYÖ olayı) ve dağınık denizaltı dağları. Hiçbir denizaltı dağı yüzeye çıkmaz.
Kara pikselleri ve kıyı çizgisi değişmez. Deniz en sığ −40 m (Merak'ta sığ denizin benek benek kara çıkmaması için), en derin
−6800 m (Merak kodlamasının alt sınırı 6840 m).
Kullanım: python3 deniz_derinlik.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
from matplotlib.path import Path
from merak_birlestir import S
from merak_kiyi import deniz_kodla
import kiyi_duzelt as KD

Image.MAX_IMAGE_PIXELS = None
P = "/tmp/claude-0/-home-user/1cb340b3-df7d-519b-96f4-5170b8cfb37a/scratchpad/"
H16, W16 = 7719, 16000
KM = 2.5
rng = np.random.default_rng(2026)

# ---------------------------------------------------------------- sırtlar (16k piksel), yarı açılma hızı km/My
def _parcali(sabit, ekseni, bas, son, adim, kayma, kok):
    r = np.random.default_rng(kok); pts = []; k = bas; ofs = 0.0
    while k < son:
        uz = r.uniform(*adim); ofs = np.clip(ofs + r.uniform(-kayma, kayma), -2.5 * kayma, 2.5 * kayma)
        seg = np.arange(k, min(k + uz, son), 3.0)
        dal = 380 * np.sin(seg / 1900.0 + 1.7 * kok) + 140 * np.sin(seg / 620.0 + 2.9 * kok)   # büyük kıvrımlar: düz çizgi olmasın
        pts.append(np.c_[seg, sabit + ofs + dal] if ekseni == "x" else np.c_[sabit + ofs + dal, seg])
        k += uz
    return np.vstack(pts)          # (x, y) ya da (y, x) sırası aşağıda düzeltilir


def sirtlar():
    S_ = []
    def ns(x, kok, y0=0, y1=H16, adim=(300, 800), kay=90):    # kuzey güney uzanan
        p = _parcali(x, "y", y0, y1, adim, kay, kok); return p[:, [0, 1]]
    S_.append(("Batı sırtı", ns(5600, 1), 12.0, True))
    S_.append(("Doğu sırtı", ns(10900, 2), 50.0, False))
    S_.append(("Uzak sırt", ns(14200, 3), 30.0, False))
    S_.append(("Batı uzak sırtı", ns(2600, 4), 25.0, False))
    kut = _parcali(1250, "x", 5600, 10900, (400, 900), 60, 5); S_.append(("Kutup sırtı", np.c_[kut[:, 0], kut[:, 1]], 3.0, True))
    gun = _parcali(5050, "x", 5600, 10900, (400, 900), 70, 6); S_.append(("Güney sırtı", np.c_[gun[:, 0], gun[:, 1]], 15.0, True))
    return S_


def gdh1(t):
    t = np.maximum(t, 0)
    return np.where(t < 20, 2600 + 365 * np.sqrt(t), 5651 - 2473 * np.exp(-0.0278 * t))


def yas_alani(shape, olcek):
    """olcek: 16k pikselinin bu ızgaradaki karşılığı. (yaş My, hız km/My, sırt uzaklığı km, yön açısı) döner."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    q = np.c_[xx.ravel() * olcek, yy.ravel() * olcek]
    yas = np.full(h * w, 1e9, np.float32); hiz = np.zeros(h * w, np.float32); dmin = np.full(h * w, 1e9, np.float32)
    yavas = np.zeros(h * w, bool); TY = 6.0; top = np.zeros(h * w, np.float64)
    for ad, pts, v, slow in sirtlar():
        # boylamda sarmal: kopyalar ±16000
        pp = np.vstack([pts, pts + [W16, 0], pts - [W16, 0]])
        d, _ = cKDTree(pp).query(q)
        d = d * KM; t = d / v
        top += np.exp(-np.minimum(t, 400) / TY)
        m = t < yas
        yas[m] = t[m]; hiz[m] = v; dmin[m] = d[m]; yavas[m] = slow
    yumusak = -TY * np.log(np.maximum(top, 1e-30))          # yumuşak en küçük: sırtlar arası sınırlarda kırışık yok
    return yumusak.reshape(h, w).astype(np.float32), hiz.reshape(h, w), dmin.reshape(h, w), yavas.reshape(h, w)


def okyanus_tabani(shape, olcek):
    yas, hiz, dmin, yavas = yas_alani(shape, olcek)
    z = -gdh1(yas)
    # yavaş sırtlarda eksen vadisi (yarık), çok yavaşta sırt daha derin
    vadi = np.where(yavas, 1300 * np.exp(-(dmin / 14.0) ** 2), 0) + np.where(hiz < 5, 500 * np.exp(-(dmin / 80.0) ** 2), 0)
    z = z - vadi
    gy, gx = np.gradient(ndimage.gaussian_filter(yas, 2))
    aci = ndimage.gaussian_filter(gx ** 2 / np.maximum(gx ** 2 + gy ** 2, 1e-12), 12)   # cos²(açılma yönü), yumuşak
    pur = ndimage.gaussian_filter(np.interp(hiz, [3, 12, 30, 50], [320, 260, 140, 80]), 15)  # abisal tepe genliği
    return z.astype(np.float32), aci.astype(np.float32), pur.astype(np.float32)


def yonlu_gurultu(shape, c2, uzun, kisa, kok):
    """c2 = cos²(yön). Yöne DİK uzanan tepeler: x ve y'de uzamış iki gürültünün yön ağırlıklı karışımı."""
    r = np.random.default_rng(kok)
    a = r.standard_normal(shape).astype(np.float32); b = r.standard_normal(shape).astype(np.float32)
    nx = ndimage.gaussian_filter(a, (kisa, uzun)); ny = ndimage.gaussian_filter(b, (uzun, kisa))
    nx /= nx.std() + 1e-6; ny /= ny.std() + 1e-6
    return (c2 * ny + (1 - c2) * nx).astype(np.float32)


# ---------------------------------------------------------------- kıyı tipleri (km, m, km)
TIP = {"fiyort": (70, -250, 45), "kalkan": (150, -150, 60), "ova": (140, -110, 60), "arktik": (450, -80, 90),
       "tepe": (30, -150, 40), "kafkas": (15, -120, 25), "konkan": (80, -100, 50), "volkan": (25, -150, 35),
       "tihama": (35, -60, 30), "kantabria": (20, -200, 30), "ria": (40, -170, 40), "delta": (90, -50, 60),
       "ege": (15, -150, 25), "baja": (25, -150, 35), "hürmüz": (35, -100, 40)}
BUZUL = {"fiyort": 250, "kalkan": 120, "arktik": 60}

IC_POLIGON = [(6640, 2790), (7400, 2420), (8450, 2420), (8520, 3000), (8320, 3300), (8680, 3820), (8560, 3990),
              (8180, 3700), (7880, 3440), (7600, 3320), (7100, 3260), (6880, 3060), (6640, 2980)]
KOY_POLIGON = [(8600, 3300), (8880, 3300), (8900, 3640), (8600, 3640)]
TOHUM = [((7800, 2680), 220, -3300), ((8150, 2650), 150, -2600), ((8000, 3000), 150, -2800), ((7250, 2960), 180, -3000),
         ((7550, 2950), 110, -1300), ((7650, 3150), 100, -1800), ((6850, 2900), 120, -700),
         ((8030, 3420), 90, -1200), ((8150, 3560), 90, -1100), ((8300, 3700), 90, -1200)]
KANAL_EKSEN = [(7995, 3330), (8010, 3420), (8080, 3500), (8160, 3580), (8225, 3650), (8300, 3720), (8400, 3790)]   # ölçülen orta hat
HENDEK = [(9560, 1620), (9600, 1900), (9625, 2200), (9645, 2500), (9640, 2720), (9560, 2960), (9360, 3080), (9130, 3200),
          (9010, 3450), (8965, 3750), (8890, 4050), (8790, 4260)]   # Doğu Hendeği ekseni (16k)
SICAK_NOKTA = [(8720, 4150), (8700, 4500), (8650, 4850), (8560, 5150), (8450, 5450), (8380, 5650)]

Y0, Y1, X0, X1 = 900, 4900, 5650, 10350          # 16k ayrıntı kutusu


def sm(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def main():
    g = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    kara = g > S
    # ---- 1. küresel taban (8k), sonra 16k'ya
    h8, w8 = H16 // 2, W16 // 2
    F8, aci8, pur8 = okyanus_tabani((h8 // 2, w8 // 2), 4.0)                # 4k ızgarada
    buy = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((w8, h8), Image.BILINEAR))
    F8, aci8, pur8 = buy(F8), buy(aci8), buy(pur8)
    tep8 = yonlu_gurultu((h8, w8), aci8, 6.0, 2.0, 11)
    kara8 = kara[:h8 * 2:2, :w8 * 2:2]
    dk8 = ndimage.distance_transform_edt(~kara8) * 2 * KM
    tort8 = np.exp(-dk8 / 450.0)
    z8 = F8 + 450 * tort8 + 0.6 * pur8 * (1 - 0.85 * tort8) * tep8
    z16 = np.array(Image.fromarray(z8.astype(np.float32), "F").resize((W16, H16), Image.BILINEAR))
    del F8, tep8, dk8, tort8
    # ---- 2. ayrıntı kutusu (16k)
    k = kara[Y0:Y1, X0:X1]; sh = k.shape
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    su = ~k
    L, n = ndimage.label(su); sz = ndimage.sum(su, L, range(1, n + 1)); acik = np.isin(L, np.nonzero(sz >= 5000)[0] + 1)
    dk, (iy, ix) = ndimage.distance_transform_edt(acik, return_indices=True)
    dk = dk * KM
    dk = np.where(acik, np.maximum(ndimage.gaussian_filter(dk, 5), 0), dk)
    # kıyı tipi: kiyi_duzelt'in parça etiketleri (1600..4200, 6300..9700) bu kutuya
    LBk = np.load(P + "aa_LB16.npy").astype(np.int16)
    LB = np.zeros(sh, np.int16); LB[1600 - Y0:4200 - Y0, 6300 - X0:9700 - X0] = LBk
    T = KD.tipler(LB, yy, xx, k)
    Tc = T[iy, ix]                                       # her deniz pikseline en yakın kıyının tipi
    Ws = np.zeros(sh, np.float32); br = np.zeros(sh, np.float32); Wsl = np.zeros(sh, np.float32); buz = np.zeros(sh, np.float32)
    for kk, ad in enumerate(KD.AD):
        if not ad:
            continue
        m = Tc == kk
        Ws[m], br[m], Wsl[m] = TIP[ad]; buz[m] = BUZUL.get(ad, 0)
    bos = Ws == 0
    Ws[bos], br[bos], Wsl[bos] = 40, -150, 40
    def suz(a, s_):
        return ndimage.gaussian_filter(a, s_)
    Ws, br, Wsl, buz = suz(Ws, 40), suz(br, 40), suz(Wsl, 40), suz(buz, 40)
    # iç denizler
    pts = np.c_[xx.ravel(), yy.ravel()]
    m_ic = Path(IC_POLIGON).contains_points(pts).reshape(sh).astype(np.float32)
    m_koy = Path(KOY_POLIGON).contains_points(pts).reshape(sh).astype(np.float32)
    m_ic = np.clip(suz(m_ic, 70) * 1.2, 0, 1); m_koy = np.clip(suz(m_koy, 25) * 1.2, 0, 1)
    pay = np.zeros(sh, np.float32); ag = np.zeros(sh, np.float32)
    for (cx, cy), R, F in TOHUM:
        w_ = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) * KM ** 2) / (2 * R ** 2)).astype(np.float32)
        pay += w_ * F; ag += w_
    Fic = pay / np.maximum(ag, 1e-6)
    # kanal ekseni
    kp = np.vstack([np.array(KANAL_EKSEN[i], float) + (np.array(KANAL_EKSEN[i + 1], float) - KANAL_EKSEN[i]) * t
                    for i in range(len(KANAL_EKSEN) - 1) for t in np.linspace(0, 1, 60)[:, None]])
    dka, ika = cKDTree(kp).query(pts); dka = dka.reshape(sh) * KM; tk = (ika / (len(kp) - 1)).reshape(sh)
    eksen = np.interp(tk, [0, 1], [-2600, -2200])
    ic_k = (tk > 0.01) & (tk < 0.97)
    Fo = z16[Y0:Y1, X0:X1].copy()
    F = (1 - m_ic) * Fo + m_ic * Fic
    F = (1 - m_koy) * F + m_koy * (-150.0)
    # edilgen kenar profili
    u = dk - Ws
    raf = -20 + (br + 20) * np.clip(dk / np.maximum(Ws, 1), 0, 1) ** 1.2
    wr = 80 + 220 * (1 - m_ic)                                 # yükseliş genişliği: açık okyanusta 300 km
    gg = 0.55 * sm(u / Wsl) + 0.45 * (1 - np.exp(-np.maximum(u - 0.5 * Wsl, 0) / wr))
    zp = np.where(u < 0, raf, br + (F - br) * gg)
    zp = F + (zp - F) * (1 - sm((dk - 700) / 500))            # 1200 km ötesinde kıyı tipinin izi kalmasın (en yakın kıyı ışınları)
    gyy0, gxx0 = np.gradient(suz(dk.astype(np.float32), 3))
    kanyon_on = yonlu_gurultu(sh, ndimage.gaussian_filter(np.sin(np.arctan2(gyy0, gxx0)) ** 2, 6), 12.0, 3.0, 23)
    # etkin kenar: Doğu Hendeği, açık hat (kıyıdan yaklaşık 130 km açıkta). İşaretli uzaklık: kara tarafı eksi.
    hp = np.vstack([np.array(HENDEK[i], float) + (np.array(HENDEK[i + 1], float) - HENDEK[i]) * t
                    for i in range(len(HENDEK) - 1) for t in np.linspace(0, 1, 120)[:, None]])
    hp = np.c_[ndimage.gaussian_filter1d(hp[:, 0], 70, mode="nearest"), ndimage.gaussian_filter1d(hp[:, 1], 70, mode="nearest")]   # köşesiz yay
    dT, iT = cKDTree(hp).query(pts); dT = dT.reshape(sh) * KM; tT = (iT / (len(hp) - 1)).reshape(sh)
    tang = np.gradient(hp, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None] + 1e-9
    nrm = np.c_[tang[:, 1], -tang[:, 0]]                       # hattın sağı (kuzeyden güneye giderken batı) kara tarafı
    vx = xx.ravel() - hp[iT, 0]; vy = yy.ravel() - hp[iT, 1]
    isaret = np.sign(vx * nrm[iT, 0] + vy * nrm[iT, 1]).reshape(sh)   # +: kara tarafı
    sgn = -isaret * dT                                          # eksi: kara tarafı (önyay), artı: okyanus tarafı
    Tdep = np.interp(yy, [1600, 1750, 2950, 3250, 4000, 4300], [-5800, -6700, -6700, -4600, -4600, -4300])
    Tdep = np.minimum(Tdep, F - 300)                            # hendek çevresindeki tabandan en az 300 m derin
    frac = (dk - Ws) / np.maximum(dk - Ws + dT, 1)
    onyay = np.where(dk < Ws, raf, br + (Tdep - br) * sm(frac) ** 0.9)
    ard = F + (Tdep - F) * np.exp(-(sgn / 40.0) ** 2) + 350 * np.exp(-((sgn - 100) / 60.0) ** 2)
    za = np.where(sgn < 0, onyay, ard)
    za = za + np.where(sgn < 0, 90 * kanyon_on * sm(-sgn / 15) * sm((dk - Ws) / 20), 0)    # önyay yamacında kanyonlar
    wa = sm((320 - dT) / 160) * sm(tT / 0.04) * sm((1 - tT) / 0.08) * sm((xx - 8600) / 120) * (1 - m_koy) * (1 - m_ic)
    wa = np.where(acik, wa, 0).astype(np.float32)
    z = (1 - wa) * zp + wa * za
    # Güneydoğu Kanalı eksen oluğu kıta kenarı profilinden sonra: kanal dar olduğu için sahanlıklar ekseni örtmesin
    wk = np.exp(-(dka / 24.0) ** 2) * sm(tk / 0.12) * sm((0.97 - tk) / 0.2) * (~k)
    wk = ndimage.gaussian_filter(wk.astype(np.float32), 4)
    z = np.minimum(z, (1 - wk) * z + wk * (0.8 * eksen))
    # Ada Hendeği (sahibin oluğu)
    ol = np.load(P + "ada_oluk.npy"); om = np.zeros(sh, bool)
    om[ol[:, 1] - Y0, ol[:, 0] - X0] = True
    om = ndimage.binary_erosion(ndimage.binary_dilation(om, iterations=3), iterations=3)
    dA = ndimage.distance_transform_edt(~om) * KM
    z = np.minimum(z, z + (-5200 - z) * np.exp(-(dA / 18.0) ** 2))
    # doku
    gyy, gxx = np.gradient(suz(dk.astype(np.float32), 3))
    aci_k = np.arctan2(gyy, gxx)                               # kıyıya dik yön
    s2 = np.sin(aci_k) ** 2                                    # cos²(kıyıya dik yön + 90°): kıyıya dik uzanan
    s2 = ndimage.gaussian_filter(s2, 6)
    kanyon = yonlu_gurultu(sh, s2, 12.0, 3.0, 21)
    oluk = yonlu_gurultu(sh, s2, 14.0, 3.0, 22)
    ince = suz(rng.standard_normal(sh).astype(np.float32), 2.0); ince /= ince.std()
    yamac = np.exp(-((u - 0.6 * Wsl) / (0.7 * Wsl + 1)) ** 2)
    z = z + np.where(u < 0, 12 * ince - 0.7 * buz * np.clip(oluk - 0.8, 0, None) * sm(dk / 20), 0) + 150 * kanyon * yamac * (1 - 0.5 * m_ic)
    aci16 = np.asarray(Image.fromarray(aci8, "F").resize((W16, H16), Image.BILINEAR))[Y0:Y1, X0:X1]
    tep16 = yonlu_gurultu(sh, aci16, 10.0, 3.0, 12)
    fade = np.minimum.reduce([yy - Y0, Y1 - 1 - yy, xx - X0, X1 - 1 - xx]).astype(np.float32)
    fade = sm(fade / 350)
    tort = np.exp(-dk / 450.0)
    pur16 = np.asarray(Image.fromarray(pur8, "F").resize((W16, H16), Image.BILINEAR))[Y0:Y1, X0:X1]
    z = fade * z + (1 - fade) * Fo                            # kutu kenarında küresel alana kaynaşır
    z16[Y0:Y1, X0:X1] = z
    # ---- 3. denizaltı dağları
    def dag(cx, cy, h_, R):
        r0 = int(R * 3); ya, yb, xa, xb = int(cy) - r0, int(cy) + r0, int(cx) - r0, int(cx) + r0
        if ya < 0 or xa < 0 or yb > H16 or xb > W16:
            return
        Y, X = np.mgrid[ya:yb, xa:xb]
        r = np.hypot(X - cx, Y - cy) / R
        ek = (h_ * np.exp(-r ** 1.6)).astype(np.float32); bol = z16[ya:yb, xa:xb]
        z16[ya:yb, xa:xb] = np.where(ek > 1, np.minimum(bol + ek, np.maximum(bol, -300)), bol)
    zinc = np.vstack([np.array(SICAK_NOKTA[i], float) + (np.array(SICAK_NOKTA[i + 1], float) - SICAK_NOKTA[i]) * t
                      for i in range(len(SICAK_NOKTA) - 1) for t in np.linspace(0, 1, 40)[:, None]])
    for j, t in enumerate(np.arange(0, 1.0001, 0.07)):
        cx, cy = zinc[int(t * (len(zinc) - 1))] + rng.normal(0, 8, 2)
        dag(cx, cy, 2300 + 2300 * t, 10 + 8 * t)              # yaşlı uç alçak ve gömülü, genç uç yüksek
    ac = ~kara
    for _ in range(420):
        cx, cy = rng.uniform(0, W16), rng.uniform(300, H16 - 300)
        if not ac[int(cy), int(cx)]:
            continue
        if X0 < cx < X1 and Y0 < cy < Y1 and z16[int(cy), int(cx)] > -3500:
            continue                                            # kıta kenarına ve iç denize koyma
        dag(cx, cy, rng.uniform(700, 2600), rng.uniform(5, 14))
    # ---- 4. sınırlar ve yazım
    z16 = np.round(np.clip(z16, -6800, -40) / 5.0) * 5.0          # 5 m'lik adım: görünmez, PNG dosyası küçülür
    out = g.copy()
    out[~kara] = deniz_kodla(z16[~kara]).astype(np.int32)
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    np.save(P + "deniz_z16_kutu.npy", z16[Y0:Y1, X0:X1])
    r = {"kara_maskesi_farki": int(((out > S) != kara).sum()), "kara_degisen": int((out[kara] != g[kara]).sum()),
         "deniz_p10_p50_p90": np.percentile(z16[~kara], [10, 50, 90]).round().tolist(), "en_derin": round(float(z16[~kara].min()))}
    json.dump(r, open("notlar/deniz_derinlik_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(r)


if __name__ == "__main__":
    main()
