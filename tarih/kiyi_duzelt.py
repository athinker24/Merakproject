"""Sahibin son Merak haritasında kıyıların yüksekliğini gerçek dünya karşılıklarına göre düzeltir; başka bir şeyi değiştirmez.

1. Her kıyı pikseline bir kıyı tipi verilir (parça ve konuma göre; tipler ve gerçek yerleri kiyi_profil.py, ölçümler
   notlar/kiyi_profilleri.json). Tipin gerçek ortanca profili (kıyıdan uzaklığa göre yükseklik) bizim haritadaki aynı tip
   kıyıların ortanca profiliyle karşılaştırılır; oran 1'den küçükse yükseklik o oranla ölçeklenir (yalnız alçaltır, doku korunur).
   Ova genişliği kıyı boyunca gürültüyle değişir; tip sınırlarında oran yumuşak geçer. 150 km'den içeriye dokunulmaz.
2. Fırça izi küçük kapalı çukurlar (40 m'den derin, 2500 km²'den küçük; ölçülen en derini 1576 m) taşma düzeyine kadar doldurulur,
   en çok 20 m'lik sığ bir çanak kalır; büyük havzalar (Tuzak Çanağı gibi) dokunulmaz.
3. Tek piksellik sivri hatalar (3×3 ortancadan 1500 m yüksek) ortancaya iner.
4. İç denizdeki, 3'ün batı kıyısına paralel uzun yarık (hikâyede karşılığı yok) çevre deniz tabanı düzeyine getirilir.
Kıyı çizgisi (kara ve deniz sınırı) değişmez. Kullanım: python3 kiyi_duzelt.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
from merak_kiyi import deniz_kodla

Image.MAX_IMAGE_PIXELS = None
P = "/tmp/claude-0/-home-user/1cb340b3-df7d-519b-96f4-5170b8cfb37a/scratchpad/"
Y0, Y1, X0, X1 = 1600, 4200, 6300, 9700
KM = 2.5
AD = ['', 'fiyort', 'kalkan', 'ova', 'arktik', 'tepe', 'kafkas', 'konkan', 'volkan', 'tihama', 'kantabria', 'ria', 'delta', 'ege', 'baja', 'hürmüz']
MERKEZ = np.array([1, 3.5, 7.5, 15, 30, 60, 115])
# tip başına kıyı kuşağının derinliği (km): bunun ötesinde oran yumuşakça 1'e döner. Gerçek karşılıkta kıyı ovası ya da kıyı
# basamağı bu kadar; ötesi karşılığın iç kesimi (Boz Kalkan yaylası, Sarı Sıradağları, bozkır seti gibi tasarlanmış yerler) korunur.
KUSAK = {"fiyort": 10, "kalkan": 60, "ova": 60, "arktik": 90, "tepe": 30, "kafkas": 6, "konkan": 45, "volkan": 30,
         "tihama": 45, "kantabria": 15, "ria": 25, "delta": 100, "ege": 10, "baja": 25, "hürmüz": 25}
YARIK = (7994, 8203, 2964, 3375)          # x0, x1, y0, y1 (16k): iç denizdeki uzun yarık


def tipler(LB, yy, xx, land):
    T = np.zeros(LB.shape, np.int8); i = AD.index
    p1 = LB == 1; T[p1] = i('ova'); T[p1 & (yy < 2050)] = i('kalkan'); T[p1 & (xx < 6800)] = i('fiyort')
    p2 = (LB == 2) | (LB == 3); T[p2] = i('tepe'); T[p2 & (yy < 2000)] = i('arktik'); T[p2 & (yy > 2350) & (xx < 8300)] = i('kafkas')
    p3 = LB == 4; T[p3] = i('konkan'); T[p3 & (yy > 3350)] = i('tihama'); T[p3 & (xx > 8750)] = i('volkan')
    p4 = LB == 5; T[p4] = i('ria'); T[p4 & (yy < 3150) & (xx < 7300)] = i('kantabria'); T[p4 & (xx > 7500)] = i('hürmüz')
    T[LB == 6] = i('delta'); T[LB == 7] = i('ege'); T[LB == 8] = i('baja')
    T[~land] = 0
    return T


def main():
    g_tam = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    g = g_tam[Y0:Y1, X0:X1]
    E = coz(g); land = g > S
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    LB = np.load(P + "aa_LB16.npy")
    T0 = tipler(LB, yy, xx, land)
    # tip yalnız kıyı şeridinde (ilk 5 km) konumdan verilir; içerideki her piksel en yakın kıyı noktasının tipini alır,
    # böylece tip sınırları kıyıya dik düşer, düz koordinat çizgileri oluşmaz
    su0 = ~land; Ls0, ns0 = ndimage.label(su0); ss0 = ndimage.sum(su0, Ls0, range(1, ns0 + 1))
    d0 = ndimage.distance_transform_edt(~np.isin(Ls0, np.nonzero(ss0 >= 5000)[0] + 1)) * KM
    serit = land & (d0 <= 5)
    _, (iy, ix) = ndimage.distance_transform_edt(~serit, return_indices=True)
    T = np.where(land, T0[iy, ix], 0).astype(np.int8)
    rapor = {}
    # 3. sivri hatalar
    orta = ndimage.median_filter(E, 3)
    sivri = land & (E - orta > 1500)                    # yalnız tek piksellik iğneler; keskin sırtlara dokunmaz
    E = np.where(sivri, orta, E); rapor["sivri_piksel"] = int(sivri.sum())
    # 2. küçük kapalı çukurlar: öncelikli taşma (priority flood, fastscapelib) ile tam doldurma düzeyi; büyük havzalar dolmaz
    import fastscapelib as fs
    grid = fs.RasterGrid(list(E.shape), [KM * 1e3, KM * 1e3], fs.NodeStatus.FIXED_VALUE)
    fg = fs.FlowGraph(grid, [fs.SingleFlowRouter(), fs.PFloodSinkResolver()])
    zf = np.ascontiguousarray(np.where(land, E, -10.0), dtype=np.float64)
    dolu = fg.update_routes(zf).reshape(E.shape)
    derin = np.where(land, dolu - E, 0)
    cuk = derin > 40
    L, n = ndimage.label(cuk); sz = ndimage.sum(cuk, L, range(1, n + 1))
    secili = np.nonzero((sz >= 3) & (sz < 400))[0] + 1
    kucuk = np.isin(L, secili)
    kucuk = ndimage.binary_dilation(kucuk, iterations=1) & land & (derin > 0)
    E = np.where(kucuk, dolu - np.minimum(0.25 * derin, 20.0), E)   # en çok 20 m'lik sığ bir çanak kalır
    rapor["doldurulan_cukur"] = int(len(secili)); rapor["doldurulan_piksel"] = int(kucuk.sum())
    # 1. kıyı profilleri
    prof = json.load(open("notlar/kiyi_profilleri.json"))["tipler"]
    # kıyı uzaklığı yalnız açık denize göre: kara içinde kalan küçük su birikintileri (fırça izi göller) kıyı sayılmaz
    su = ~land
    Ls, ns = ndimage.label(su); ss = ndimage.sum(su, Ls, range(1, ns + 1))
    acik = np.isin(Ls, np.nonzero(ss >= 5000)[0] + 1)
    d = ndimage.distance_transform_edt(~acik) * KM
    rng = np.random.default_rng(31)
    n1 = ndimage.gaussian_filter(rng.standard_normal(E.shape).astype(np.float32), 40 / KM); n1 /= n1.std() + 1e-6
    dd = d * (1 + 0.35 * np.clip(n1, -1.5, 1.5))           # ova genişliği kıyı boyunca değişsin
    F = np.ones(E.shape, np.float32); rapor["tipler"] = {}
    kenarlar = [0, 2.5, 5, 10, 20, 40, 80, 150]
    for k in range(1, len(AD)):
        m = T == k
        if m.sum() < 1000:
            continue
        p = prof[AD[k]]["p25_p50_p75"]
        Mc, Mt = [], []
        for (a, b), q in zip(zip(kenarlar[:-1], kenarlar[1:]), p):
            s_ = m & (d > a) & (d <= b)
            Mc.append(float(np.median(E[s_])) if s_.sum() > 50 else np.nan)
            Mt.append(float(q[1]) if q else np.nan)
        Mc, Mt = np.array(Mc), np.array(Mt)
        f = np.where(np.isfinite(Mc) & np.isfinite(Mt) & (Mc > 1), np.minimum(1.0, Mt / np.maximum(Mc, 1)), 1.0)
        f = np.minimum(f, 1.0)
        xs = np.r_[0, MERKEZ, 150, 1e9]; fs = np.r_[f[0], f, 1.0, 1.0]
        Z = KUSAK[AD[k]]
        ff = np.interp(dd[m], xs, fs)
        t = np.clip((dd[m] - 0.3 * Z) / (0.7 * Z), 0, 1); t = t * t * (3 - 2 * t)
        F[m] = ff * (1 - t) + t
        rapor["tipler"][AD[k]] = {"kaynak": prof[AD[k]]["kaynak"], "kusak_km": KUSAK[AD[k]], "bizim_once": np.round(Mc).tolist(), "gercek": np.round(Mt).tolist(), "oran": np.round(f, 2).tolist()}
    # tip sınırlarında yumuşak geçiş (yalnız karada normalleştirilmiş)
    w = ndimage.gaussian_filter(land.astype(np.float32), 6)
    F = np.where(land, ndimage.gaussian_filter(np.where(land, F, 0), 10) / np.maximum(ndimage.gaussian_filter(land.astype(np.float32), 10), 1e-3), 1.0)
    F = np.where(d > 150, 1.0, np.clip(F, 0.02, 1.0))
    # yalnız geniş ölçekli yükseklik ölçeklenir; ince doku (yaklaşık 10 km altı) en az %35 korunur, yüzey pürüzsüzleşmesin
    def kara_suz(z, s_):
        return ndimage.gaussian_filter(np.where(land, z, 0), s_) / np.maximum(ndimage.gaussian_filter(land.astype(np.float32), s_), 1e-3)
    taban = kara_suz(E, 4)
    ince = E - taban
    Yeni = taban * F + ince * np.maximum(F, 0.35)
    kiyi_yakini = d < 6
    Yeni = np.where(kiyi_yakini, np.minimum(Yeni, E), Yeni)   # kıyının hemen dibi hiçbir zaman yükselmez
    E = np.where(land, np.maximum(np.where(F < 0.999, Yeni, E), 1.0), E)
    # 4. iç denizdeki yarık
    x0, x1, y0, y1 = YARIK
    deniz = ~land
    reg_alan = np.zeros(E.shape, bool); reg_alan[y0 - Y0 - 60:y1 - Y0 + 60, x0 - X0 - 60:x1 - X0 + 60] = True
    s = np.where(deniz, E, 0); ww = deniz.astype(np.float32)
    reg = ndimage.gaussian_filter(s, 16) / np.maximum(ndimage.gaussian_filter(ww, 16), 1e-3)
    an = deniz & reg_alan & (E - reg < -500)
    an = ndimage.binary_dilation(an, iterations=14) & deniz & reg_alan
    s2 = np.where(deniz & ~an, E, 0); w2 = (deniz & ~an).astype(np.float32)
    reg2 = ndimage.gaussian_filter(s2, 30) / np.maximum(ndimage.gaussian_filter(w2, 30), 1e-3)
    wa = np.clip(ndimage.gaussian_filter(an.astype(np.float32), 8) * 1.6, 0, 1)
    E = np.where(deniz & reg_alan, np.maximum(E, E * (1 - wa) + reg2 * wa), E)   # yalnız sığlaştır, çevre derinleşmesin
    E = np.where(deniz, np.minimum(E, -40), E)
    rapor["yarik_piksel"] = int(an.sum())
    # yaz: kara Merak kodlamasıyla, deniz yalnız değişen yerde yeniden kodlanır
    yeni = g.copy()
    yeni[land] = kodla(E[land]).astype(np.int32)
    dz = deniz & reg_alan & (wa > 1e-3)                  # yalnız gerçekten değişen pikseller yeniden kodlanır
    yeni[dz] = deniz_kodla(E[dz]).astype(np.int32)
    out = g_tam.copy(); out[Y0:Y1, X0:X1] = yeni
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    rapor["kara_maskesi_farki"] = int(((out > S) != (g_tam > S)).sum())
    rapor["degisen_deniz_piksel_yarik_disi"] = int(((out != g_tam) & (g_tam <= S)).sum() - (yeni[dz] != g[dz]).sum())
    json.dump(rapor, open("notlar/kiyi_duzeltme_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in rapor.items() if k != "tipler"}, ensure_ascii=False))
    for k, v in rapor["tipler"].items():
        print(k, "önce", v["bizim_once"], "gerçek", v["gercek"], "oran", v["oran"])


if __name__ == "__main__":
    main()
