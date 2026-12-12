"""Kıyıların gerçek kıyı ölçümlerine göre biçimlendirilmesi (notlar/kiyi_olcum.json, notlar/KIYI_ARASTIRMASI.md).

Girdi: cikti/gercek_taban_z.npy (gerçek dokulu taban, kıyı rampası yok; maske çerçevesi, 1 piksel ≈ 2,1 km).
1. İç kesim düzeyi I: kıyıdan 30 ile 70 km içerideki ortalama yükseklik (yerel, yaklaşık 30 km yarıçaplı). Dar yarımada ve
   adalarda ölçek, karanın yarı genişliğine sıkıştırılır.
2. Şablon r(d): ölçülen kıyıların kuşak ortancalarının iç kesim düzeyine oranı. Dağ kıyısı şablonu (13 dağlık kıyının ortancası)
   ve alçak kıyı şablonu (Kuzey Karolina, Teksas, Bretanya), I'ya göre karıştırılır (200 m altı alçak, 800 m üstü dağ).
3. Her 1 piksellik uzaklık kuşağında, kıyı boyunca yaklaşık 20 km'lik pencerede yükseklik ortalaması şablona çekilir:
   yeni = T · u / ort(u), u = (z / S)^γ. γ kıyıya yaklaştıkça büyür: gerçek kıyılarda 90. yüzdelik ortancanın 3 ile 4 katıdır
   (sırtlar denize iner, vadi tabanları alçak kalır). Doku çarpımsal olarak korunur.
4. Kıyı boyunca değişkenlik: uzaklık ölçeği yaklaşık 40 km boyunda bir gürültüyle 0,6 ile 1,7 kat arasında değişir (dik yarlı
   kesimler ile geniş etekli kesimler sırayla gelir; ölçülen kıyılarda 1000 m'ye ulaşma uzaklığı 4 ile 35 km arasında değişir).
5. Vadiler: 150 km² üstü havzalı ırmaklar kıyı yamacını keser (taban eğimi su toplama alanıyla azalır, yamaç en çok yaklaşık 10°).
6. Deltalar ve alüvyon ovaları: denize ulaşan ırmakların ağzında, su toplama alanına göre yarıçaplı (4 km · (A / 1000 km²)^0,5,
   en çok 60 km) ova; ovadan alçak vadiler dolar, tepeler ovadan yükselir. Ova eğimi kıyıdan içeri yaklaşık 1 m/km.
Kara ve deniz sınırı değişmez. Çıktı: cikti/gercek_kiyi_z.npy, notlar/kiyi_gercek_raporu.json.
Kullanım: python3 kiyi_gercek.py [GIRDI.npy CIKTI.npy]
"""
import json, sys
import numpy as np
from scipy import ndimage
import fastscapelib as fs

