"""Kaynak Sırası'nın güney eteği ile İç Deniz kıyısı arasındaki alçak şeridi kabartır (12 Aralık, sahip: "şu dağların güneyini,
kırmızı alanı kabaca, daha uygun bir yüksekliğe çıkaralım, şu an çok düşük, şu anki kıyı ovası kimliğini bozmadan").

Hikâye: sıranın önünde sıkışmanın kaldırdığı etek (Toroslar önündeki Antalya ve Çukurova kıyı ovalarına benzer): kıyıda dar bir ova
alçak kalır, içeriye doğru etek tepeleri yükselir. Yöntem: kara üstüne yalnız artı yönde düzgün bir kabartı eklenir; mevcut doku
korunur. Kabartı kıyıdan uzaklığa göre artar (ilk OVA_KM düz kalır), dağlıkta söner (yüksekliği DAG_SONUM aralığında olan yer
az kabarır). Ardından dağ eteği yumuşatılır (koni genişlemesi, ETEK_EGIM). Bölge sahibin işaretinden ölçülen çokgendir (16k), kenarları gürültüyle bükülür ve yumuşatılır. Kıyı ve deniz değişmez.
Önce sıranın güneybatı ucu işaret boyunca incelerek uzatılır (sira_uzat).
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
UZAT_UC_MERKEZ = (2516, 7808)                     # sıranın güneybatı ucu (y, x)
UZAT_UC_YARICAP = 20.0                            # kopyalanan uç bölgesi, px
UZAT_KAYMA = (10, -15)                            # (dy, dx): uç işaret yönünde yaklaşık 18 px kayar
UZAT_OLCEK = 0.7                                  # kopyanın en ucunda kalan yükseklik payı
UZAT_KIYI_KM = (4.0, 20.0)                        # uzantı kıyıya bu aralıkta söner: denize ulaşmadan biter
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
    """Kaynak Sırası'nın güneybatı ucu işaret yönünde uzar; uca doğru incelir, denize ulaşmadan biter (sahip: "sırayı böyle
    biraz daha uzat, uca doğru kalınlığı incelsin, ve denize ulaşmadan bitsin"; "kabaca çizdim ben"). Sıranın kendi ucu (biçimi,
    yamaç dokusu ve incelmesiyle) UZAT_KAYMA kadar işaret yönünde kaydırılıp üst üste bindirilir; kopya uca doğru UZAT_OLCEK ile
    alçalır. Eksen boyunca çizilen sırt denemeleri düz bir dil ya da çizik gibi görünüyordu."""
    cy, cx = UZAT_UC_MERKEZ
    dy, dx = UZAT_KAYMA
    ys, xs = yy - dy, xx - dx                                   # kaynak konum
    yi = np.clip(np.round(ys - yy[0, 0]).astype(int), 0, z.shape[0] - 1); xi = np.clip(np.round(xs - xx[0, 0]).astype(int), 0, z.shape[1] - 1)
    kopya = z[yi, xi]
    rng = np.random.default_rng(47)
    n = ndimage.gaussian_filter(rng.standard_normal(z.shape), 4.0); n /= n.std()
    r = np.hypot(ys - cy, xs - cx) / (UZAT_UC_YARICAP * (1 + 0.2 * np.clip(n, -2, 2)))
    wk = np.clip((1 - r) * 2.0, 0, 1); wk = wk * wk * (3 - 2 * wk)        # düz tepeli ağırlık: kopya kubbe gibi durmasın
    # uca doğru (kaydırma yönünde) alçalma: kopyanın ileri yarısı daha alçak
    ux, uy = dx / np.hypot(dx, dy), dy / np.hypot(dx, dy)
    ileri = np.clip(((xx - cx) * ux + (yy - cy) * uy) / (UZAT_UC_YARICAP + np.hypot(dx, dy)), 0, 1)
    olcek = 1 - (1 - UZAT_OLCEK) * ileri
    dk = ndimage.distance_transform_edt(kara) * 2.46
    kiyi = np.clip((dk - UZAT_KIYI_KM[0]) / (UZAT_KIYI_KM[1] - UZAT_KIYI_KM[0]), 0, 1); kiyi = kiyi * kiyi * (3 - 2 * kiyi)
    h = kopya * wk * olcek * kiyi
    fark = np.where(kara, np.clip(h - z, 0, None), 0.0)
    yeni = np.where(kara, z + fark, z)
    rp = {"uzatma_piksel": int((fark > 50).sum()), "uzatma_en_yuksek_m": round(float(fark.max()))}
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
    out[y0:y1, x0:x1] = np.where(kara & (dz > 0.5), kodla(yeni).astype(np.int32), b)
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
