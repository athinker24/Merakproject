"""Uzun Yarımada (parça 7) ve ucundaki ada: Apenin dokusu ve ada ile yarımada arasında boğaz (sahibin isteği, 12 Aralık:
"yarımadaya Apenin dokusunu koy önceki gibi, ucundaki adayla birlikte; o adayı eksenini değiştirerek oraya bir boğaz yapalım").

1. Ada: yarımadanın doğu ucundaki ada (16k'da yaklaşık 2000 piksel) kendi ağırlık merkezi çevresinde ADA_DONME derece döndürülür,
   ardından yarımada ve diğer karadan en az BOGAZ_PX piksel (yaklaşık 2,46 km) uzakta kalır; boğaz böylece açılır. Kalan kıyı gürültüyle
   kıvrılır. Denize dönen piksel en yakın deniz pikselinin derinliğini alır.
2. Yükseklik: yarımada İtalya'dan (Ligurya Apenini'nden Kalabriya'ya; iki noktalı benzerlik dönüşümü), ada Sicilya'nın kuzeydoğusundan
   (Peloritani, Mesina boğazı karşılığı) kurulur. AWS Terrain Tiles z7; kaynaktaki deniz aynalanmış karayla dolar (pay raporlanır).
   Yarımadanın kıtaya (parça 5) bağlandığı kenarda KOK_PX piksel genişliğinde geçişle eski arazi korunur; yalnız parça 7 değişir.
   Tüm alan yaklaşık 15 km gürültüyle bükülür. Kıyıdan içeri 25 ile 55 km gürültülü rampa (kıyıda yüksekliğin %6'sı kalır).
Kullanım: python3 apenin_yarimada.py GIRDI_16k.png CIKTI_16k.png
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
PENCERE = (3380, 3800, 7780, 8340)                # y0, y1, x0, x1 (16k)
ADA_KUTU_X0 = 8200                               # ada: pencerede bu sütundan sonra başlayan ve yarımadaya bağlı olmayan kara bileşeni
ADA_DONME = 28.0                                 # derece, saat yönünün tersi (ekranda)
BOGAZ_PX = 7                                     # ada ile diğer kara arasındaki en az uzaklık (≈ 17 km)
KUTU = (8.5, 19.5, 35.5, 45.5)                   # boylam0, boylam1, enlem0, enlem1
# yarımada: iki bölge, benzerlik dönüşümü (capa: hedef (satır, sütun) ↔ kaynak (enlem, boylam); donme: saat yönünde derece; olcek: hedef km / kaynak km)
BOLGELER = [
    {"ad": "kök ve gövde: Abruzzo, Molise, Kampanya Apenini", "kolon": (None, 8050), "capa": ((3580, 7890), (41.5, 14.0)),
     "olcek": 2.3, "donme": -44.0},
    {"ad": "kuyruk: Kalabriya, Pollino, Sila", "kolon": (8000, None), "capa": ((3693, 8225), (38.05, 15.65)),
     "olcek": 2.1, "donme": -88.0},
]
ADA_KAYNAK_DONME = -60.0
ADA = {"capa": None, "kaynak": (38.00, 14.30)}   # ada ağırlık merkezi ↔ Sicilya kuzeydoğusu; dönme ve ölçek yarımadadan
KOK_PX = 120.0
ESKI_PAY = 0.15                                  # eski (sahibin) arazinin iç kesimdeki payı: ortamla uyum
DENIZ_ESKI = 0.6                                # kaynakta deniz olan yerde eski araziye dönüş payı
SUZ_PX = 0.0
CARPAN = 0.95
BUKME_PX = 6.0
KIYI_RAMPA_KM = (25.0, 55.0)
YEREL_RAMPA = 0.9
YEREL_PENCERE_PX = 13
KIYI_TABAN = 0.06


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1].copy(); kara = b > S
    # parça 7 bölgesi (maske etiketi 16k'ya taşınmış)
    lab, adlar = B.parca_etiket(2914, 3808)
    ileri, geri = kayit(H, W)
    Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32); my, mx = geri(Y, X)
    l16 = ndimage.map_coordinates(lab.astype(np.float32), [my, mx], order=0)
    zon7 = (l16 == adlar.index("7") + 1)
    zon7 = ndimage.binary_dilation(zon7, iterations=2)
    # ada bileşeni
    L, n = ndimage.label(kara)
    ada = np.zeros_like(kara)
    for i in range(1, n + 1):
        ys, xs = np.nonzero(L == i)
        if xs.min() + x0 >= ADA_KUTU_X0 and len(ys) < 5000:
            ada |= (L == i)
    assert ada.sum() > 500, "ada bulunamadı"
    cy, cx = ndimage.center_of_mass(ada)
    # --- 1. ada döndürme ve boğaz
    th = np.radians(ADA_DONME)
    yy, xx = np.mgrid[0:b.shape[0], 0:b.shape[1]].astype(np.float64)
    c, s_ = np.cos(th), np.sin(th)
    # ekranda saat yönünün tersi: hedef pikselden kaynağa saat yönünde geri dönüş
    sy = cy + (yy - cy) * c + (xx - cx) * s_
    sx = cx + (xx - cx) * c - (yy - cy) * s_
    yeni_ada = ndimage.map_coordinates(ndimage.gaussian_filter(ada.astype(np.float32), 0.8), [sy, sx], order=1) > 0.5
    diger = kara & ~ada
    d = ndimage.distance_transform_edt(~diger)
    rng = np.random.default_rng(31)
    gur = ndimage.gaussian_filter(rng.standard_normal(b.shape), 6.0); gur /= gur.std()
    yeni_ada &= d >= (BOGAZ_PX + 1.5 * gur)
    # küçük kopuk parçalar silinsin
    Ln, nn = ndimage.label(yeni_ada)
    if nn > 1:
        sz = np.bincount(Ln.ravel())[1:]; yeni_ada = Ln == (1 + int(np.argmax(sz)))
    kaldir = ada & ~yeni_ada
    _, (qi, qj) = ndimage.distance_transform_edt(kara & ~ada | ~kara, return_indices=True)
    deniz_ = ~(kara & ~ada) & ~yeni_ada      # deniz olacak yerler
    b2 = b.copy()
    # denize dönen: en yakın deniz pikselinin değeri
    sea_src = ~kara
    _, (si, sj) = ndimage.distance_transform_edt(sea_src, return_indices=True)
    b2 = np.where(kaldir, b[si, sj], b2)
    yeni_kara = yeni_ada & ~kara
    kara2 = (b2 > S) | yeni_ada
    # --- 2. yükseklik
    hedef_p = kara2 & zon7 & ~yeni_ada                           # yarımada
    # yarımada bileşeni dışındaki parça 7 karası (kuzeydeki iki küçük parça) dahil olabilir; sorun değil
    hedef = hedef_p | yeni_ada
    K = dem.Kaynak(*KUTU, z=7).doldur(kutu=KUTU)
    ii, jj = np.nonzero(hedef)
    bk = [ndimage.gaussian_filter(np.random.default_rng(40 + q).standard_normal(b.shape), 25.0) for q in range(2)]
    bk = [v / v.std() for v in bk]
    xy = np.stack([jj + x0 + BUKME_PX * bk[1][ii, jj], ii + y0 + BUKME_PX * bk[0][ii, jj]], 1).astype(float)
    ada_mask = yeni_ada[ii, jj]
    xs_ = jj + x0 + 20.0 * bk[0][ii, jj]
    toplam = np.zeros(len(ii)); wtop = np.zeros(len(ii)); dzt = np.zeros(len(ii)); rap = []
    for B_ in BOLGELER:
        (r_, c_), (la0, lo0) = B_["capa"]; C = np.cos(np.radians(la0))
        a = np.exp(1j * np.radians(B_["donme"])) / B_["olcek"]
        zz = ((xy[:, 0] - c_) * PX - 1j * (xy[:, 1] - r_) * PX) * a
        ll = np.stack([lo0 + zz.real / (111.32 * C), la0 + zz.imag / 110.6], 1)
        c0_, c1_ = B_["kolon"]
        w1 = np.ones(len(ii))
        if c1_ is not None: w1 *= np.clip((c1_ + 40 - xs_) / 80, 0, 1)
        if c0_ is not None: w1 *= np.clip((xs_ - c0_ + 40) / 80, 0, 1)
        w1 = w1 + 1e-4
        w1[ada_mask] = 0.0
        toplam += w1 * K.ornek(ll[:, 0], ll[:, 1]); wtop += w1; dzt += w1 * K.deniz_ornek(ll[:, 0], ll[:, 1])
        rap.append({"ad": B_["ad"], "olcek": B_["olcek"], "donme": B_["donme"]})
    # ada: Sicilya kuzeydoğusu; ölçek ve dönme kuyruk bölgesinden
    la_a, lo_a = ADA["kaynak"]; Ca = np.cos(np.radians(la_a))
    a = np.exp(1j * np.radians(ADA_KAYNAK_DONME)) / BOLGELER[1]["olcek"]
    zz = ((xy[:, 0] - (cx + x0)) * PX - 1j * (xy[:, 1] - (cy + y0)) * PX) * a
    ll = np.stack([lo_a + zz.real / (111.32 * Ca), la_a + zz.imag / 110.6], 1)
    toplam[ada_mask] = K.ornek(ll[:, 0], ll[:, 1])[ada_mask]; wtop[ada_mask] = 1.0
    dzt[ada_mask] = K.deniz_ornek(ll[:, 0], ll[:, 1])[ada_mask]
    h = toplam / np.maximum(wtop, 1e-6) * CARPAN
    dz = dzt / np.maximum(wtop, 1e-6)
    z = np.zeros(b.shape); z[ii, jj] = h
    # kıyı rampası
    dk = ndimage.distance_transform_edt(kara2) * PX
    gr = ndimage.gaussian_filter(rng.standard_normal(b.shape), 15.0); gr = (gr - gr.min()) / (gr.max() - gr.min())
    R = KIYI_RAMPA_KM[0] + (KIYI_RAMPA_KM[1] - KIYI_RAMPA_KM[0]) * gr
    R = np.minimum(R, np.maximum(4.0, YEREL_RAMPA * ndimage.maximum_filter(dk, size=YEREL_PENCERE_PX)))
    u = np.clip(dk / R, 0, 1)
    zr = np.maximum(z * (KIYI_TABAN + (1 - KIYI_TABAN) * u * u * (3 - 2 * u)), 2.0)
    # kök: parça 7 dışındaki karaya uzaklığa göre eski arazi ile geçiş (yalnız yarımada)
    dig = kara2 & ~zon7
    dkok = ndimage.distance_transform_edt(~dig)
    wk = np.clip(dkok / KOK_PX, 0, 1); wk = wk * wk * (3 - 2 * wk)
    zesk = coz(np.where(kara, b, S)).astype(np.float64)
    w = np.where(yeni_ada, 1.0, wk)
    zeskm = np.maximum(np.where(kara, zesk, 0), 2.0)
    sm = np.zeros(b.shape); sm[ii, jj] = dz
    sm = ndimage.gaussian_filter(sm, 3.0) / np.maximum(ndimage.gaussian_filter(hedef.astype(float), 3.0), 1e-3)
    sm = np.clip(sm * 1.3, 0, 1)
    zr = ndimage.gaussian_filter(zr, SUZ_PX) if SUZ_PX else zr
    zr = (1 - DENIZ_ESKI * sm) * zr + DENIZ_ESKI * sm * np.maximum(zeskm, zr)
    zr = np.where(yeni_ada, zr, (1 - ESKI_PAY) * zr + ESKI_PAY * zeskm)
    znew = np.where(hedef, w * zr + (1 - w) * zeskm, 0.0)
    out_b = np.where(hedef, kodla(np.maximum(znew, 2.0)).astype(np.int32), b2)
    out = G.copy(); out[y0:y1, x0:x1] = out_b
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    Lb, nb = ndimage.label(kara2 & ~(hedef & False))
    r = {"ada_donme_derece": ADA_DONME, "ada_piksel_once_sonra": [int(ada.sum()), int(yeni_ada.sum())],
         "boğaz_en_az_px": BOGAZ_PX, "yarimada_piksel": int(hedef_p.sum()),
         "kaynakta_deniz_payi_yarimada": round(float((dz[~ada_mask] > 0.5).mean()), 3),
         "kaynakta_deniz_payi_ada": round(float((dz[ada_mask] > 0.5).mean()), 3) if ada_mask.any() else None,
         "bolgeler": rap,
         "yarimada_yuksek_yuzdelik_10_50_90_99": [round(float(v)) for v in np.percentile(znew[hedef_p], [10, 50, 90, 99])],
         "yarimada_en_yuksek_m": round(float(znew[hedef_p].max())),
         "ada_en_yuksek_m": round(float(znew[yeni_ada].max())) if yeni_ada.any() else None,
         "once_yarimada_p50_p90_max": [round(float(v)) for v in np.percentile(zesk[hedef_p & kara], [50, 90, 100])]}
    json.dump(r, open("notlar/apenin_yarimada_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