PX = 2.1                       # km / piksel (maske çerçevesi)
# şablon: (uzaklık km, kuşak ortancası / iç kesim düzeyi); kuşak ortaları 0,5 1,5 3,5 7,5 15 30 60 km
DAG = [(0, 0.0), (0.5, 0.012), (1.5, 0.06), (3.5, 0.15), (7.5, 0.32), (15, 0.5), (30, 0.9), (60, 1.0)]
ALCAK = [(0, 0.0), (0.5, 0.03), (1.5, 0.1), (3.5, 0.2), (7.5, 0.32), (15, 0.52), (30, 0.82), (60, 1.0)]
# kıyıya yakın kuşaklarda karşıtlık üssü (u = (z/S)^γ); 40 km'den içeride 1
GAMMA = [(0, 1.8), (3.5, 1.6), (7.5, 1.4), (15, 1.25), (30, 1.1), (40, 1.0)]
KUSAK_SAYI = 76                # 76 piksel ≈ 160 km'ye kadar kuşak kuşak
# Geniş kıyı ovası (sahibin isteği, 11 Aralık): iç denizin kuzey kıyısında, Kaynak Sırası'nın ucu ile yağmur seti yarımadası
# arası. Şablon Po ovası ve Kolhis ölçümlerinden (ortanca / iç düzey): Po'da 40 km'ye kadar iç düzeyin %5'inin altı, Kolhis'te
# 20 km'de %10; burada ova 30 km'de %5, 50 km'de %13, 75 km'de %30, 100 km'de %55, 150 km'de iç düzey (plato kenarı yaklaşık
# 2°'lik bir basamak); tabana dönüş 48 km yerine 158 km'de biter. Ovada yükseltme yapılmaz (plato kenarında sırt çıkmasın).
# Bölge 2000 px çerçevesinde çokgen.
OVA = [(0, 0.0), (1.5, 0.003), (7.5, 0.01), (15, 0.02), (30, 0.05), (50, 0.13), (75, 0.3), (100, 0.55), (125, 0.82), (150, 1.0)]
OVA_BOLGE = [(805, 470), (880, 462), (960, 462), (1012, 480), (1018, 540), (1012, 610), (805, 610), (795, 520)]
OVA_EK_KM = 110.0
OVA_ETKIN = False   # yerine gerçek karşılık (gercek_harita.BASAMAK, Yemen kıyısı): o bölgede şablon uygulanmaz (BASAMAK_W)
BASAMAK_W = "cikti/gercek_basamak_w.npy"
SIG_KIYI = 10.0                # kıyı boyu pencere (piksel)
# Vadiler: 150 km² eşiği ve 380 m/piksel yamaç plato kıyılarında sık, dar ve eşit aralıklı kesikler (tarak dişi) bırakıyordu
# (sahibin işaretlediği bozulma, 11 Aralık). Eşik 600 km², yamaç 230 m/piksel (yaklaşık 6°), 10 adım: daha seyrek, daha geniş vadiler.
VADI_ALAN = 600.0
VADI_YAMAC = 230.0
VADI_ADIM = 10


