"""Kaynak Sırası'nın güney eteğindeki kıyı sırasını yükseltir (13 Aralık, sahip, atlas ekran görüntüsüyle: "şuradaki sırayı yükselt
yağmuru kesecek kadar").

Neden: ana sıra x≈7900'de kuzeye dönüyor; kıyı şeridindeki ikinci sıra (y≈2530 ile 2560 arası) x 7940 ile 7980 arasında 1150 ile
1600 m'ye, x 8040 ile 8100 arasında 900 ile 1800 m'ye düşüyor. İç Deniz'den gelen nem bu boşluklardan geçip kuzeye yağıyor.
Atlas motoru engellenmeyi adım başına (25 km) tırmanışla ölçer: eşik 300 m, e-katlama 700 m. Kıyıdan sırta ~110 km'de ~2800 m
çıkan bir sırt adım başına ~600 m kazandırır; yani nemin çoğu denize bakan yamaçta kalır.

Yöntem: gerçek karşılık. Pontus Dağları (Karadeniz kıyı sırası, arkasında kuru Anadolu platosu; deniz kuzeyde) AWS z8 DEM'inden,
kuzey güney çevrilip doğu batı aynalanarak sıranın boşluklu kesimine yerleştirilir (kopya olmasın: 40 km'lik gürültülü bükme).
Kaynak yükseklik, kıyıdan içeri rampalı ve uçlara doğru incelen bir ağırlıkla mevcut araziye karıştırılır; vadiler mevcut yüksekliğin
%85'inin altına inmez. Kıyıdan içeriye çarpan rampayla açılır (kıyı ve ova alçak kalır), batı ucu zaten yüksek olan ana
sıraya bağlanır (çarpan 1'e iner), doğu ucu incelerek biter. Kıyı ve deniz değişmez; yalnız yükseklik artar.
Kullanım: python3 yagmur_sirasi.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import dem

Image.MAX_IMAGE_PIXELS = None
PX = 2.46
PENCERE = (2400, 2700, 7790, 8000)
X_BATI, X_DOGU = 7835, 9000
BATI_GECIS, DOGU_GECIS = 45, 100
KUTU = (34.0, 44.0, 39.6, 42.0)          # Pontus Dağları (lon0, lon1, lat0, lat1)
KAYNAK_Z = 8
CAPA = ((2552, 8030), (40.95, 39.6))     # hedef (y, x) ↔ kaynak (enlem, boylam)
OLCEK = 1.0
YUKSEKLIK_CARPAN = 0.92                  # kaynak tepelerini (Kaçkar 3900) bizim sıranın sırt yüksekliğine yaklaştırır
KIYI_RAMPA_PX = (8.0, 30.0)              # kıyı uzaklığı: ağırlık bu aralıkta 0'dan 1'e açılır
KUZEY_PX = (50.0, 90.0)                 # kıyı uzaklığı: bundan içeride ağırlık söner (kuzey plato olduğu gibi kalır)
BUKME_PX = 16.0
D0_PX = 9.0                              # sırt çizgisi kıyıdan ~75 km içeride (Toroslar, Pontus: 50-100 km)
GEN_IC_PX, GEN_DENIZ_PX = 9.0, 8.0
HEDEF_M = 1800.0                         # eklenen tepe yüksekliği (taban ~700 ile birlikte ≈2700 ile 3000 m)
DOKU_SIGMA = 12.0
TAVAN_HP = 350.0
GENLIK = 1.0
TEPE_TAVAN = 3500.0
TOHUM = 77


def main():
    g = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    y0, y1, x0, x1 = PENCERE
    b = g[y0:y1, x0:x1]
    z0 = coz(b).astype(np.float64)
    kara = b > S
    rng = np.random.default_rng(TOHUM)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
    bk = [ndimage.gaussian_filter(rng.standard_normal(b.shape), 25.0) for _ in range(2)]
    bk = [v / v.std() for v in bk]
    xs, ys = xx + BUKME_PX * bk[1], yy + BUKME_PX * bk[0]

    K = dem.Kaynak(*KUTU, z=KAYNAK_Z).doldur(kutu=KUTU)
    K.dolu = ndimage.gaussian_filter(K.dolu, 1.0)
    (r_, c_), (la0, lo0) = CAPA
    C = np.cos(np.radians(la0))
    # kuzey güney çevrik (deniz bizde güneyde), doğu batı aynalı
    zz = (-(xs - c_) * PX + 1j * (ys - r_) * PX) / OLCEK
    zsrc = K.ornek(lo0 + zz.real / (111.32 * C), la0 + zz.imag / 110.6) * YUKSEKLIK_CARPAN

    kiyi_uz = ndimage.distance_transform_edt(kara)
    t = lambda a: np.clip(a, 0, 1) ** 2 * (3 - 2 * np.clip(a, 0, 1))
    n1 = lambda n, s: (lambda v: v / (v.std() + 1e-9))(ndimage.gaussian_filter1d(rng.standard_normal(n), s, mode="nearest"))
    xa = np.arange(x0, x1)
    d0 = D0_PX + 8.0 * n1(len(xa), 22.0)                    # sırt çizgisinin kıyıdan uzaklığı (gürültülü, kıyıyı izler)
    wi = GEN_IC_PX * (1 + 0.25 * n1(len(xa), 30.0))          # iç yamaç genişliği (yavaş iner)
    wd = GEN_DENIZ_PX * (1 + 0.2 * n1(len(xa), 30.0))        # deniz yamacı (daha dik)
    hedef = HEDEF_M * (1 + 0.14 * n1(len(xa), 28.0))
    tapar = t((xa - X_BATI) / BATI_GECIS) * t((X_DOGU - xa) / DOGU_GECIS)
    zsm = ndimage.gaussian_filter(np.where(kara, z0, 0), 2.5)
    ya, yb = 2515 - y0, 2560 - y0
    yc = ndimage.median_filter(ya + zsm[ya:yb].argmax(0).astype(float), 15, mode="nearest")
    yc = ndimage.gaussian_filter1d(yc, 5.0, mode="nearest")           # mevcut sırt çizgisi
    d = (yy - y0) - yc[None, :]                                        # +: güney (deniz yamacı)
    prof = np.exp(-0.5 * np.where(d > 0, d / wd[None, :], d / wi[None, :]) ** 2)
    R = (hedef * tapar)[None, :] * prof * kara
    # gerçek Pontus dokusu: yüksek geçiren süzgeç, sırt yüksekliğiyle büyür
    hp = zsrc - ndimage.gaussian_filter(zsrc, DOKU_SIGMA)
    hp = TAVAN_HP * np.tanh(hp / TAVAN_HP)
    yeni = np.where(kara, z0 + R + GENLIK * hp * np.clip(R / 700.0, 0, 1), z0)
    yeni = np.where(kara, np.maximum(yeni, np.minimum(z0, 3.0) if False else z0), z0)
    yeni = np.minimum(yeni, np.maximum(z0, TEPE_TAVAN))
    w = np.clip(R / 50.0, 0, 1)

    out = g.copy()
    degisti = kara & (np.abs(yeni - z0) > 0.5)
    out[y0:y1, x0:x1] = np.where(degisti, kodla(yeni).astype(np.int32), b)
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    zs2 = ndimage.gaussian_filter(np.where(kara, yeni, 0), 3.0)
    rapor = {"kara_farki_px": int(((out > S) != (g > S)).sum()), "deniz_degisen_px": int(((g <= S) & (out != g)).sum()),
             "degisen_px": int(degisti.sum()), "tepe_maks_m": float(yeni.max()),
             "kaynak_deniz_payi": float((zsrc[w > 0.3] < 5).mean()),
             "x_tepe": {int(x): [round(float(z0[:, x - x0].max())), round(float(yeni[:, x - x0].max()))] for x in range(7800, 7990, 20)}}
    json.dump(rapor, open("notlar/yagmur_sirasi_bati_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(rapor, ensure_ascii=False))


main()
