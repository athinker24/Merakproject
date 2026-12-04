"""Tuzak Çanağı'nın iç deniz kıyısındaki dağlara (Kaynak'ın güney ucundan üçgen koyun doğusundaki yarımadaya kadar) gerçek bir
iç deniz kıyı sırası dokusu yerleştirir: sahil ovası + dik kıyı sırası + çanağa inen arka yamaç.

Karşılık: denizi kuzeyde olan iki gerçek kıyı sırası, kuzey güney aynalanıp uç uca eklenir (sırayla batıdan doğuya):
  Doğu Karadeniz dağları (Pontuslar, 36,0 ile 41,6°D; dar sahil, 2000 ile 3900 m sırt)
  Elburz (49,3 ile 54,0°D; Hazar kıyısı, 10 ile 40 km sahil ovası, 3000 ile 5600 m sırt; güney yamacı İran yaylasına iner)
Yöntem: hedefte her kara pikseline (s: kıyı boyunca konum, d: açık denize uzaklık) verilir; kaynakta aynı boylamdaki kıyı enleminden
d kadar güneydeki nokta doğrudan örneklenir (gerçek iki boyutlu doku korunur, kuzey güney ayna). Böylece sahil ovası hedefin kendi kıyısını izler. Yükseklik, bölgenin şimdiki sırt yüksekliğine
eğriyle uydurulur; arka yamaç çanak tabanına yumuşakça bağlanır. Kara ve deniz sınırı değişmez.
Kullanım: python3 kiyi_daglari.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
from merak_birlestir import coz, kodla, S
import dem

Image.MAX_IMAGE_PIXELS = None
KM = 2.5
Y0, Y1, X0, X1 = 2300, 2850, 7600, 8500
BOLGE_X = (7790, 8120)                   # (eski; artık KIYI_HAT kullanılır)
# kıyının genel gidişi (16k): Kaynak'ın güney ucundan doğuya, koyun başını dolaşıp doğu kıyısından güneye (sahibin çizdiği kısım dahil)
KIYI_HAT = [(7790, 2555), (7900, 2562), (7990, 2580), (8045, 2592), (8090, 2565), (8130, 2545), (8170, 2560), (8200, 2595),
            (8215, 2640), (8220, 2700)]
KORIDOR_PX = 75                          # hattan bu uzaklığa kadar (bölge iç sınırı DERIN_KM ile)
DERIN_KM = (85.0, 135.0)
VADI = [(8035, 2569), (8036, 2545), (8034, 2518), (8031, 2498)]   # koy başından çanağa (16k)
VADI_YARI_KM = 45.0               # bu iç uzaklıkta tam, ötesinde mevcut araziye karışır
KAYNAKLAR = [("Pontuslar", (35.8, 42.0, 39.6, 41.9), (36.6, 41.5), 0.0),
             ("Elburz", (48.8, 54.6, 35.4, 38.2), (50.0, 53.4), -27.0)]
EGRI = [(-30, 1), (0, 5), (200, 120), (800, 600), (1500, 1250), (2500, 1950), (3500, 2550), (4500, 2950), (5600, 3250)]


def kaynaklar_kur():
    """Her kaynak için: Kaynak nesnesi, kıyı enlemi (boylama göre, yumuşatılmış), boylam aralığı, kıyı boyu km, deniz seviyesi."""
    out = []
    for ad, kutu, (lo0, lo1), deniz_seviye in KAYNAKLAR:
        K = dem.Kaynak(*kutu, z=7); h = K.h
        n = 2 ** K.z * 256
        jj = np.arange(h.shape[1]); ii = np.arange(h.shape[0])
        lon = (jj + K.tx0 * 256) / n * 360 - 180
        lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * (ii + K.ty0 * 256) / n))))
        deniz = h < (deniz_seviye - 0.5)
        L, m = ndimage.label(deniz); sz = ndimage.sum(deniz, L, range(1, m + 1)); deniz = np.isin(L, np.nonzero(sz >= 20000)[0] + 1)
        kl = np.full(h.shape[1], np.nan)
        for j in range(h.shape[1]):
            c = np.nonzero(deniz[:, j])[0]
            if len(c): kl[j] = lat[c.max()]                              # denizin en güney satırı: kıyı
        ok = (lon >= lo0) & (lon <= lo1) & np.isfinite(kl)
        kl_s = ndimage.gaussian_filter1d(np.interp(lon, lon[ok], kl[ok]), 6)
        uz = (lo1 - lo0) * 111.32 * np.cos(np.radians(np.mean(kutu[2:])))
        out.append({"ad": ad, "K": K, "lon": lon, "kiyi": kl_s, "lo": (lo0, lo1), "uz": uz, "ds": deniz_seviye})
        print(ad, "kıyı km", round(uz), "en yüksek", round(float(h.max())))
    return out


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    E = coz(G[Y0:Y1, X0:X1]); kara = E > 0
    su = ~kara; L, n = ndimage.label(su); sz = ndimage.sum(su, L, range(1, n + 1))
    acik = np.isin(L, np.nonzero(sz >= 5000)[0] + 1)
    d, (qi, qj) = ndimage.distance_transform_edt(~acik, return_indices=True)
    d = d * KM
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    hp = np.vstack([np.array(KIYI_HAT[i], float) + (np.array(KIYI_HAT[i + 1], float) - KIYI_HAT[i]) * t
                    for i in range(len(KIYI_HAT) - 1) for t in np.linspace(0, 1, 200)[:, None]])
    ark = np.r_[0, np.cumsum(np.hypot(*np.diff(hp, axis=0).T))]
    dh, ih = cKDTree(hp).query(np.c_[xx.ravel(), yy.ravel()]); dh = dh.reshape(E.shape); ih = ih.reshape(E.shape)
    s_px = ndimage.gaussian_filter(ark[ih].astype(np.float32), 6)        # kıyı boyunca konum (piksel): kuzey güney kıyıda da doğru yönde
    hat_uz = float(ark[-1])
    d = ndimage.gaussian_filter(d.astype(np.float32), 4)
    KS = kaynaklar_kur()
    toplam = sum(k["uz"] for k in KS)
    hedef_uz = hat_uz * KM
    sk = np.clip(s_px * KM * toplam / hedef_uz, 0, toplam - 1e-3)
    oran = toplam / hedef_uz                                             # kıyı boyunca sıkıştırma; iç uzaklıkta aynısı (şekil korunur)
    sec = kara & (d < 260)
    sinir = KS[0]["uz"]; band = 25.0
    wb = np.clip((sk - sinir + band) / (2 * band), 0, 1)                 # 0: Pontuslar, 1: Elburz
    h_src = np.zeros(E.shape, np.float32); bas = 0.0
    for i, k in enumerate(KS):
        m = sec & ((wb < 1) if i == 0 else (wb > 0))
        if m.any():
            lon = k["lo"][0] + (sk[m] - bas) / (111.32 * np.cos(np.radians(k["kiyi"].mean())))
            lat = np.interp(lon, k["lon"], k["kiyi"]) - (d[m] * oran) / 110.6 - 0.01
            hh = k["K"].ornek(lon, lat, dolu=False) - k["ds"]
            ag = (1 - wb[m]) if i == 0 else wb[m]
            h_src[m] += ag * hh
        bas += k["uz"]
    h_src = ndimage.gaussian_filter(h_src, 0.7)                         # büyütmede çizgilenme olmasın
    h_yeni = np.interp(h_src, [p[0] for p in EGRI], [p[1] for p in EGRI])
    # ağırlık: kıyı boyunca bölge, iç uzaklık
    wx = np.clip(np.minimum(s_px, hat_uz - s_px) / 25.0, 0, 1) * np.clip((KORIDOR_PX + 20 - dh) / 20, 0, 1)
    wd = 1 - np.clip((d - DERIN_KM[0]) / (DERIN_KM[1] - DERIN_KM[0]), 0, 1)
    w = ndimage.gaussian_filter((wx * wd * kara).astype(np.float32), 4) * kara
    # arka yamaç: yeni yükseklik mevcut çanak tabanının altına inmesin
    taban = np.minimum(np.minimum(E, ndimage.gaussian_filter(E, 20)), 950.0)
    h_yeni = np.where(d > 60, np.maximum(h_yeni, taban), h_yeni)
    # arka yamaç çanağa iner: 70 km'den içeride yükseklik çanak tabanına doğru söner
    ic = np.clip((d - 70) / 60, 0, 1); ic = ic * ic * (3 - 2 * ic)
    h_yeni = h_yeni * (1 - ic) + (taban + (h_yeni - taban) * 0.35) * ic
    # sahil ovası: genişliği kıyı boyunca 12 ile 35 km arasında değişir; ovada yükseklik denize doğru alçalır, doku hafif kalır
    rng = np.random.default_rng(8)
    nz = ndimage.gaussian_filter(rng.standard_normal(E.shape).astype(np.float32), 30); nz /= nz.std() + 1e-6
    W = 23 + 9 * np.clip(nz, -1.3, 1.3)
    f = np.clip((d - 0.6 * W) / 40, 0, 1) ** 1.5                   # geniş etek kuşağı: ovadan sırta tek bir basamak olmasın
    ince = h_yeni - ndimage.gaussian_filter(h_yeni, 2)
    ova = np.minimum(h_yeni, 6 + 3.5 * d) + 0.15 * ince
    h_yeni = f * h_yeni + (1 - f) * ova
    # vadi: üçgen koyun başından çanağa uzanan vadi (Sefidrud'un Elburz'u kesmesi gibi): taban koydan çanak tabanına hafifçe yükselir,
    # yamaçlar V biçimli, dokusu kaynaktan sönümlü olarak kalır
    vp = np.vstack([np.array(VADI[i], float) + (np.array(VADI[i + 1], float) - VADI[i]) * t
                    for i in range(len(VADI) - 1) for t in np.linspace(0, 1, 60)[:, None]])
    dv, iv = cKDTree(vp).query(np.c_[xx.ravel(), yy.ravel()]); dv = dv.reshape(E.shape) * KM; tv = (iv / (len(vp) - 1)).reshape(E.shape)
    taban_son = float(np.median(E[(np.abs(xx - VADI[-1][0]) < 15) & (np.abs(yy - VADI[-1][1]) < 15) & kara]))
    vtaban = 15 + (taban_son - 15) * tv ** 1.4
    yamac = vtaban + (h_yeni - vtaban) * np.clip((dv - 10) / (VADI_YARI_KM - 10), 0, 1) ** 1.4   # geniş, düz tabanlı nehir vadisi
    vdoku = (h_yeni - ndimage.gaussian_filter(h_yeni, 3)) * 0.35
    vw = np.clip(1 - dv / (VADI_YARI_KM * 1.6), 0, 1)
    h_yeni = np.where(vw > 0, np.minimum(h_yeni, yamac + vdoku * np.clip((dv - 6) / 10, 0, 1)), h_yeni)
    h_yeni = np.where(dv < 6, vtaban, h_yeni)                          # akış ekseni: koya doğru sürekli inen taban
    Yeni = np.where(kara, np.maximum(w * h_yeni + (1 - w) * E, 1.0), E)
    # akış: değişen bölgede kapalı çukur kalmasın (öncelikli taşma); nehir vadisi denize kesintisiz iner
    import fastscapelib as fs
    gr = fs.RasterGrid(list(Yeni.shape), [KM * 1e3, KM * 1e3], fs.NodeStatus.FIXED_VALUE)
    fg = fs.FlowGraph(gr, [fs.SingleFlowRouter(), fs.PFloodSinkResolver()])
    dolu = fg.update_routes(np.ascontiguousarray(np.where(kara, Yeni, -10.0), dtype=np.float64)).reshape(Yeni.shape)
    koridor = kara & (dv < VADI_YARI_KM * 1.6) & (w > 1e-3)             # yalnız vadi koridoru: başka yerde düzlük oluşmasın
    Yeni = np.where(koridor & (dolu > Yeni), dolu + 0.5, Yeni)
    # akış ekseni: çanaktan koya kadar sürekli aşağı (yukarıdan aşağı kümülatif en küçük)
    ax = vp[::-1]; hx = ndimage.map_coordinates(Yeni, [ax[:, 1] - Y0, ax[:, 0] - X0], order=1)
    hx = np.minimum.accumulate(np.minimum(hx, taban_son)); hx = np.minimum(hx, np.linspace(hx[0], 5, len(hx)))
    hx = np.minimum.accumulate(hx)
    ta = np.interp(1 - tv, np.linspace(0, 1, len(hx)), hx)               # tv: 0 koy, 1 çanak; ax ters sırada
    ek = np.clip(1 - dv / 8.0, 0, 1)
    Yeni = np.where(kara & (ek > 0), np.maximum(np.minimum(Yeni, ta + (Yeni - ta) * (1 - ek)), 2.0), Yeni)
    out = G.copy(); blok = out[Y0:Y1, X0:X1]; ch = kara & (w > 1e-3)
    blok[ch] = kodla(Yeni[ch]).astype(np.int32); out[Y0:Y1, X0:X1] = blok
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    reg = kara & (w > 0.9)
    prof = {}
    for a, b in [(0, 5), (5, 10), (10, 20), (20, 40), (40, 80), (80, 150)]:
        m = reg & (d > a) & (d <= b)
        if m.sum():
            prof[f"{a}-{b} km"] = {"once_p50_p90": np.percentile(E[m], [50, 90]).round().tolist(), "sonra_p50_p90": np.percentile(Yeni[m], [50, 90]).round().tolist()}
    r = {"degisen_piksel": int(ch.sum()), "kara_maskesi_farki": int(((out > S) != (G > S)).sum()), "profil": prof,
         "en_yuksek_sonra": round(float(Yeni[reg].max()))}
    json.dump(r, open("notlar/kiyi_daglari_raporu.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(r, ensure_ascii=False))
    np.save("/tmp/claude-0/-home-user/1cb340b3-df7d-519b-96f4-5170b8cfb37a/scratchpad/kd_w.npy", w)


if __name__ == "__main__":
    main()
