"""Orta ada (6) ve çevresindeki adacıkların yüksekliği sıfırdan: Yunanistan karşılığı (sahibin isteği, 12 Aralık: "adanın dokusu
çevresindeki adacıklarla birlikte sıfırdan oluşsun", "büyük ana adanın kendisi için Yunanistan örneği güzel olurdu").

Kıyı (maske) değişmez; yalnız kara yüksekliği yeniden kurulur. Üç bölge, hepsi ortak ölçekte (kaynak km başına 1,93 hedef km),
yalnız benzerlik dönüşümüyle; ince levha bükmesi denendi, noktalar tek ölçeğe sığmadığı için katlanıp girdap yaptı, kullanılmadı.
  güneybatı lob, boğaz, Argolis kolu: Mora (Kyllini, Methoni, Tainaro lobun batı, köşe ve güney uçlarına oturur; artık 2 ile 4 km)
  orta ve kuzey gövde: Teselya, Pindos, Agrafa (dönmesiz)
  doğu: Eğriboz, Boeotia, Attika, Othrys (43° döndürülmüş; Eğriboz doğu kol boyunca, Kafireas kolun güney ucunda)
Bölgeler kutularla, gürültüyle kıvrılan 80 piksellik geçişlerle birleşir. Kaynaktaki deniz kaynak sınıfının ayna dolgusuyla dolar
(pay raporlanır). Tüm alan yaklaşık 15 km gürültüyle bükülür (kopya olmasın). Kıyıdan içeri 25 ile 55 km gürültülü genişlikte rampa; kıyıda yüksekliğin %6'sı kalır (12 Aralık, sahip: "hâlâ bıçakla
kesilmiş gibi": önceki 30 km ve %30 taban dağları kıyıda kesiyordu).
Kullanım: python3 yunan_ada.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import dem

Image.MAX_IMAGE_PIXELS = None
PX = 2.46
PENCERE = (2700, 3200, 7280, 7920)
KUTU = (19.3, 25.6, 35.7, 41.2)                   # boylam0, boylam1, enlem0, enlem1
# bölgeler: yalnız benzerlik dönüşümü (bükme yok; bükme denemesi katlanıp girdap yaptı). "noktalar" verilirse dönme ve
# ölçek onlardan en küçük karelerle; yoksa "capa" (hedef satır, sütun ↔ kaynak enlem, boylam), "olcek" ve "donme" (saat yönünde °).
# Ağırlık: kutu (satır0, satır1, sütun0, sütun1), kenarlarda gürültüyle kıvrılan 80 piksellik geçiş; ağırlıklar normalleşir.
BOLGELER = [
    {"ad": "güneybatı: Mora", "kutu": (2935, None, None, 7590), "noktalar": [
        ((2971, 7370), (37.901, 21.105)),   # Kyllini ↔ güneybatı lobun batı ucu
        ((3077, 7394), (36.739, 21.698)),   # Methoni ↔ güneybatı köşe
        ((3112, 7448), (36.395, 22.478)),   # Tainaro ↔ güney kol ucu
    ]},
    {"ad": "orta ve kuzey gövde: Teselya, Pindos, Agrafa", "kutu": (None, 2965, None, 7700),
     "capa": ((2860, 7590), (39.350, 21.950)), "olcek": 1.93, "donme": 0.0},
    {"ad": "doğu: Eğriboz, Boeotia, Attika, Othrys", "kutu": (None, None, 7650, None),
     "capa": ((3107, 7828), (38.170, 24.600)), "olcek": 1.93, "donme": 43.0},   # Eğriboz ekseni doğu kol boyunca
]
SINIR_BUKME_PX = 20.0
CARPAN = 0.9                                      # Olimpos 2917 m → yaklaşık 2600 m
KIYI_RAMPA_KM = (25.0, 55.0)                     # kıyıdan içeri yumuşak rampa genişliği (gürültüyle bu aralıkta)
KUCUK_ADA_KM = 25.0                              # iç genişliği (kıyıya en uzak nokta) bundan küçük parçalar ada sayılır
ADA_TEPE = (40.0, 45.0, 750.0)                   # ada tepe hedefi: 40 m + 45 m/km iç genişlik, en çok 750 m (Kitira 506, Andikitira 378)
YEREL_RAMPA = 0.9                                # rampa genişliği en çok yerel iç genişliğin bu katı
YEREL_PENCERE_PX = 13                            # yerel iç genişliğin ölçüldüğü pencere (yaklaşık 32 km)
KIYI_TABAN = 0.06                                # kıyıdaki pikselde kalan yükseklik payı (önceki 0,3 dağları bıçakla kesiyordu)
BUKME_PX = 6.0


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]
    kara = b > S
    L, n = ndimage.label(kara)
    kenar = np.unique(np.concatenate([L[0], L[-1], L[:, 0], L[:, -1]]))
    hedef = kara & ~np.isin(L, kenar)                                    # ada ve adacıklar; kenara değen kıtalar değil
    ii, jj = np.nonzero(hedef)
    rng = np.random.default_rng(21)
    bk = [ndimage.gaussian_filter(rng.standard_normal(b.shape), 25.0) for _ in range(3)]
    bk = [v / v.std() for v in bk]
    K = dem.Kaynak(*KUTU, z=7).doldur(kutu=KUTU)
    xy = np.stack([jj + x0 + BUKME_PX * bk[1][ii, jj], ii + y0 + BUKME_PX * bk[0][ii, jj]], 1).astype(float)
    xs = jj + x0 + SINIR_BUKME_PX * bk[2][ii, jj]
    ys = ii + y0 + SINIR_BUKME_PX * bk[0][ii, jj]
    toplam = np.zeros(len(ii)); wtop = np.zeros(len(ii)); dzt = np.zeros(len(ii)); rap = []
    for k, B in enumerate(BOLGELER):
        if "noktalar" in B:
            NOK = B["noktalar"]
            la0 = np.mean([q[0] for _, q in NOK]); lo0 = np.mean([q[1] for _, q in NOK]); C = np.cos(np.radians(la0))
            T = np.array([(c, r) for (r, c), _ in NOK], float); tm = T.mean(0)
            Sk = np.array([((lo - lo0) * 111.32 * C, (la - la0) * 110.6) for _, (la, lo) in NOK])
            zt = (T[:, 0] - tm[0]) * PX - 1j * (T[:, 1] - tm[1]) * PX
            a = (np.conj(zt) @ (Sk[:, 0] + 1j * Sk[:, 1])) / (np.conj(zt) @ zt)
        else:
            (r_, c_), (la0, lo0) = B["capa"]; C = np.cos(np.radians(la0)); tm = np.array([c_, r_], float)
            a = np.exp(1j * np.radians(B["donme"])) / B["olcek"]           # hedef → kaynak: saat yönünde dönmeyi geri al
            T = tm[None, :]; NOK = [((r_, c_), (la0, lo0))]
        def benz(q, a=a, tm=tm, lo0=lo0, la0=la0, C=C):
            z = ((q[:, 0] - tm[0]) * PX - 1j * (q[:, 1] - tm[1]) * PX) * a
            return np.stack([lo0 + z.real / (111.32 * C), la0 + z.imag / 110.6], 1)
        kay = np.array([(lo, la) for _, (la, lo) in NOK])
        r0, r1, c0, c1 = B["kutu"]
        w = np.full(len(ii), 1e-4)
        w1 = np.ones(len(ii))
        if c1 is not None: w1 *= np.clip((c1 + 40 - xs) / 80, 0, 1)
        if c0 is not None: w1 *= np.clip((xs - c0 + 40) / 80, 0, 1)
        if r1 is not None: w1 *= np.clip((r1 + 40 - ys) / 80, 0, 1)
        if r0 is not None: w1 *= np.clip((ys - r0 + 40) / 80, 0, 1)
        w = w + w1
        s_ = w > 1e-3
        ll = benz(xy[s_])
        toplam[s_] += w[s_] * K.ornek(ll[:, 0], ll[:, 1]); wtop[s_] += w[s_]
        dzt[s_] += w[s_] * K.deniz_ornek(ll[:, 0], ll[:, 1])
        artik = np.hypot(*(benz(T) - kay).T)
        rap.append({"ad": B["ad"], "olcek": round(float(1 / abs(a)), 2), "donme_derece": round(float(-np.degrees(np.angle(a))), 1),
                    "benzerlik_artigi_km": [round(float(v * 111), 0) for v in artik]})
    h = toplam / np.maximum(wtop, 1e-6) * CARPAN
    dz = dzt / np.maximum(wtop, 1e-6)
    z = np.zeros(b.shape); z[ii, jj] = h
    # kıyıya rampa (yalnız karada)
    dk = ndimage.distance_transform_edt(kara) * PX
    gr = ndimage.gaussian_filter(rng.standard_normal(b.shape), 15.0); gr = (gr - gr.min()) / (gr.max() - gr.min())
    R = KIYI_RAMPA_KM[0] + (KIYI_RAMPA_KM[1] - KIYI_RAMPA_KM[0]) * gr
    # küçük adalarda rampa adanın kendi genişliğine göre daralır ve tepe Ege adası boyuna getirilir; yoksa ada düz kalır
    # dar yarımadalarda da rampa yerel genişliğe göre daralır (yoksa dar dil baştan sona kıyı rampasında kalır, düz görünür)
    R = np.minimum(R, np.maximum(4.0, YEREL_RAMPA * ndimage.maximum_filter(dk, size=YEREL_PENCERE_PX)))
    Lc, nc = ndimage.label(hedef)
    ic = ndimage.maximum(dk, Lc, np.arange(1, nc + 1))
    for c in range(1, nc + 1):
        if ic[c - 1] >= KUCUK_ADA_KM: continue
        m = Lc == c
        if m.sum() < 20: continue                      # birkaç piksellik adacık tek piksellik tepe olmasın
        R[m] = np.minimum(R[m], max(4.0, 0.9 * ic[c - 1]))
        hedef_tepe = min(ADA_TEPE[0] + ADA_TEPE[1] * ic[c - 1], ADA_TEPE[2])
        t = np.percentile(z[m], 95)
        if t < hedef_tepe:   # alçak kaynak: tabanı koru, kabartıyı büyüt
            z[m] = z[m].min() + (z[m] - z[m].min()) * (hedef_tepe - z[m].min()) / max(t - z[m].min(), 20.0)
    u = np.clip(dk / R, 0, 1)
    z = np.where(hedef, np.maximum(z * (KIYI_TABAN + (1 - KIYI_TABAN) * u * u * (3 - 2 * u)), 2.0), 0.0)
    out = G.copy()
    out[y0:y1, x0:x1] = np.where(hedef, kodla(z).astype(np.int32), b)
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    Lh, nh = ndimage.label(hedef)
    r = {"bolgeler": rap, "kaynakta_deniz_payi": round(float((dz > 0.5).mean()), 3),
         "parca_sayisi": int(nh), "kara_piksel": int(hedef.sum()),
         "yukseklik_yuzdelik_10_50_90_99": [round(float(v)) for v in np.percentile(z[hedef], [10, 50, 90, 99])],
         "en_yuksek_m": round(float(z[hedef].max()))}
    json.dump(r, open("notlar/yunan_ada_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
