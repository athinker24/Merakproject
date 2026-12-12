"""Sarı Sıradağları'nın doğusundaki ova ve plato (sahibin isteği, 12 Aralık: "çok yapmacık, oraya bir şey yapmayı dene").

Sorun (ölçüldü): bölge yaklaşık 350 × 1000 km boyunca 400 ile 500 m arasında düz bir tabaka; dağ eteğinde dik duvar, kıyıda hâlâ 400 m,
vadi ve ince doku yok. Çözüm: Büyük Ovalar'ın Kayalık Dağlar önü karşılığı (Kolorado, Nebraska, Güney Dakota; dağlar batıda, ova doğuya
alçalır; bizim dağ duvarı da batıda). Kaynağın yalnız ince dokusu (yüksek geçiren süzgeç: vadiler, mesalar, tepecikler) alınır, tabanı
sahibin kendi arazisinin yumuşatılmışı belirler ama kıyıya doğru alçaltılır (ova gerçekten alçak olsun). Etki alanı: düz kesimler
(yerel eğim küçük, 900 m altı), dağ duvarı hariç (yarımadanın kökündeki düz kısım dahil, Apenin dokulu engebeli kısım eğimle dışarıda kalır).
Kullanım: python3 plato_dokusu.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import benzer as B
import dem
from gercek_merak import kayit

Image.MAX_IMAGE_PIXELS = None
PX = 2.46
PENCERE = (3300, 3900, 7560, 8040)
# Sarı Sıradağları = Zagros karşılığı; ön ova Mezopotamya (Dicle, Fırat, Cezire; Zagros batıda kalsın diye doğu batı aynalı), doğu ucu İç Anadolu
# (Konya ovası, Kapadokya; aynasız). Sahibin isteği: "ön ovayı Mezopotamya + doğu ucunda Anadolu tarzı dene".
KUTU_M = (38.0, 49.0, 30.0, 38.0); CAPA_M = ((3600, 7800), (34.0, 43.5)); OLCEK_M = 2.0
KUTU_A = (30.0, 38.5, 36.5, 40.8); CAPA_A = ((3600, 7900), (38.4, 33.5)); OLCEK_A = 2.0
CAPA_N = ((3440, 7780), (39.5, 32.0))   # kuzey uç: kaynak kutusunun içinde kalsın (üst kenar 40,8°K aşılınca dolgu düz kalıyordu)
ANADOLU_X = (7835.0, 60.0)       # sütun, geçiş yarı genişliği: bunun doğusu Anadolu dokusu
KUTU = KUTU_M; CAPA = CAPA_M; OLCEK = OLCEK_M
ELIPS = (3655, 7830, 95.0, 105.0)   # merkez satır, sütun, yarı eksenler (satır, sütun)
TAB_CEVRE_PAY = 0.2           # taban: çevrenin ortancasına çekilir, yalnız bu payı kadar fazlası kalır
TABAN_SIGMA = 25.0            # px: sahibin arazisinin yumuşatılmışı (yaklaşık 60 km)
DOKU_SIGMA = 18.0             # px: kaynaktan alınan ince dokunun alt sınırı (daha geniş dalga taban sayılır)
KAYNAK_Z = 9                  # gerçek yüksek çözünürlüklü kaynak (AWS Terrain Tiles z9)
ON_SUZ_PX = 2.0
HP_TAVAN = 150.0               # m: ince doku yumuşak tavanı (sivri uç ve çizgiler yapay duruyordu)
GENLIK = 0.8
GENLIK_M = 1.6               # Mezopotamya çok düz; ince doku biraz büyütülür (yoksa yine tabaka)
TAVAN_M = 420.0              # taban yumuşak tavanı: ova/plato çok yüksek durmasın (400 m sürekli düzlük yapmacıktı)
KIYI_KM = 450.0               # kıyıdan bu uzaklıkta tam yükseklik
KIYI_ORAN = 0.45              # kıyıda tabanın payı
EGIM_ESIK = 22.0              # m/px: bunun üstündeki bölge dağ duvarı sayılır
YUKSEK_ESIK = 900.0


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]; kara = b > S; z = coz(b).astype(np.float64)
    lab, adlar = B.parca_etiket(2914, 3808)
    ileri, geri = kayit(H, W)
    Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32); my, mx = geri(Y, X)
    zon7 = ndimage.map_coordinates(lab.astype(np.float32), [my, mx], order=0) == adlar.index("7") + 1
    del Y, X, my, mx
    zk = np.where(kara, z, 0.0)
    zlp = ndimage.gaussian_filter(zk, TABAN_SIGMA) / np.maximum(ndimage.gaussian_filter(kara.astype(float), TABAN_SIGMA), 1e-3)
    gy, gx = np.gradient(ndimage.gaussian_filter(zk, 3.0))
    egim = ndimage.gaussian_filter(np.hypot(gy, gx), 6.0)
    duz = (egim < EGIM_ESIK) & (zlp < YUKSEK_ESIK) & kara
    duz = ndimage.binary_opening(duz, iterations=4)
    # yalnız Sarı'nın doğusundaki büyük düzlük bileşeni
    # yalnız yüksekte kalan düz plato: yumuşatılmış yükseklik çevre ortancasını aşan, eğimi küçük kesim (sahibin işareti kabaca; genel plato)
    yy_, xx_ = np.mgrid[0:b.shape[0], 0:b.shape[1]].astype(np.float64)
    zlp2 = ndimage.gaussian_filter(zk, 10.0) / np.maximum(ndimage.gaussian_filter(kara.astype(float), 10.0), 1e-3)
    CEVRE_M = float(np.median(z[kara & (egim < EGIM_ESIK) & (zlp2 < 450) & (zlp2 > 250)]))
    w = np.clip((zlp2 - (CEVRE_M + 60.0)) / 120.0, 0, 1) * np.clip((EGIM_ESIK - egim) / 6.0, 0, 1)
    w = ndimage.gaussian_filter(w, 20.0)
    xg = xx_ + x0
    w *= np.clip((7945 - xg) / 25.0, 0, 1) * np.clip((xg - 7700) / 40.0, 0, 1)      # doğuda yarımadanın Apenin dokulu kısmı, batıda dağ duvarı
    w = np.clip(w * 1.3, 0, 1); w = w * w * (3 - 2 * w)
    w *= kara
    rng = np.random.default_rng(51)
    bk = [ndimage.gaussian_filter(rng.standard_normal(b.shape), 25.0) for _ in range(2)]
    bk = [v / v.std() for v in bk]
    xs = xx_ + x0 + 8.0 * bk[1]; ys = yy_ + y0 + 8.0 * bk[0]

    def doku(kutu, capa, olcek, ayna):
        K = dem.Kaynak(*kutu, z=KAYNAK_Z).doldur(kutu=kutu)
        K.dolu = ndimage.gaussian_filter(K.dolu, ON_SUZ_PX)       # z9 (≈300 m) → hedef piksel (≈1,2 km kaynak) alan ortalaması; çözünürlük kaybı olmadan örtüşme yok
        (r_, c_), (la0, lo0) = capa; C = np.cos(np.radians(la0))
        dx = (xs - c_) * (-1.0 if ayna else 1.0)
        zz = (dx * PX - 1j * (ys - r_) * PX) / olcek
        zs = K.ornek(lo0 + zz.real / (111.32 * C), la0 + zz.imag / 110.6)
        hp = zs - ndimage.gaussian_filter(zs, DOKU_SIGMA)
        return ndimage.gaussian_filter(HP_TAVAN * np.tanh(hp / HP_TAVAN), 0.5)
    hp_m = doku(KUTU_M, CAPA_M, OLCEK_M, True)
    hp_a = doku(KUTU_A, CAPA_A, OLCEK_A, False)
    hp_n = doku(KUTU_A, CAPA_N, OLCEK_A, False)
    wa = np.clip((xs - ANADOLU_X[0]) / (2 * ANADOLU_X[1]) + 0.5, 0, 1); wa = wa * wa * (3 - 2 * wa)
    wy = np.clip((3560.0 - ys) / 90.0, 0, 1); wy = wy * wy * (3 - 2 * wy)      # kuzey uç da Anadolu dokulu (çok yumuşak duruyordu)
    wa = np.maximum(wa, wy)
    hp_a = (1 - wy) * hp_a + wy * hp_n
    hp = (1 - wa) * hp_m * GENLIK_M + wa * hp_a * GENLIK
    dk = ndimage.distance_transform_edt(kara) * PX
    f = KIYI_ORAN + (1 - KIYI_ORAN) * np.clip(dk / KIYI_KM, 0, 1) ** 0.8
    taban = zlp * f
    wy_t = np.clip((3560.0 - (yy_ + y0)) / 90.0, 0, 1)
    pay = TAB_CEVRE_PAY * (1 - 0.5 * wy_t)
    taban = np.where(taban > CEVRE_M, CEVRE_M + pay * (taban - CEVRE_M), taban)
    fazla = np.clip((zlp - CEVRE_M) / 250.0, 0, 1.2) * 0.0                      # çevreden yüksek kalan kesimde doku büyür (eteğe doğru yarılmış)
    yeni = np.maximum(taban + GENLIK * hp * np.clip(0.35 + taban / 300.0, 0.35, 1.0) * (1 + 1.0 * fazla), 3.0)
    zf = np.where(kara, w * yeni + (1 - w) * z, z)
    zf = np.where(kara, np.maximum(zf, 2.0), z)
    out = G.copy(); out[y0:y1, x0:x1] = np.where(kara, kodla(zf).astype(np.int32), b)
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    m = w > 0.5
    r = {"duzluk_piksel": int(m.sum()), "once_p10_50_90_99": [round(float(v)) for v in np.percentile(z[m], [10, 50, 90, 99])],
         "sonra_p10_50_90_99": [round(float(v)) for v in np.percentile(zf[m], [10, 50, 90, 99])],
         "once_yerel_kabartma_p50_m": round(float(np.median(np.abs(z - ndimage.gaussian_filter(z, 4))[m])), 1),
         "sonra_yerel_kabartma_p50_m": round(float(np.median(np.abs(zf - ndimage.gaussian_filter(zf, 4))[m])), 1),
         "cevre_ortanca_m": round(CEVRE_M), "kaynak": "Mezopotamya (ayna) ve İç Anadolu (doğu uç)", "olcek": OLCEK_M}
    json.dump(r, open("notlar/plato_dokusu_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
