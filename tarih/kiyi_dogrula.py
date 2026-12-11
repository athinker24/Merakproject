"""Haritanın kıyılarını gerçek kıyı ölçümüyle (kiyi_olcum.py) aynı yöntemle ölçer ve karşılaştırır.

Kıyı noktaları iç kesim kabartısına göre sınıflanır: dağ (40 ile 80 km kuşağının 90. yüzdeliği ≥ 1500 m), orta (500 ile 1500),
alçak (< 500). Her sınıfta: kuşak ortancası / iç düzey, 2 km içinde 20 m altı (sahil) oranı, 200/500/1000 m'ye ulaşma uzaklığı.
Kullanım: python3 kiyi_dogrula.py Z1.npy [Z2.npy ...] → notlar/kiyi_dogrulama.json
"""
import json, sys
import numpy as np
from scipy import ndimage

PX = 2.1
KUSAK = [(0, 2.1), (2.1, 4.2), (4.2, 10), (10, 20), (20, 40), (40, 80)]


def olc(z):
    kara = z > 0; ny, nx = z.shape
    d = ndimage.distance_transform_edt(kara) * PX
    kiyi = kara & (d <= PX + 1e-6)
    _, (iy, ix) = ndimage.distance_transform_edt(~kiyi, return_indices=True)
    kid = (iy * nx + ix).ravel()
    sec = kara.ravel() & (d.ravel() <= 80)
    kd, hd, dd = kid[sec], z.ravel()[sec], d.ravel()[sec]
    sira = np.argsort(kd, kind="stable"); kd, hd, dd = kd[sira], hd[sira], dd[sira]
    kn = np.flatnonzero(kiyi.ravel())[::3]
    bas = np.searchsorted(kd, kn); son = np.searchsorted(kd, kn, side="right")
    # iç kabartı: kıyı noktası çevresinde (yaklaşık 60 km) 40-80 km kuşağının 90. yüzdeliği; yaklaşık olarak gauss ortalama + std
    m = kara & (d > 40) & (d <= 80)
    a = ndimage.gaussian_filter(np.where(m, z, 0), 14); c = ndimage.gaussian_filter(m.astype(np.float32), 14)
    a2 = ndimage.gaussian_filter(np.where(m, z * z, 0), 14)
    ort = a / np.maximum(c, 1e-6); sd = np.sqrt(np.maximum(a2 / np.maximum(c, 1e-6) - ort ** 2, 0))
    ic90 = (ort + 1.28 * sd).ravel()
    sinif = {"dag": [], "orta": [], "alcak": []}
    for k, b0, b1 in zip(kn, bas, son):
        if b1 - b0 < 5:
            continue
        hh, ddd = hd[b0:b1], dd[b0:b1]
        if ddd.max() < 20 or c.ravel()[k] < 0.02:
            continue
        v = ic90[k]
        s = "dag" if v >= 1500 else ("orta" if v >= 500 else "alcak")
        e = {t: (ddd[hh >= t].min() if (hh >= t).any() else np.nan) for t in (200, 500, 1000)}
        sinif[s].append((hh, ddd, e, ort.ravel()[k]))
    r = {}
    for s, L in sinif.items():
        if len(L) < 20:
            continue
        H = np.concatenate([x[0] for x in L]); D = np.concatenate([x[1] for x in L])
        Iref = np.median([x[3] for x in L])
        kus = {}
        for a_, b_ in KUSAK:
            mm = (D > a_ - 1e-6) & (D <= b_ + 1e-6) if a_ == 0 else (D > a_ + 1e-6) & (D <= b_ + 1e-6)
            if mm.sum() > 30:
                p = np.percentile(H[mm], [50, 90])
                kus[f"{a_:g}-{b_:g}"] = {"p50": round(float(p[0])), "p90": round(float(p[1])), "p50/I": round(float(p[0] / Iref), 3)}
        sah = [np.median(x[0][x[1] <= PX + 1e-6]) < 20 for x in L]
        r[s] = {"kiyi_noktasi": len(L), "ic_duzey_ortanca": round(float(Iref)), "kusak": kus,
                "sahil_orani_2km_20m": round(float(np.mean(sah)), 3)}
        for t in (200, 500, 1000):
            v = np.array([x[2][t] for x in L], float)
            r[s][f"esik_{t}m_km"] = {"ulasan_oran": round(float(np.isfinite(v).mean()), 3),
                                     "p25_p50_p75": [round(float(q), 1) for q in np.nanpercentile(v, [25, 50, 75])] if np.isfinite(v).any() else None}
    return r


def main():
    out = {}
    for yol in sys.argv[1:]:
        out[yol] = olc(np.load(yol).astype(np.float32))
        for s, v in out[yol].items():
            print(yol.split("/")[-1], s, v["kiyi_noktasi"], "sahil", v["sahil_orani_2km_20m"],
                  "200/500/1000 m p50 km:", [v[f"esik_{t}m_km"]["p25_p50_p75"][1] if v[f"esik_{t}m_km"]["p25_p50_p75"] else None for t in (200, 500, 1000)],
                  "kuşak p50/I:", {k: x["p50/I"] for k, x in v["kusak"].items()})
    json.dump(out, open("notlar/kiyi_dogrulama.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
