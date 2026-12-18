"""Atlas (dunyam-atlas-mobil) için TAM tektonik tarih paketi: 3400 MYÖ'den bugüne dönemler, olaylar, katı parça hareketleri, parça ana hatlarının geçmişteki konumları,
kuşaklar ve diğer şekiller. Atlas deposuna dokunmaz. Eski çıktısı atlas_tektonik_tam/ kaldırıldı; bugün tektonik_son.py yalnız parca_kimligi() ve sekiller() işlevlerini kullanır.
  tarih.json           dönemler, olaylar, bugünkü levhalar, hareket anahtar kareleri, kuşaklar, platolar, ovalar, göller, volkanlar, hendekler (hepsi enlem boylam ve 16k piksel)
  parcalar_8k.png      8000 × 3859, parça kimliği (1 kuzeybatı, 2 kuzeydoğu, 3 ince şerit, 4 doğu dil, 5 güneybatı, 6 güney orta, 7 ada, 8 uzun yarımada, 9 Köprü Kıstağı)
  parca_gecmis.geojson her parçanın ana hattı, her yaş için (enlem boylam, WGS84 düz eşit dikdörtgen tuval), katı dönüşümle
Kullanım: python3 atlas_tarih_paketi.py ANA_16K.png
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import olaylar as O
import animasyon as AN
from gercek_merak import kayit

Image.MAX_IMAGE_PIXELS = None
CIK = "atlas_tektonik_tam"
OX, SX, OY, SY = -541.31, 0.322635, -269.93, 0.3232725            # 16k piksel → atlas tuvali
TW, TH = 4096, 2048
H16, W16 = 7719, 16000
YASLAR = sorted(set(list(range(0, 100, 5)) + list(range(100, 401, 10)) + [3, 8, 12, 15, 18, 22, 25, 30, 40, 42, 66, 70, 130, 150, 270, 320, 340]))
ADLAR = {"1": "Kuzeybatı (Ak Kalkan çevresi)", "2": "Kuzeydoğu (Boz Kalkan, Kır Çekirdeği)", "serit": "İnce Şerit", "3": "Doğu Dil (Kızıl Kalkan)", "4": "Güneybatı", "5": "Güney Orta (Orta Blok)", "6": "İç deniz adası (Ada Bloğu)", "7": "Uzun Yarımada Bloğu", "kopru": "Köprü Kıstağı (3 MYÖ, 1 ile 4 arası kara şeridi)"}
KIMLIK = {"1": 1, "2": 2, "serit": 3, "3": 4, "4": 5, "5": 6, "6": 7, "7": 8, "kopru": 9}


def parca_kimligi(yol16k):
    """8000 × 3859 parça kimliği (16k kıyısına uydurulmuş; batıdaki eski köprü artığı 4'e, Köprü Kıstağı 9). Döner: kimlik, lab, adlar."""
    ileri, geri = kayit(H16, W16)
    ksx, ksy = 3808 / O.GEN, 2914 / O.YUK
    def cerceve_16k(x, y):                                   # 2000 × 1530 çerçeve (4 km/piksel) → 16k piksel (x, y)
        x = np.asarray(x, float); y = np.asarray(y, float)
        y16, x16 = ileri(y * ksy, x * ksx)
        return np.asarray(x16), np.asarray(y16)
    def ll(x16, y16):
        c = OX + SX * np.asarray(x16, float); r = OY + SY * np.asarray(y16, float)
        return c / TW * 360 - 180, 90 - r / TH * 180            # boylam, enlem
    def cerceve_ll(x, y):
        a, b = cerceve_16k(x, y); return ll(a, b)
    def pts(lst):
        a = np.array(lst, float); lo, la = cerceve_ll(a[:, 0], a[:, 1]); x16, y16 = cerceve_16k(a[:, 0], a[:, 1])
        return {"enlem_boylam": [[round(float(u), 3), round(float(v), 3)] for u, v in zip(la, lo)], "piksel_16k": [[round(float(u)), round(float(v))] for u, v in zip(x16, y16)]}
    lab, adlar = AN.parcalar()
    # parça kimliği 8k
    y8, x8 = np.mgrid[0:3859, 0:8000]
    y16 = (y8 + 0.5) * H16 / 3859 - 0.5; x16 = (x8 + 0.5) * W16 / 8000 - 0.5
    my, mx = geri(y16.astype(np.float32), x16.astype(np.float32))
    fy = np.clip(np.round(my / ksy).astype(int), 0, O.YUK - 1); fx = np.clip(np.round(mx / ksx).astype(int), 0, O.GEN - 1)
    L = lab[fy, fx]; ic = (my >= 0) & (my < 2914) & (mx >= 0) & (mx < 3808)
    # yalnız kara: 16k maskesi
    A = np.asarray(Image.open(yol16k)).astype(np.int32)
    kara8 = np.asarray(Image.fromarray(((A > 14642) * 255).astype(np.uint8)).resize((8000, 3859), Image.BOX)) > 127
    kimlik = np.zeros((3859, 8000), np.uint8)
    for i, ad in enumerate(adlar, 1):
        kimlik[(L == i) & ic & kara8] = KIMLIK[ad]
    # 18 Aralık düzeltme (sahip: "Eski köprü ile yapmışsın batıda"): parça etiketi eski maskeden (maske.png, eski Batı kara köprüsü) geldi; 16k kıyısına uydurulur.
    # 1) batıdaki, ana gövdeden kopuk 1 parçası (eski köprü artığı) bugün 4'ün kara kütlesinin ucudur: 4'e verilir.
    L1, n1 = ndimage.label(kimlik == 1); sz1 = ndimage.sum(kimlik == 1, L1, range(1, n1 + 1)); ana1 = 1 + int(np.argmax(sz1))
    tasinan = 0
    for j in range(1, n1 + 1):
        if j == ana1: continue
        yy_, xx_ = np.nonzero(L1 == j)
        if 3200 <= xx_.mean() <= 3400 and 1400 <= yy_.mean() <= 1500:
            kimlik[L1 == j] = KIMLIK["4"]; tasinan += int(len(yy_))
    # 2) etiketsiz 16k karası: Köprü Kıstağı penceresindekiler (16k x 6900 ile 7150, y 2800 ile 3050; 3 MYÖ) ayrı kimlik 9; başka yerdekiler en yakın parçaya
    etiketsiz = kara8 & (kimlik == 0)
    Le, ne = ndimage.label(etiketsiz); kopru8 = np.zeros_like(etiketsiz)
    for j in range(1, ne + 1):
        yy_, xx_ = np.nonzero(Le == j)
        if len(yy_) >= 60 and 3450 <= xx_.mean() <= 3575 and 1400 <= yy_.mean() <= 1525: kopru8 |= (Le == j)
    kimlik[kopru8] = 9
    kalan = kara8 & (kimlik == 0)
    if kalan.any():
        _, (ii_, jj_) = ndimage.distance_transform_edt(kimlik == 0, return_indices=True)
        kimlik[kalan] = kimlik[ii_[kalan], jj_[kalan]]
    print("batı kanat 1→4:", tasinan, "8k px; Köprü Kıstağı 8k px:", int(kopru8.sum()), "nearest doldurulan:", int(kalan.sum()))
    return kimlik, lab, adlar, geri, ksx, ksy


def sekiller(ksx, ksy):
    """Adlı yer şekilleri (kuşaklar, platolar, ovalar, göller, volkanlar, hendekler, havzalar, parça çizgileri) enlem boylam ve 16k pikselde."""
    ileri, _ = kayit(H16, W16)
    def pts(lst):
        a = np.array(lst, float); y16, x16 = ileri(a[:, 1] * ksy, a[:, 0] * ksx); x16 = np.asarray(x16); y16 = np.asarray(y16)
        lo = (OX + SX * x16) / TW * 360 - 180; la = 90 - (OY + SY * y16) / TH * 180
        return {"enlem_boylam": [[round(float(u), 3), round(float(v), 3)] for u, v in zip(la, lo)], "piksel_16k": [[round(float(u)), round(float(v))] for u, v in zip(x16, y16)]}
    def cizgi_listesi(lst):
        return [dict(ad=a[0], **pts(a[1]), **({"yukseklikler_m": a[2], "yari_genislik_km": a[3], "yas_myo": a[4], "dik_yan": a[5]} if len(a) == 6 else {})) for a in lst]
    return dict(
        kusaklar=cizgi_listesi(O.KUSAKLAR),
        platolar=[dict(ad=a[0], **pts(a[1]), yukseklik_bati_dogu_m=a[2]) for a in O.PLATOLAR],
        ovalar=[dict(ad=a[0], **pts(a[1]), hedef_yukseklik_m=a[2]) for a in O.OVALAR],
        goller=[dict(ad=a[0], **pts(a[1]["cizgi"]), yari_genislik_px=a[1]["gen"], su_seviyesi_m=a[2]) for a in O.GOLLER],
        volkanlar=dict(**pts(O.VOLKANLAR)),
        hendekler=[dict(ad=a[0], **pts(a[1]), derinlik_m=a[2], yari_genislik_km=a[3]) for a in O.DIP["hendekler"]],
        havzalar=[dict(ad=a[0], **pts(a[1]), derinlik_m=a[2]) for a in O.DIP["havzalar"]],
        parca_cizgileri={k: pts(v) for k, v in O.CIZGI.items()})


def main():
    kimlik, lab, adlar, geri, ksx, ksy = parca_kimligi(sys.argv[1])
    ileri, _ = kayit(H16, W16)
    def cerceve_16k(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float)
        y16, x16 = ileri(y * ksy, x * ksx)
        return np.asarray(x16), np.asarray(y16)
    def ll(x16, y16):
        c = OX + SX * np.asarray(x16, float); r = OY + SY * np.asarray(y16, float)
        return c / TW * 360 - 180, 90 - r / TH * 180
    def cerceve_ll(x, y):
        a, b = cerceve_16k(x, y); return ll(a, b)
    def pts(lst):
        a = np.array(lst, float); lo, la = cerceve_ll(a[:, 0], a[:, 1]); x16, y16 = cerceve_16k(a[:, 0], a[:, 1])
        return {"enlem_boylam": [[round(float(u), 3), round(float(v), 3)] for u, v in zip(la, lo)], "piksel_16k": [[round(float(u)), round(float(v))] for u, v in zip(x16, y16)]}
    os.makedirs(CIK, exist_ok=True)
    Image.fromarray(kimlik).save(f"{CIK}/parcalar_8k.png")
    # parça merkezleri ve dönüşümler
    mer = {ad: AN.merkez(lab, i) for i, ad in enumerate(adlar, 1)}
    hareket = {}
    for ad in adlar:
        tablo = []
        for t in YASLAR:
            T = AN.donusum(ad, t, mer)
            cx, cy = (mer[ad] + T.d)
            lo, la = cerceve_ll(cx, cy)
            tablo.append({"yas_myo": t, "aci_derece_saat_yonu": round(float(T.a), 2), "oteleme_cerceve_px": [round(float(T.d[0]), 1), round(float(T.d[1]), 1)],
                          "agirlik_merkezi_enlem_boylam": [round(float(la), 3), round(float(lo), 3)]})
        lo0, la0 = cerceve_ll(*mer[ad])
        hareket[ad] = {"ad": ADLAR[ad], "kimlik_8k": KIMLIK[ad], "bugunku_agirlik_merkezi_enlem_boylam": [round(float(la0), 3), round(float(lo0), 3)], "gecmis_donusum": tablo}
    # ana hatlar: düzeltilmiş 8k kimliğinden (16k kıyısıyla uyumlu), çerçeve pikseline çevrilip parça dönüşümüyle geri taşınır
    def p8_cerceve(cx8, cy8):
        y16_ = (cy8 + 0.5) * H16 / 3859 - 0.5; x16_ = (cx8 + 0.5) * W16 / 8000 - 0.5
        my_, mx_ = geri(np.asarray(y16_, np.float32), np.asarray(x16_, np.float32))
        return np.stack([mx_ / ksx, my_ / ksy], 1)
    feats = []
    for ad in list(adlar) + ["kopru"]:
        m = ndimage.gaussian_filter((kimlik == KIMLIK[ad]).astype(float), 1.2)
        cs = plt.contour(m, levels=[0.5]); segs = max(cs.allsegs[0], key=len) if cs.allsegs[0] else None; plt.close("all")
        if segs is None: continue
        segs = segs[::max(1, len(segs) // 160)]
        fr = p8_cerceve(segs[:, 0], segs[:, 1])
        yaslar = [0] if ad == "kopru" else YASLAR
        for t in yaslar:
            T = AN.donusum("1" if ad == "kopru" else ad, t, mer); q = T(fr)
            lo, la = cerceve_ll(q[:, 0], q[:, 1])
            ring = [[round(float(a), 3), round(float(b), 3)] for a, b in zip(lo, la)]
            if ring[0] != ring[-1]: ring.append(ring[0])
            feats.append({"type": "Feature", "properties": {"parca": ad, "kimlik_8k": KIMLIK[ad], "ad": ADLAR[ad], "yas_myo": t}, "geometry": {"type": "Polygon", "coordinates": [ring]}})
    json.dump({"type": "FeatureCollection", "features": feats, "_not": "boylam, enlem; katı dönüşümle geri kurgu; 1 ve 2 sabit çerçeve. 5 ve 7, 22 MYÖ'ye kadar 3'e bağlı. Köprü Kıstağı yalnız yaş 0'da (3 MYÖ'de kapanır), 1'le sabit."},
              open(f"{CIK}/parca_gecmis.geojson", "w"), ensure_ascii=False)
    # şekiller
    def cizgi_listesi(lst):
        return [dict(ad=a[0], **pts(a[1]), **({"yukseklikler_m": a[2], "yari_genislik_km": a[3], "yas_myo": a[4], "dik_yan": a[5]} if len(a) == 6 else {})) for a in lst]
    kusaklar = cizgi_listesi(O.KUSAKLAR)
    platolar = [dict(ad=a[0], **pts(a[1]), yukseklik_bati_dogu_m=a[2]) for a in O.PLATOLAR]
    ovalar = [dict(ad=a[0], **pts(a[1]), hedef_yukseklik_m=a[2]) for a in O.OVALAR]
    goller = [dict(ad=a[0], **pts(a[1]["cizgi"]), yari_genislik_px=a[1]["gen"], su_seviyesi_m=a[2]) for a in O.GOLLER]
    volkanlar = dict(**pts(O.VOLKANLAR))
    hendekler = [dict(ad=a[0], **pts(a[1]), derinlik_m=a[2], yari_genislik_km=a[3]) for a in O.DIP["hendekler"]]
    havzalar = [dict(ad=a[0], **pts(a[1]), derinlik_m=a[2]) for a in O.DIP["havzalar"]]
    parca_cizgileri = {k: pts(v) for k, v in O.CIZGI.items()}
    tarih = {
        "_not": "Tektonik tarih tek kaynağı olaylar.py'dir. Zaman MYÖ; konumlar hem enlem boylam (atlas tuvali, düz eşit dikdörtgen) hem 16k piksel. 'cerceve_px' alanları 2000 × 1530 çerçevedir (1 piksel = 4 km).",
        "cerceve": {"cerceve_px": [O.GEN, O.YUK], "km_piksel": O.KM_PX, "enlem_formulu_cerceve": "50 − y × 4 / 111,2",
                    "cerceve_16k": "maske (3808 × 2914) = çerçeve × (1,904, 1,9046); 16k = gercek_merak.kayit(7719, 16000).ileri(maske)",
                    "16k_tuval": {"sutun": f"{OX} + {SX} × X", "satir": f"{OY} + {SY} × Y", "tuval": [TW, TH], "boylam": "sutun / 4096 × 360 − 180", "enlem": "90 − satir / 2048 × 180"},
                    "hareket_denklemi": "p_gecmis = R(aci) · (p − c) + c + d; c parça ağırlık merkezi, R görüntüde saat yönü (+), d öteleme (çerçeve px)"},
        "parcalar": {ad: {"kimlik_8k": KIMLIK[ad], "ad": ADLAR[ad]} for ad in list(adlar) + ["kopru"]},
        "parca_cizgileri": parca_cizgileri,
        "hareket_anahtar_kareleri": {"parcalar_(yas_myo,aci,dx,dy)": O.HAREKET, "5_ve_7_3e_bagli_(aci,dx,dy)": O.BAGLI_3, "5_7_kopma_myo": O.KOPMA_5_7, "guney_kita_(yas_myo,x,y_cerceve_px_oteleme)": O.GUNEY_KITA},
        "hareket_tablosu": hareket,
        "bugunku_levhalar": [dict(ad=a, boyut=b, kapsam=c, hareket=d) for a, b, c, d in O.LEVHALAR],
        "donemler": [{"ad": d["ad"], "aralik_myo": list(d["aralik"]), "ozet": d["ozet"], "olaylar": [dict(yas_myo=o[0], baslik=o[1], aciklama=o[2]) for o in d["olaylar"]]} for d in O.DONEMLER],
        "kusaklar": kusaklar, "platolar": platolar, "ovalar": ovalar, "goller": goller, "volkanlar": volkanlar, "hendekler": hendekler, "havzalar": havzalar,
    }
    json.dump(tarih, open(f"{CIK}/tarih.json", "w"), ensure_ascii=False, indent=1)
    print("dönem", len(O.DONEMLER), "olay", sum(len(d["olaylar"]) for d in O.DONEMLER), "kuşak", len(kusaklar), "geojson öğe", len(feats))


if __name__ == "__main__":
    main()