def sm(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def egri(x, e):
    e = np.array(e, float); return np.interp(x, e[:, 0], e[:, 1])


def kusak_ortalama(f, bin_, kara, n=KUSAK_SAYI, sig=SIG_KIYI):
    """Her piksel için: kendi uzaklık kuşağındaki karada, kıyı boyu gauss penceresinde f ortalaması."""
    out = np.zeros(f.shape, np.float32)
    for b in range(n):
        m = (bin_ == b) & kara
        if not m.any():
            continue
        y0, y1 = np.nonzero(m.any(1))[0][[0, -1]]; x0, x1 = np.nonzero(m.any(0))[0][[0, -1]]
        p = int(3 * sig) + 2
        sl = (slice(max(0, y0 - p), y1 + p + 1), slice(max(0, x0 - p), x1 + p + 1))
        mm = m[sl].astype(np.float32)
        a = ndimage.gaussian_filter(np.where(m[sl], f[sl], 0).astype(np.float32), sig)
        c = ndimage.gaussian_filter(mm, sig)
        o = out[sl]; o[m[sl]] = (a / np.maximum(c, 1e-6))[m[sl]]; out[sl] = o
    return out


def maske_ort(f, m, sig):
    a = ndimage.gaussian_filter(np.where(m, f, 0).astype(np.float32), sig)
    c = ndimage.gaussian_filter(m.astype(np.float32), sig)
    return a / np.maximum(c, 1e-6), c


def deltalar(z, kara, d):
    """Denize ulaşan ırmak ağızlarında alüvyon ovası. Döner: yeni z, ağız listesi."""
    ny, nx = z.shape
    grid = fs.RasterGrid([ny, nx], [PX * 1e3, PX * 1e3], fs.NodeStatus.FIXED_VALUE)
    fg = fs.FlowGraph(grid, [fs.SingleFlowRouter(), fs.MSTSinkResolver()])
    fg.update_routes(np.ascontiguousarray(np.where(kara, z, -10.0), dtype=np.float64))
    A = np.asarray(fg.accumulate(np.ascontiguousarray(kara.astype(np.float64)))).reshape(ny, nx) / 1e6   # km²
    al = np.asarray(fg.impl().receivers)[:, 0].astype(np.int64)
    alk = kara.ravel()[al].reshape(ny, nx)
    agiz = kara & ~alk & (A > 2500)                      # alıcısı deniz olan, 2500 km² üstü havzalı kara hücresi
    iy, ix = np.nonzero(agiz); Aa = A[iy, ix]
    sira = np.argsort(-Aa); iy, ix, Aa = iy[sira], ix[sira], Aa[sira]
    P = np.full(z.shape, np.inf, np.float32)             # ova yüzeyi (en alçak olan geçerli)
    agirlik = np.zeros(z.shape, np.float32)
    liste = []
    for y, x, a in zip(iy, ix, Aa):
        R = min(4.0 * (a / 1000.0) ** 0.5, 60.0)         # km
        rp = int(R / PX) + 3
        y0, y1, x0, x1 = max(0, y - rp), min(ny, y + rp + 1), max(0, x - rp), min(nx, x + rp + 1)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        r = np.hypot(yy - y, xx - x) * PX
        dd = d[y0:y1, x0:x1]
        p = 0.8 + 1.0 * dd + 0.015 * dd * dd             # ova yüzeyi (m): kıyıda birkaç m, 20 km içeride yaklaşık 26 m
        w = sm((R - r) / (0.35 * R))
        sl = (slice(y0, y1), slice(x0, x1))
        P[sl] = np.minimum(P[sl], np.where(w > 0, p, np.inf))
        agirlik[sl] = np.maximum(agirlik[sl], w)
        liste.append((int(x), int(y), round(float(a)), round(R, 1)))
    P = np.where(np.isfinite(P), P, 0)
    # dolgu: ovadan en çok yaklaşık 250 m yüksek kalan yer (vadi tabanları, alçak etekler) ovaya iner; yüksek tepeler kalır
    asim = np.clip((z - P) / 250.0, 0, 1)
    dolgu = agirlik * (1 - sm(asim))
    yeni = np.where(kara & (z > P), z - (z - P) * dolgu * 0.92, z)
    return yeni.astype(np.float32), liste, A


def vadiler(z, kara, d):
    """Kıyı yamacını kesen ırmak vadileri: 150 km² üstü havzalı akış hatlarında, kıyıdan 45 km içeriye kadar vadi tabanı
    ağızdan içeri eğimle yükselir (eğim su toplama alanıyla azalır: 100 km²'de 25 m/km, 10 000 km²'de 4 m/km); yamaçlar
    tabandan piksel başına en çok yaklaşık 380 m (yaklaşık 10°) yükselir. Yalnız alçaltır."""
    ny, nx = z.shape
    grid = fs.RasterGrid([ny, nx], [PX * 1e3, PX * 1e3], fs.NodeStatus.FIXED_VALUE)
    fg = fs.FlowGraph(grid, [fs.SingleFlowRouter(), fs.MSTSinkResolver()])
    fg.update_routes(np.ascontiguousarray(np.where(kara, z, -10.0), dtype=np.float64))
    A = np.asarray(fg.accumulate(np.ascontiguousarray(kara.astype(np.float64)))).reshape(ny, nx) / 1e6
    kanal = kara & (A > VADI_ALAN) & (d < 45)
    egim = 25.0 * (np.maximum(A, 100) / 100.0) ** -0.4            # m/km
    Zc = np.where(kanal, np.minimum(z, egim * np.maximum(d - 0.5 * PX, 0) + 2.0), np.inf).astype(np.float32)
    V = Zc.copy()
    for _ in range(VADI_ADIM):                                    # yamaç: komşudan en çok VADI_YAMAC m yukarı
        V = np.minimum(V, ndimage.grey_erosion(V, size=(3, 3)) + VADI_YAMAC)
    w = sm((48.0 - d) / 10.0)
    yeni = np.where(kara & np.isfinite(V), np.minimum(z, w * np.minimum(z, V) + (1 - w) * z), z)
    return yeni.astype(np.float32), int(kanal.sum())


def bicimle(z):
    """Kıyı biçimlendirmesi (1-6). Döner: yeni z, delta öncesi z, ağız listesi. Kara ve deniz sınırı değişmez."""
    z = z.astype(np.float32); kara = z > 0
    d = ndimage.distance_transform_edt(kara) * PX               # kıyıdan uzaklık (km)
    de = np.maximum(d - 0.5 * PX, 0.0)                          # kıyı pikseli 0 ile 2,1 km kuşağını temsil eder
    bin_ = np.clip((d / PX).astype(np.int32) - 1, 0, 10 ** 6)  # kıyı pikseli kuşak 0
    # dar kara: yarı genişlik 35 km'den azsa şablon uzaklığı sıkışır
    dmax = ndimage.grey_dilation(d, size=(31, 31))
    ks = np.clip(35.0 / np.maximum(dmax, 2 * PX), 1.0, 6.0)
    # kıyı boyu değişkenlik
    rng = np.random.default_rng(41)
    nz = ndimage.gaussian_filter(rng.standard_normal(z.shape).astype(np.float32), 20.0); nz /= nz.std() + 1e-9
    kv = np.exp(0.33 * np.clip(nz, -1.6, 1.6))
    dt = de * ks * kv
    from PIL import Image, ImageDraw
    im = Image.new("F", (z.shape[1], z.shape[0]), 0.0); o = z.shape[1] / 2000.0
    if OVA_ETKIN:
        ImageDraw.Draw(im).polygon([(x * o, y * o) for x, y in OVA_BOLGE], fill=1.0)
    Wg = ndimage.gaussian_filter(np.asarray(im), 10.0)
    # iç kesim düzeyi
    I1, c1 = maske_ort(z, kara & (d >= 30) & (d <= 70), 15.0)
    I2, c2 = maske_ort(z, kara & (d >= 8), 15.0)
    I3, _ = maske_ort(z, kara, 12.0)
    I = np.where(c1 > 0.05, I1, np.where(c2 > 0.05, I2, I3))
    I = np.maximum(maske_ort(I, kara, 6.0)[0], 1.0)
    # şablon karışımı
    wd = sm((I - 200.0) / 600.0)
    r = wd * egri(dt, DAG) + (1 - wd) * egri(dt, ALCAK)
    r = Wg * egri(dt, OVA) + (1 - Wg) * r
    T = I * r * 1.15                                            # ortalama, ortancanın üstündedir (sağa çarpık dağılım)
    S = kusak_ortalama(z, bin_, kara)
    g = egri(dt, GAMMA)
    u = (np.maximum(z, 1.0) / np.maximum(S, 1.0)) ** g
    M = kusak_ortalama(u, bin_, kara)
    yeni = T * u / np.maximum(M, 1e-6)
    yeni = np.minimum(yeni, z * (1.25 - 0.25 * Wg) + 30.0 * (1 - Wg))   # kıyı biçimlendirmesi kayda değer yükseltme yapmaz
    Dg = 48.0 + OVA_EK_KM * Wg
    gecis = sm((Dg - d) / (Dg / 4.0))                           # 36 ile 48 km arasında (ovada 118 ile 158 km) tabana döner
    yeni = np.where(kara, np.maximum(gecis * yeni + (1 - gecis) * z, 1.0), z).astype(np.float32)
    yeni, nk = vadiler(yeni, kara, d)
    print("vadi kanal hücresi", nk)
    once_delta = yeni.copy()
    yeni, agizlar, A = deltalar(yeni, kara, d)
    yeni = np.where(kara, np.maximum(yeni, 1.0), z).astype(np.float32)
    return yeni, once_delta, agizlar


def main():
    gir = sys.argv[1] if len(sys.argv) > 2 else "cikti/gercek_taban_z.npy"
    cik = sys.argv[2] if len(sys.argv) > 2 else "cikti/gercek_kiyi_z.npy"
    z = np.load(gir).astype(np.float32); kara = z > 0
    yeni, once_delta, agizlar = bicimle(z)
    import os
    if os.path.exists(BASAMAK_W):                                 # gerçek kıyı karşılığı olan bölge: taban aynen kalır
        Wb = np.load(BASAMAK_W)
        yeni = np.where(kara, Wb * z + (1 - Wb) * yeni, z).astype(np.float32)
    np.save(cik, yeni)
    np.save(cik.replace(".npy", "_delta_oncesi.npy"), once_delta)
    print("delta sayısı", len(agizlar), "en büyük", agizlar[:5])


if __name__ == "__main__":
    main()
