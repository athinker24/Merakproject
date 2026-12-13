"""Uzun Yarımada (7) ile Sarı Ön Havzası arasındaki eski çarpışma sırası (13 Aralık, sahip: "bu yarımadanın eski bir zamanda karaya çarpması sonucu
oluşan ve aşınmış ... platonun doğu ucunda kuzey güney şeklinde, yarımada ile Sarı ön ovasının arasında bir dağ sırası dokusu").
Karşılık: Urallar (eski çarpışma kuşağı, kuzey güney, aşınmış uzun sırtlar, doruk 1000 ile 1600 m, genişlik 100 ile 150 km) ya da Appalaşlar
(Valley and Ridge + Blue Ridge, 300 My'lık, paralel sırtlar; kuzey güneye döndürülür). Seçenek DOKU ile verilir.
Eksen, 7'nin batı kenarını izler (parça etiketinden); sıra eksenin biraz batısında, iki yana gürültülü genişlikle söner, uçlara doğru incelir.
Yükselti toplamsaldır: kaynak rölyefi (yerel taban çıkarılmış) mevcut arazinin üstüne eklenir; kıyı ve deniz değişmez.
Kullanım: python3 eski_sira.py GIRDI_16k.png CIKTI_16k.png [ural|apalas]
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
PENCERE = (3380, 3860, 7560, 8060)
DOKULAR = {
    "ural": dict(kutu=(52.0, 64.0, 50.5, 60.0), capa=((3615, 7840), (54.0, 58.5)), lat_ust=56.0, span=4.0, donme=0.0, taban=300.0, ayna=False),
    "apalas": dict(kutu=(-88.0, -74.0, 33.5, 41.5), capa=((3615, 7840), (36.4, -82.2)), lat_ust=38.5, span=3.5, donme=0.0, taban=450.0, ayna=False),
}
OLCEK = 1.0
RAF_M = 260.0
SIGMA_BOYUNA, SIGMA_ENINE, DOKU_PAY = 7.0, 1.2, 0.15
HEDEF_ROLYEF = 120.0             # sıra bandında ortalama eklenen rölyef (m); boyunca eşit genlik
KAYNAK_Z = 8
ON_SUZ = 1.5
CARPAN = 1.8
EKSEN_OFSET_PX = 22.0
PLATO_ESIK = 700.0
KENAR_TAVAN = 7835.0              # kuzeyde yarımadanın tepeleri eşiği aşıyor; eksen platonun kuzeydoğu köşesinden öteye gitmez
EKSEN_X = 7810.0                 # sıra ekseni (sütun): Sarı Ön Havzası ile yarımada arasında            # sıra, 7'nin batı kenarından bu kadar batıda ortalanır
GENISLIK_PX = (48.0, 58.0)       # enine Gauss σ aralığı (gürültülü): 120 ile 143 km
UC_KUZEY, UC_GUNEY = 3440, 3770  # sıranın uçları (y), 40 px'te incelir
UC_GECIS = 70.0
TOHUM = 99


def yonlu_suz(a, aci_derece, s_boy, s_en):
    r = int(4 * s_boy); y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(float)
    c, sn = np.cos(np.radians(aci_derece)), np.sin(np.radians(aci_derece))
    u, v = x * c + y * sn, -x * sn + y * c
    k = np.exp(-0.5 * ((u / s_boy) ** 2 + (v / s_en) ** 2)); k /= k.sum()
    return ndimage.convolve(a, k, mode="nearest")


def main():
    ad = sys.argv[3] if len(sys.argv) > 3 else "ural"
    D = DOKULAR[ad]
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]; kara = b > S; z = coz(b).astype(np.float64)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
    lab, adlar = B.parca_etiket(2914, 3808)
    ileri, geri = kayit(H, W)
    my, mx = geri(yy.astype(np.float32), xx.astype(np.float32))
    p7 = ndimage.map_coordinates(lab.astype(np.float32), [my, mx], order=0) == adlar.index("7") + 1
    rng = np.random.default_rng(TOHUM)
    # 7'nin batı kenarı: her satırda p7'nin en batıdaki sütunu (kuzey-güney boyunca yumuşatılmış)
    satir = np.arange(y0, y1)
    bati = np.array([xx[i][p7[i]].min() if p7[i].any() else np.nan for i in range(len(satir))])
    ok = ~np.isnan(bati)
    bati = np.interp(satir, satir[ok], bati[ok])
    bati = ndimage.gaussian_filter1d(bati, 40.0, mode="nearest")
    n1 = lambda n, s: (lambda v: v / (v.std() + 1e-9))(ndimage.gaussian_filter1d(rng.standard_normal(n), s, mode="nearest"))
    # eksen: platonun dış (doğu) kenarı. Yumuşatılmış yükseklik eşiği (plato ~900 m, yarımada tabanı ~400 m) her satırda en doğudaki plato sütununu verir
    zk = np.where(kara, z, 0.0)
    zl = ndimage.gaussian_filter(zk, 12.0) / np.maximum(ndimage.gaussian_filter(kara.astype(float), 12.0), 1e-3)
    kenar = np.array([xx[i][(zl[i] > PLATO_ESIK) & (xx[i] > 7700) & (xx[i] < 8000) & (yy[i] > 3400)].max() if ((zl[i] > PLATO_ESIK) & (xx[i] > 7700) & (xx[i] < 8000) & (yy[i] > 3400)).any() else np.nan for i in range(len(satir))])
    okk = ~np.isnan(kenar)
    kenar = np.interp(satir, satir[okk], kenar[okk])
    kenar = ndimage.gaussian_filter1d(np.minimum(kenar, KENAR_TAVAN), 14.0, mode="nearest")
    eks = kenar - EKSEN_OFSET_PX + 6.0 * n1(len(satir), 40.0)
    gen = GENISLIK_PX[0] + (GENISLIK_PX[1] - GENISLIK_PX[0]) * (0.5 + 0.5 * np.tanh(n1(len(satir), 25.0)))
    u = xx - eks[:, None]
    enine = np.exp(-0.5 * (u / (gen[:, None] * np.where(u < 0, 0.75, 1.15))) ** 2)     # batı yamaç daha dar: yarımada doğudan batıya bastırdı
    t = lambda a: np.clip(a, 0, 1) ** 2 * (3 - 2 * np.clip(a, 0, 1))
    boyuna = t((yy - UC_KUZEY) / UC_GECIS) * t((UC_GUNEY - yy) / UC_GECIS)
    w = enine * boyuna * kara
    # kaynak: eksen boyunca kuzey-güney; bükme (kopya olmasın)
    bk = [ndimage.gaussian_filter(rng.standard_normal(b.shape), 25.0) for _ in range(2)]
    bk = [v / v.std() for v in bk]
    xs, ys = xx + 8.0 * bk[1], yy + 8.0 * bk[0]
    K = dem.Kaynak(*D["kutu"], z=KAYNAK_Z).doldur(kutu=D["kutu"])
    K.dolu = ndimage.gaussian_filter(K.dolu, ON_SUZ)
    (r_, c_), (la0, lo0) = D["capa"]; C = np.cos(np.radians(la0))
    # kaynağı "düzleştir": kuzey güney boyunca yansıtılan (üçgen dalga) enlem penceresi; her satırda kaynağın ana sırt çizgisi (en yüksek yumuşatılmış sırt)
    # bizim eksene oturtulur; böylece uzun, kuzey güney, kesintisiz bir sıra elde edilir
    LAT_UST, SPAN = D["lat_ust"], D["span"]
    def lat_of(yrow):
        d = (yrow - UC_KUZEY) * PX / 110.6
        m = np.mod(d, 2 * SPAN)
        return LAT_UST - np.where(m < SPAN, m, 2 * SPAN - m)
    kk = np.arange(-110, 111, 1.0)
    satir_lat = lat_of(satir.astype(float) + 0.0)
    kstar = np.zeros(len(satir))
    for i, la in enumerate(satir_lat):
        prof = K.ornek(lo0 + kk * PX / (111.32 * np.cos(np.radians(la))), np.full_like(kk, la))
        prof = ndimage.gaussian_filter1d(prof, 5.0)
        prof = prof - 0.02 * np.abs(kk) * 3.0                        # ekseni tercih et (uzak komşu sıraya atlamasın)
        kstar[i] = kk[prof.argmax()]
    kstar = ndimage.gaussian_filter1d(kstar, 18.0, mode="nearest")
    ri = np.clip((ys - y0).astype(int), 0, len(satir) - 1)
    lat_p = lat_of(ys)
    k_p = (xs - eks[ri]) + kstar[ri]
    zs = K.ornek(lo0 + k_p * PX / (111.32 * np.cos(np.radians(lat_p))), lat_p)
    rol = np.maximum(zs - D["taban"], 0.0)
    # kuzey güney uzanım: kuzey güney doğrultusunda uzun yönlü süzgeç (sıralar ayrı ve paralel kalır), sonra boyunca eşit genlik
    rol = yonlu_suz(rol, 90.0, SIGMA_BOYUNA, SIGMA_ENINE) * (1 - DOKU_PAY) + DOKU_PAY * rol
    ort = (w * rol).sum(1) / np.maximum(w.sum(1), 1e-6)
    ort = ndimage.gaussian_filter1d(ort, 35.0, mode="nearest")
    rol = rol * np.clip(HEDEF_ROLYEF / np.maximum(ort, 50.0), 0.4, 3.0)[:, None]
    U = w * RAF_M * np.tanh(rol / RAF_M)                           # eski, aşınmış sıra: plato üstünde en çok RAF_M kadar yükselir
    yeni = np.where(kara, np.minimum(z + U, np.maximum(z, 5400.0)), z)
    out = G.copy()
    degisti = kara & (yeni > z + 0.5)
    out[y0:y1, x0:x1] = np.where(degisti, kodla(yeni).astype(np.int32), b)
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    ww = w > 0.3
    r = {"doku": ad, "kara_farki_px": int(((out > S) != (G > S)).sum()), "deniz_degisen_px": int(((G <= S) & (out != G)).sum()),
         "degisen_px": int(degisti.sum()), "sira_alani_px": int(ww.sum()),
         "once_ort_p95_maks": [round(float(z[ww].mean())), round(float(np.percentile(z[ww], 95))), round(float(z[ww].max()))],
         "sonra_ort_p95_maks": [round(float(yeni[ww].mean())), round(float(np.percentile(yeni[ww], 95))), round(float(yeni[ww].max()))],
         "kaynak_deniz_payi": float((zs[ww] < 5).mean())}
    json.dump(r, open(f"notlar/eski_sira_{ad}_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False))


main()
