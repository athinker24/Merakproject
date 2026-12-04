"""İç deniz kuzey kıyısı (Kaynak'ın güney ucundan koyun doğu kıyısına): sahibin kendi arazisini koruyarak sahil şeridi ve nehir vadisi.

Dış doku kullanılmaz; çevreyle uyum için mevcut arazinin kendisi biçimlenir.
1. Sahil şeridi: kıyıdan içeri geniş ölçekli yükseklik bir çarpanla alçaltılır (kıyıda yaklaşık %4, şerit genişliği 15 ile 35 km
   arasında kıyı boyunca değişir, ardından 30 km'lik etek kuşağında %100'e döner). İnce doku (yaklaşık 10 km altı) en az %30 kalır;
   yüzey sahibin dokusunu taşır.
2. Nehir vadisi: koyun başından çanağa; eksen tabanı denizden çanak kenarına sürekli yükselir. Vadi yamaçları mevcut arazinin
   alçaltılmış hâli (çarpımsal; doku kalır). Vadi koridorunda kapalı çukur kalmaz (öncelikli taşma).
Kara ve deniz sınırı değişmez. Kullanım: python3 kiyi_ovasi.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
from matplotlib.path import Path
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
KM = 2.5
Y0, Y1, X0, X1 = 2300, 2850, 7600, 8500
# bölge: Kaynak'ın güney ucundan koyun doğu kıyısına, kıyıdan yaklaşık 70 km içeriye
BOLGE = [(7775, 2520), (7900, 2515), (8000, 2525), (8060, 2505), (8150, 2510), (8215, 2545), (8255, 2610), (8265, 2720),
         (8200, 2720), (8180, 2640), (8120, 2600), (8070, 2680), (8000, 2640), (7900, 2610), (7775, 2600)]
VADI = [(8035, 2569), (8036, 2545), (8034, 2518), (8031, 2495)]
VADI_YARI_KM, VADI_TABAN_KM = 9.0, 2.0
DOGU_X = 7500   # tüm bölgede dağ seti korunur (geniş etek iç kesime nem sokuyordu), yalnız ince sahil alçalır


def sm(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    E = coz(G[Y0:Y1, X0:X1]); kara = E > 0
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    su = ~kara; L, n = ndimage.label(su); sz = ndimage.sum(su, L, range(1, n + 1))
    acik = np.isin(L, np.nonzero(sz >= 5000)[0] + 1)
    d = ndimage.distance_transform_edt(~acik) * KM
    d = ndimage.gaussian_filter(d, 3)
    bol = Path(BOLGE).contains_points(np.c_[xx.ravel(), yy.ravel()]).reshape(E.shape)
    wb = np.clip(ndimage.gaussian_filter(bol.astype(np.float32), 18) * 1.25, 0, 1) * kara
    # yalnız karada süz
    def suz(z, s_):
        return ndimage.gaussian_filter(np.where(kara, z, 0), s_) / np.maximum(ndimage.gaussian_filter(kara.astype(np.float32), s_), 1e-3)
    taban = suz(E, 4); ince = E - taban
    # 1. sahil şeridi
    rng = np.random.default_rng(17)
    nz = ndimage.gaussian_filter(rng.standard_normal(E.shape).astype(np.float32), 25); nz /= nz.std() + 1e-6
    W = 55 + 15 * np.clip(nz, -1.4, 1.4)                           # geçiş kuşağı genişliği (km), kıyı boyunca değişir
    t = np.clip(d / W, 0, 1)
    F = 0.22 + 0.78 * (t * t * (3 - 2 * t)) ** 0.8                 # kıyıdan dağa düz ova yok, sürekli yükselen etek
    yeni = taban * F + ince * np.maximum(F, 0.45)
    # koyun doğusu: dağ seti nemi tuttuğu için korunur, yalnız ince bir sahil (yaklaşık 10 km) alçalır
    F2 = 0.3 + 0.7 * sm(d / 12.0)
    dar = taban * F2 + ince * np.maximum(F2, 0.45)
    dogu = sm((xx - DOGU_X) / 20.0)
    yeni = dogu * dar + (1 - dogu) * yeni
    yeni = np.minimum(yeni, E)                                     # yalnız alçaltır
    # 2. nehir vadisi
    vp = np.vstack([np.array(VADI[i], float) + (np.array(VADI[i + 1], float) - VADI[i]) * s_
                    for i in range(len(VADI) - 1) for s_ in np.linspace(0, 1, 80)[:, None]])
    u = np.linspace(0, 1, len(vp)); vp[:, 0] += 5 * np.sin(2 * np.pi * 2.3 * u + 0.7) * np.sin(np.pi * u) ** 0.5   # menderes, düz oluk olmasın
    dv, iv = cKDTree(vp).query(np.c_[xx.ravel(), yy.ravel()]); dv = dv.reshape(E.shape) * KM; tv = (iv / (len(vp) - 1)).reshape(E.shape)
    ust = float(suz(E, 20)[VADI[-1][1] - Y0, VADI[-1][0] - X0])          # vadi başı: çanak tabanının kendi düzeyi
    vt = 3 + (ust - 3) * tv ** 1.6                                 # eksen tabanı
    yan = sm((dv - VADI_TABAN_KM) / (VADI_YARI_KM - VADI_TABAN_KM))
    # yamaç: mevcut arazi tabana doğru çarpımsal iner (doku korunur)
    fy = np.clip((vt + (np.maximum(yeni, vt) - vt) * yan) / np.maximum(yeni, 1), 0, 1)
    vadi = (taban * fy + ince * np.maximum(fy, 0.2 + 0.4 * yan))
    vw = sm((VADI_YARI_KM * 1.3 - dv) / 4) * sm((1.0 - tv) / 0.25)        # vadi başı çanağa yumuşakça açılır, yarık kalmaz
    yeni = np.where(vw > 0, np.minimum(yeni, vw * vadi + (1 - vw) * yeni), yeni)
    Yeni = np.where(kara, np.maximum(wb * yeni + (1 - wb) * E, 1.0), E)
    # koridorda akış: çukur kalmasın, eksen sürekli insin
    import fastscapelib as fs
    gr = fs.RasterGrid(list(Yeni.shape), [KM * 1e3, KM * 1e3], fs.NodeStatus.FIXED_VALUE)
    fg = fs.FlowGraph(gr, [fs.SingleFlowRouter(), fs.PFloodSinkResolver()])
    dolu = fg.update_routes(np.ascontiguousarray(np.where(kara, Yeni, -10.0), dtype=np.float64)).reshape(Yeni.shape)
    kor = kara & (dv < VADI_YARI_KM * 1.3) & (wb > 0.01)
    Yeni = np.where(kor & (dolu > Yeni), dolu + 0.3, Yeni)
    out = G.copy(); blok = out[Y0:Y1, X0:X1]; ch = kara & (np.abs(Yeni - E) > 0.5)
    blok[ch] = kodla(Yeni[ch]).astype(np.int32); out[Y0:Y1, X0:X1] = blok
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    reg = kara & (wb > 0.9)
    prof = {}
    for a, b in [(0, 5), (5, 10), (10, 20), (20, 40), (40, 80)]:
        m = reg & (d > a) & (d <= b)
        if m.sum():
            prof[f"{a}-{b} km"] = {"once": np.percentile(E[m], [50, 90]).round().tolist(), "sonra": np.percentile(Yeni[m], [50, 90]).round().tolist()}
    ax = [float(Yeni[int(round(y)) - Y0, int(round(x)) - X0]) for x, y in vp]
    r = {"degisen_piksel": int(ch.sum()), "kara_maskesi_farki": int(((out > S) != (G > S)).sum()), "profil": prof,
         "vadi_ekseni_koydan_canaga": [round(v) for v in ax[::16]], "vadi_en_buyuk_ters_basamak_m": round(-min(0.0, float(np.min(np.diff(ax)))), 1)}
    json.dump(r, open("notlar/kiyi_ovasi_raporu.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
