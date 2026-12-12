"""Kaynak Sırası'nın güney eteği ile İç Deniz kıyısı arasındaki alçak şeridi kabartır (12 Aralık, sahip: "şu dağların güneyini,
kırmızı alanı kabaca, daha uygun bir yüksekliğe çıkaralım, şu an çok düşük, şu anki kıyı ovası kimliğini bozmadan").

Hikâye: sıranın önünde sıkışmanın kaldırdığı etek (Toroslar önündeki Antalya ve Çukurova kıyı ovalarına benzer): kıyıda dar bir ova
alçak kalır, içeriye doğru etek tepeleri yükselir. Yöntem: kara üstüne yalnız artı yönde düzgün bir kabartı eklenir; mevcut doku
korunur. Kabartı kıyıdan uzaklığa göre artar (ilk OVA_KM düz kalır), dağlıkta söner (yüksekliği DAG_SONUM aralığında olan yer
az kabarır). Ardından dağ eteği yumuşatılır (koni genişlemesi, ETEK_EGIM). Bölge sahibin işaretinden ölçülen çokgendir (16k), kenarları gürültüyle bükülür ve yumuşatılır. Kıyı ve deniz değişmez.
Önce sıranın güneybatı ucu gerçek bir sıra ucuyla (Yüksek Atlas batı ucu) değiştirilir (sira_uzat).
Kullanım: python3 kiyi_kabart.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from matplotlib.path import Path
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
# sahibin kırmızı işareti (etiketli harita kırpıntısı, ölçek 0,61; korelasyonla oturtuldu) → 16k (x, y)
POLIGON = [(7715, 2477), (7730, 2504), (7783, 2520), (7843, 2540), (7909, 2554), (7983, 2554), (8066, 2560), (8069, 2600),
           (8059, 2627), (8009, 2620), (7949, 2604), (7916, 2584), (7869, 2570), (7816, 2564), (7776, 2540), (7723, 2517)]
PENCERE = (2380, 2720, 7620, 8160)              # y0, y1, x0, x1
GENISLET_PX = 6                                  # işaret kaba: çokgen bu kadar genişletilir (etek ile kıyıyı tam kapsasın)
YUMUSAK_PX = 18.0
BUKME_PX = 10.0
KABARTI_M = 260.0                                # tam kabartı
OVA_KM = 0.0                                     # ayrı düz ova bandı yok: kabartı kıyıda eğimsiz sıfırdan başlar (sahip: "kıyıya doğru seamless bir geçiş")
YUKSELIS_KM = (55.0, 80.0)                       # ova bitiminden tam kabartıya uzanan etek, gürültülü genişlik
DAG_SONUM = (350.0, 1100.0)                       # bu yükseklik aralığında kabartı tam değerden sıfıra iner
# sıra uzatma: sahibin işareti (7830, 2501) → (7790, 2528), önizleme çerçevesinden ölçüldü
# (uç merkezi (y, x), kayma (dy, dx), eksen boyunca σ px, enine σ px); eksen boyunca gradyan < 1 (katlanma olmasın)
# v17 uç karşılığı: Yüksek Atlas'ın batı ucu (Fas). Sırt 2500 m üstünde 8,9°B'ye kadar sürer, sonra daralıp tepelere
# dağılarak alçalır ve Ghir Burnu'nda Atlantik'e varır; güneyinde Sus ovası (bizde kıyı şeridi). Kıyı uca doğru yürürken solda,
# bizde de öyle (ayna yok). Önce Kafkas kuzeybatı ucu denendi: yüksek kesim eksenin ilk %15'inde bitiyor, uç bölgesi 1000 m altına
# düştü. Daha önce v16 bükmesi, dar bükmeler, kopya, çizilen sırt ve tepe kümesi denendi; sahip yapay buldu ("mızrak gibi",
# "hâlâ doğal değil").
UC_KUTU = (-10.2, -7.4, 30.2, 31.7)                    # kaynak kutusu (lon0, lon1, lat0, lat1)
UC_HEDEF = ((2501, 7830), (2531, 7766))                # hedef: sıranın yüksek kesimi → yeni uç (y, x), 16k
UC_KAYNAK = ((30.93, -8.45), (30.70, -9.45))           # kaynak: (enlem, boylam) yüksek sırt → kıyıdan 40 km içerideki uç
UC_CARPAN = 1.15                                       # yükseklik çarpanı (birleşimde bizim sıraya yakın kalsın)
UC_BIRLESIM = (0.05, 0.35)                             # eksen boyunca ağırlığın 0'dan 1'e çıktığı aralık
UC_BOLGE = (2520, 7795, 34.0)                          # sahibin işaretli dairesi (y, x, yarıçap px)
UC_KIYI_KM = 12.0                                      # kıyıdan içeri yükseklik rampası
DALGA = 0.15                                     # kabartının büyük ölçekli dalgalanma payı (tek düze rampa olmasın)
TEPE_SIGMA = (10.0, 4.5)                         # etek tepelerinin dokusu, px (y, x): kuzey güney uzanımlı
TEPE_TABAN = 0.75                                # vadilerde kalan kabartı payı (sahip: "çok engebeli olmamalı"; ilk deneme 0,35)
ETEK_EGIM = 30.0                                 # dağ eteğinin ortalama eğimi, m/km (önce yamaç yer yer 150 m/km'yi aşıyordu)
ETEK_KAYNAK_UST = 1200.0                         # etek dağın bu yüksekliğe kadarki kesiminden iner (doruklardan değil; 4000 m'lik
                                                 # doruklardan inen koni eteği 3700 m kaldırıyordu)
ETEK_YUMUSAK_PX = 6.0                            # etek yüzeyinin düzleştirilmesi
ETEK_TAVAN = 500.0                               # eteğe eklenen yükseklik bu değere yumuşakça yaklaşır
ETEK_YARICAP_PX = 28                             # etek en çok bu kadar uzanır (yaklaşık 70 km)
ETEK_KIYI_KM = 45.0                              # etek kabartısı kıyıda sıfır, bu uzaklıkta tam
ETEK_GENISLET_PX = 4                             # etek ağırlığı çokgenden bu kadar dışarı taşar


def sira_uzat(z, kara, yy, xx):
    """Kaynak Sırası'nın güneybatı ucu gerçek bir sıra ucuyla değiştirilir: Büyük Kafkasların kuzeybatı ucu (Novorossiysk, Anapa).
    Orada sıra 2800 m'den kuzeybatıya doğru alçalır, tepelere dağılarak kıyıya ulaşmadan biter; kıyı sıranın sol yanındadır,
    bizde de öyle (ayna yok). Sahibin istekleri: "ucu biraz daha uzat, daha ince bitsin", "mızrak gibi uzamasın, doğal
    gözükmeli", "hâlâ doğal değil" (bükme, kopya ve çizilen sırt denemeleri yapay bulundu). Benzerlik dönüşümü iki noktadan:
    UC_HEDEF ↔ UC_KAYNAK. Kaynakta deniz, kıyıya göre aynalanmış karayla doldurulur. Ağırlık birleşim noktasından uca doğru artar
    ve işaretli bölgenin dışında söner; kıyıya doğru yükseklik rampayla iner."""
    from dem import Kaynak
    K = Kaynak(*UC_KUTU, 7); K.doldur(kutu=UC_KUTU)
    (ty1, tx1), (ty2, tx2) = UC_HEDEF
    (la1, lo1), (la2, lo2) = UC_KAYNAK
    C = np.cos(np.radians((la1 + la2) / 2))
    T1 = complex(tx1 * 2.46, -ty1 * 2.46); T2 = complex(tx2 * 2.46, -ty2 * 2.46)
    S1 = complex(lo1 * 111.32 * C, la1 * 110.6); S2 = complex(lo2 * 111.32 * C, la2 * 110.6)
    a = (S2 - S1) / (T2 - T1)
    Tq = xx * 2.46 - 1j * yy * 2.46
    Sq = S1 + a * (Tq - T1)
    lon = Sq.real / (111.32 * C); lat = Sq.imag / 110.6
    zk = K.ornek(lon.ravel(), lat.ravel()).reshape(z.shape) * UC_CARPAN
    # ağırlık: eksen boyunca birleşimden sonra artar; işaretli dairenin dışında söner (sınır gürültüyle kıvrılır)
    vy, vx = ty2 - ty1, tx2 - tx1
    ta = ((yy - ty1) * vy + (xx - tx1) * vx) / (vy * vy + vx * vx)
    wa = np.clip((ta - UC_BIRLESIM[0]) / (UC_BIRLESIM[1] - UC_BIRLESIM[0]), 0, 1); wa = wa * wa * (3 - 2 * wa)
    rg = np.random.default_rng(53)
    nb = ndimage.gaussian_filter(rg.standard_normal(z.shape), 6.0); nb /= nb.std()
    r = np.hypot(yy - UC_BOLGE[0], xx - UC_BOLGE[1]) / (UC_BOLGE[2] * (1 + 0.15 * np.clip(nb, -2, 2)))
    wr = np.clip((1 - r) / 0.35, 0, 1); wr = wr * wr * (3 - 2 * wr)
    w = wa * wr
    dk = ndimage.distance_transform_edt(kara) * 2.46
    kr = np.clip(dk / UC_KIYI_KM, 0, 1); kr = kr * kr * (3 - 2 * kr)
    hedef = np.maximum(zk, 0) * kr + np.minimum(z, 5.0) * (1 - kr)
    yeni = np.where(kara, (1 - w) * z + w * hedef, z)
    rp = {"uc_karsilik": "Yüksek Atlas batı ucu", "uc_olcek_kaynak_km_hedef_km": round(abs(a), 2),
          "uc_donme_derece": round(float(np.degrees(np.angle(a))), 1), "uc_degisen_piksel": int((np.abs(yeni - z) > 50).sum()),
          "uc_en_yuksek_m": round(float(yeni[w > 0.5].max())) if (w > 0.5).any() else 0}
    return yeni, rp


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]; kara = b > S; z = coz(b).astype(np.float64)
    rng = np.random.default_rng(31)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
    z0 = z.copy()                                   # kabartının dağlıkta sönmesi uzatmadan önceki yükseklikten (yoksa uzantı
    z, uz_rap = sira_uzat(z, kara, yy, xx)          # kabartıyı silip çevresinden alçak bir kama bırakıyordu)
    bk = [ndimage.gaussian_filter(rng.standard_normal(b.shape), 18.0) for _ in range(2)]
    bk = [v / np.abs(v).max() for v in bk]
    ic = Path(POLIGON).contains_points(np.c_[(xx + BUKME_PX * bk[1]).ravel(), (yy + BUKME_PX * bk[0]).ravel()]).reshape(b.shape)
    ic = ndimage.binary_dilation(ic, iterations=GENISLET_PX)
    w = np.clip(ndimage.gaussian_filter(ic.astype(np.float64), YUMUSAK_PX) * 1.4, 0, 1)
    w = w * w * (3 - 2 * w)
    dk = ndimage.distance_transform_edt(kara) * 2.46
    gr = ndimage.gaussian_filter(rng.standard_normal(b.shape), 20.0); gr = (gr - gr.min()) / (gr.max() - gr.min())
    R = YUKSELIS_KM[0] + (YUKSELIS_KM[1] - YUKSELIS_KM[0]) * gr
    u = np.clip((dk - OVA_KM) / R, 0, 1); u = u * u * (3 - 2 * u)
    dg = ndimage.gaussian_filter(rng.standard_normal(b.shape), 25.0); dg /= dg.std()
    dag = 1 - np.clip((z0 - DAG_SONUM[0]) / (DAG_SONUM[1] - DAG_SONUM[0]), 0, 1)
    # etek tepeleri: kıyıya dik (kuzey güney) uzanan sırt ve vadiler; akarsular denize iner
    tepe = np.zeros(b.shape)
    for sg, a in ((TEPE_SIGMA, 0.6), (tuple(v / 2 for v in TEPE_SIGMA), 0.4)):
        n = ndimage.gaussian_filter(rng.standard_normal(b.shape), sg); n /= n.std()
        tepe += a * (1 - np.abs(np.clip(n, -2.5, 2.5)) / 1.25)            # sırtlı gürültü: sırtlar sivri, vadiler geniş
    tepe = np.clip(0.5 + 0.5 * tepe, 0, 1.3)
    dz = KABARTI_M * w * u * dag * (1 + DALGA * np.clip(dg, -2, 2)) * (TEPE_TABAN + (1 - TEPE_TABAN) * tepe / 0.75)
    dz = np.where(kara, np.maximum(dz, 0), 0)
    yeni = np.where(kara, z + dz, z)
    # dağ eteği (sahip: "dağlar da yumuşak geçişli olsun aynı şekilde"): sıranın güney yamacı etek tepelerine birden düşmesin.
    # Koni genişlemesi: her nokta, çevresindeki dağdan ETEK_EGIM ile alçalan bir eteğin altında kalmaz (alüvyon yelpazesi ve etek
    # tepeleri gibi içbükey bir yamaç). Kıyıya doğru kabartıyla aynı biçimde söner; dağın kendisi değişmez.
    r = ETEK_YARICAP_PX
    oy_, ox_ = np.mgrid[-r:r + 1, -r:r + 1]
    uz = np.hypot(oy_, ox_)
    koni = np.where(uz <= r, -ETEK_EGIM * 2.46 * uz, -1e6)
    etek = ndimage.grey_dilation(np.where(kara, np.minimum(yeni, ETEK_KAYNAK_UST), -1e4), structure=koni, mode="nearest")
    etek = ndimage.gaussian_filter(np.maximum(etek, 0), ETEK_YUMUSAK_PX)              # koninin yuvarlak dilimleri kalmasın
    ue = np.clip(dk / ETEK_KIYI_KM, 0, 1); ue = ue * ue * (3 - 2 * ue)
    we = np.clip(ndimage.gaussian_filter(ndimage.binary_dilation(ic, iterations=ETEK_GENISLET_PX).astype(np.float64), YUMUSAK_PX) * 1.4, 0, 1)
    fazla = np.clip(etek - yeni, 0, None) * we * ue * (TEPE_TABAN + (1 - TEPE_TABAN) * tepe / 0.75)
    fazla = np.where(kara, ETEK_TAVAN * (1 - np.exp(-fazla / ETEK_TAVAN)), 0)      # yumuşak tavan: düz bir sekı oluşmasın
    yeni = yeni + fazla
    dz = dz + fazla
    out = G.copy()
    out[y0:y1, x0:x1] = np.where(kara & ((dz > 0.5) | (np.abs(yeni - z0) > 0.5)), kodla(yeni).astype(np.int32), b)   # uzatma da yazılır
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    once = (G > S); sonra = out > S
    bant = {}
    m0 = w > 0.5
    for a, c in ((0, 3), (3, 6), (6, 12), (12, 25), (25, 50), (50, 100)):
        m = m0 & kara & (dk > a) & (dk <= c)
        if m.sum():
            bant[f"{a}-{c}km_once_sonra_p50"] = [round(float(np.median(z[m]))), round(float(np.median(yeni[m])))]
    r = {**uz_rap, "kara_maskesi_farki": int((once ^ sonra).sum()), "kabartilan_piksel": int((dz > 0.5).sum()),
         "etek_eklenen_en_cok_m": round(float(fazla.max())), "etek_piksel": int((fazla > 5).sum()),
         "kabarti_en_cok_m": round(float(dz.max())), **bant}
    json.dump(r, open("notlar/kiyi_kabart_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
