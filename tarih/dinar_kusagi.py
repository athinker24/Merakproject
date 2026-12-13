"""Eşik Bloğu'nun kuzey kıyı kuşağı: Dinar tipi çok sıralı bindirme kuşağı (13 Aralık, sahip: "Dinar tipi kuşağı kur").
Hikâye: notlar/MIKRO_LEVHA_ONERISI.md. Kaynak: gerçek Dinar Dağları (Triyeste'den Draç'a, doğu Adriyatik yakası, AWS z8).
Kaynak, kıyı hattı iç denizin kuzey kıyısına oturacak biçimde döndürülür (Dinar kıyısı GD'ya uzanır, bizim kıyı D'ya; +41°), deniz güneye gelir.
Yükseklik, 500 m üstünde 1,6 ile büyütülür (Dünya'daki sıraların 2,5 km'sine karşı hikâyedeki 3 km'lik doğu ucu); doğuda (Prokletije karşılığı) en yüksek.
Kaynak yükseklik kıyıdan içeri rampalı ve uçlara doğru incelen bir ağırlıkla karıştırılır; vadiler mevcut yüksekliğin %80'inin altına inmez.
Önceki v22 tek sıra ve v22b uzantısı bu betikle değiştirilir (girdi: v21).
Kullanım: python3 dinar_kusagi.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import dem

Image.MAX_IMAGE_PIXELS = None
PX = 2.46
PENCERE = (2400, 2720, 7790, 8260)
KUTU = (11.0, 24.0, 40.0, 47.5)
KAYNAK_Z = 8
ON_SUZ = 1.0
KIYI_ACI = 12.5                                   # bizim kıyının doğrultusu (D'dan güneye, derece; y aşağı)
SIGMA_BOYUNA, SIGMA_ENINE = 3.5, 0.6
DOKU_PAY = 0.35
SIGMA_BOYUNA_DOGU, DOKU_PAY_DOGU = 8.0, 0.1                                   # süzülmemiş ince dokudan karışan pay
CAPA = ((2588, 7940), (42.75, 17.95))     # hedef (y, x) ↔ kaynak (enlem, boylam): Dubrovnik kıyısı
DONME_DERECE = 23.5
OLCEK = 1.0
ESIK_M, CARPAN = 500.0, 2.2
TEPE_TAVAN = 3700.0
KIYI_RAMPA_PX = (4.0, 22.0)
KUZEY_PX = (45.0, 80.0)
X_BATI, BATI_GECIS = 7830, 70
X_DOGU, DOGU_GECIS = 8100, 70
BUKME_PX = 8.0
VADI_ALT = 0.97
TOHUM = 2026
ALINDI_ADIM = 0


def yonlu_suz(a, aci_derece, s_boy, s_en):
    """Yöne bağlı Gauss: kıyı doğrultusunda uzun, dik doğrultuda dar; sırt ile vadi kontrastı dik yönde korunur."""
    r = int(4 * s_boy); y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(float)
    c, sn = np.cos(np.radians(aci_derece)), np.sin(np.radians(aci_derece))
    u, v = x * c + y * sn, -x * sn + y * c
    k = np.exp(-0.5 * ((u / s_boy) ** 2 + (v / s_en) ** 2)); k /= k.sum()
    return ndimage.convolve(a, k, mode="nearest")


def yonlu_suz_alan(a, aci_alan, s_boy, s_en, adim=10.0):
    """Konuma göre değişen doğrultu: açı kutularında süzülmüş sürümler açı alanına göre ağırlıklı toplanır."""
    kut = np.arange(np.floor(aci_alan.min() / adim) * adim, np.ceil(aci_alan.max() / adim) * adim + adim, adim)
    out = np.zeros_like(a); ag = np.zeros_like(a)
    for k in kut:
        w = np.clip(1 - np.abs(aci_alan - k) / adim, 0, 1)
        if w.max() <= 0:
            continue
        out += w * yonlu_suz(a, k, s_boy, s_en); ag += w
    return out / np.maximum(ag, 1e-6)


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
    K.dolu = ndimage.gaussian_filter(K.dolu, ON_SUZ)
    (r_, c_), (la0, lo0) = CAPA
    C = np.cos(np.radians(la0))
    u = ((xs - c_) + 1j * (-(ys - r_))) * PX
    s = u * np.exp(-1j * np.radians(DONME_DERECE)) / OLCEK            # kaynak ofseti, km (doğu + 1j kuzey)
    kiyi_uz = ndimage.distance_transform_edt(kara)
    d_hedef = kiyi_uz * PX
    # kıyı hizalama: kaynak noktası, kaynağın kıyıdan uzaklığı bizim kıyıdan uzaklığımıza eşit olana dek kaynak kıyısının normali boyunca kayar
    km_px = 0.6115 * np.cos(np.radians(la0)) * 256.0 / 256.0
    dsrc = ndimage.gaussian_filter(ndimage.distance_transform_edt(K.deniz < 0.5) * km_px, 3.0)
    n = 2 ** K.z * 256
    def lonlat(s_):
        return lo0 + s_.real / (111.32 * C), la0 + s_.imag / 110.6
    def dd(s_):
        lo, la = lonlat(s_)
        x_, y_ = dem.merc(lo, la, K.z)
        return ndimage.map_coordinates(dsrc, [y_ - K.ty0 * 256, x_ - K.tx0 * 256], order=1, mode="nearest")
    for _ in range(ALINDI_ADIM):
        d0_ = dd(s); e = 6.0
        gx = (dd(s + e) - dd(s - e)) / (2 * e); gy = (dd(s + 1j * e) - dd(s - 1j * e)) / (2 * e)
        gn = np.maximum(np.hypot(gx, gy), 1e-3)
        adim = np.clip(d_hedef - d0_, -150.0, 150.0)
        adim = ndimage.gaussian_filter(adim, 12.0)
        ok = gn > 0.4
        s = s + np.where(ok, adim / gn * (gx + 1j * gy) / gn * 0.8, 0)
    zsrc = K.ornek(*lonlat(s))
    # yerel kıyı doğrultusu: kıyıya uzaklığın (yumuşatılmış) eş eğrisine teğet; ±45° ile sınırlı
    dl = ndimage.gaussian_filter(kiyi_uz, 14.0)
    gy_, gx_ = np.gradient(dl)
    aci = np.degrees(np.arctan2(gx_, -gy_))                      # teğet: (−gy, gx)... y aşağı koordinatta
    aci = np.where(aci > 90, aci - 180, np.where(aci < -90, aci + 180, aci))
    aci = np.clip(ndimage.gaussian_filter(aci, 10.0), KIYI_ACI - 45, KIYI_ACI + 45)
    q = np.clip((xx - 7975.0) / 30.0, 0, 1); q = q * q * (3 - 2 * q)       # doğu ucunda (kaynak sıraları kıyıdan sapıyor) daha uzun, daha az dokulu süzgeç
    f1 = yonlu_suz_alan(zsrc, aci, SIGMA_BOYUNA, SIGMA_ENINE)
    f2 = yonlu_suz_alan(zsrc, aci, SIGMA_BOYUNA_DOGU, SIGMA_ENINE)
    pay = DOKU_PAY * (1 - q) + DOKU_PAY_DOGU * q
    zsrc = (1 - pay) * ((1 - q) * f1 + q * f2) + pay * zsrc      # sıralar kıyıya paralel uzar, birbirinden ayrı kalır
    zsrc = np.where(zsrc > ESIK_M, ESIK_M + (zsrc - ESIK_M) * CARPAN, zsrc)

    t = lambda a: np.clip(a, 0, 1) ** 2 * (3 - 2 * np.clip(a, 0, 1))
    w = t((kiyi_uz - KIYI_RAMPA_PX[0]) / (KIYI_RAMPA_PX[1] - KIYI_RAMPA_PX[0]))
    w *= 1 - t((kiyi_uz - KUZEY_PX[0]) / (KUZEY_PX[1] - KUZEY_PX[0]))
    xb = X_BATI + 15.0 * bk[0]
    w *= t((xx - xb) / BATI_GECIS) * t((X_DOGU - xx) / DOGU_GECIS)
    w = ndimage.gaussian_filter(w, 3.0) * kara

    yeni = z0 + w * (zsrc - z0)
    yeni = np.where(kara, np.maximum(yeni, z0 * (VADI_ALT + (1 - VADI_ALT) * (1 - w))), z0)
    yeni = np.where(kara, np.minimum(np.maximum(yeni, 3.0), np.maximum(z0, TEPE_TAVAN)), z0)

    out = g.copy()
    degisti = kara & (np.abs(yeni - z0) > 0.5)
    out[y0:y1, x0:x1] = np.where(degisti, kodla(yeni).astype(np.int32), b)
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    rapor = {"kara_farki_px": int(((out > S) != (g > S)).sum()), "deniz_degisen_px": int(((g <= S) & (out != g)).sum()),
             "degisen_px": int(degisti.sum()), "tepe_maks_m": float(yeni.max()),
             "kaynak_deniz_payi": float((zsrc[w > 0.3] < 5).mean()),
             "x_tepe": {int(x): [round(float(z0[:, x - x0].max())), round(float(yeni[:, x - x0].max()))] for x in range(7800, 8260, 30)}}
    json.dump(rapor, open("notlar/dinar_kusagi_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(rapor, ensure_ascii=False))


main()
