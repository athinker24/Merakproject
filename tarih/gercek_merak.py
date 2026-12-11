"""Gerçek dokulu haritanın son aşamaları: yağmur seti ve Merak 16k dosyası.

1. Yağmur seti: sirt_ekle.py'deki iki kıyı seti (koyun kuzeyi ve yarımada) aynı formülle, bu kez gerçek dokulu araziye uygulanır.
   Ağırlıklar Merak 16k çerçevesinde (sirt_ekle.py ile aynı çokgen, kıyı ve iç kesim sönümü) hesaplanır, maske çerçevesine taşınır.
2. Merak 16k: GIRDI_16k haritasının kara pikselleri gerçek dokulu yükseklikle doldurulur; deniz pikselleri (sahibin batimetrisi)
   ve kara ile deniz sınırı aynen kalır.
Kullanım: python3 gercek_merak.py GIRDI_16k.png Z.npy CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from matplotlib.path import Path
from merak_birlestir import coz, kodla, S
import sirt_ekle as SE

Image.MAX_IMAGE_PIXELS = None


def kayit(H, W):
    """Maske çerçevesi (my, mx) ↔ Merak 16k (y16, x16): eksen başına doğrusal (harita_son.py kaydı)."""
    v = json.load(open("merak/v2_olcek.json")); c0, r0 = v["kita_kutusu_px"][:2]; ksy, ksx, koy, kox = v["kayit"]
    s, sy, ox, oy = json.load(open("merak/birlesik_olcek.json"))["kayit"]
    def ileri(my, mx):
        y8 = ((my - koy) / ksy + r0 - oy) / sy; x8 = ((mx - kox) / ksx + c0 - ox) / s
        return (y8 + 0.5) * H / 3859 - 0.5, (x8 + 0.5) * W / 8000 - 0.5
    def geri(y16, x16):
        y8 = (y16 + 0.5) * 3859 / H - 0.5; x8 = (x16 + 0.5) * 8000 / W - 0.5
        return (y8 * sy - r0 + oy) * ksy + koy, (x8 * s - c0 + ox) * ksx + kox
    return ileri, geri


def set_agirlik(G16):
    """sirt_ekle.py bölgelerinin ağırlıkları 16k kırpıntısında: {ad: (w, a, b, c)}."""
    E = coz(G16[SE.Y0:SE.Y1, SE.X0:SE.X1]); kara = E > 0
    yy, xx = np.mgrid[SE.Y0:SE.Y1, SE.X0:SE.X1]
    dk = ndimage.distance_transform_edt(kara)
    kiyi = np.clip(dk / 3.0, 0, 1) ** 0.7
    iceri = np.exp(-np.clip(dk - 10, 0, None) / 10.0)
    out = {}
    for ad, (pol, a, b, c) in SE.BOLGELER.items():
        ic = Path(pol).contains_points(np.c_[xx.ravel(), yy.ravel()]).reshape(E.shape)
        w = np.clip(ndimage.gaussian_filter(ic.astype(np.float32), SE.YUMUSAK) * 1.6, 0, 1) * kiyi * iceri * kara
        out[ad] = (w, a, b, c)
    return out


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    z = np.load(sys.argv[2]).astype(np.float32); kara = z > 0; ny, nx = z.shape
    ileri, geri = kayit(H, W)
    # 1. yağmur seti
    sa = set_agirlik(G)
    my, mx = np.mgrid[0:ny, 0:nx].astype(np.float64)
    y16, x16 = ileri(my, mx)
    def suz(f, s_):
        return ndimage.gaussian_filter(np.where(kara, f, 0), s_) / np.maximum(ndimage.gaussian_filter(kara.astype(np.float32), s_), 1e-3)
    taban = suz(z, 4.4); ince = z - taban
    rapor = {}
    for ad, (w16, a, b, c) in sa.items():
        w = ndimage.map_coordinates(w16, [y16 - SE.Y0, x16 - SE.X0], order=1, mode="constant", cval=0.0) * kara
        y = taban * (1 + a * w) + b * w + ince * (1 + c * w)
        m = w > 0.5
        once = np.percentile(z[m], [50, 90]).round().tolist() if m.any() else None
        z = np.where(kara, np.maximum(z, y), z)
        rapor[ad] = {"once_p50_p90": once, "sonra_p50_p90": np.percentile(z[m], [50, 90]).round().tolist() if m.any() else None,
                     "piksel": int(m.sum())}
    del my, mx, y16, x16
    np.save(sys.argv[2].replace(".npy", "_setli.npy"), z)
    # 2. Merak 16k: deniz hücrelerini en yakın kara değeriyle doldur (kıyı farkı olan yerde örnekleme kara değerinden gelsin)
    _, (iy, ix) = ndimage.distance_transform_edt(~kara, return_indices=True)
    zd = z[iy, ix]
    out = G.copy()
    for a0 in range(0, H, 512):
        a1 = min(H, a0 + 512)
        g = G[a0:a1]; sel = g > S
        if not sel.any():
            continue
        Y, X = np.nonzero(sel)
        my_, mx_ = geri(Y + a0, X)
        h = ndimage.map_coordinates(zd, [my_, mx_], order=1, mode="nearest")
        blok = out[a0:a1]; blok[sel] = kodla(np.maximum(h, 1.0)).astype(np.int32); out[a0:a1] = blok
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[3])
    rapor["kara_maskesi_farki"] = int(((out > S) != (G > S)).sum())
    rapor["deniz_farki"] = int((out[G <= S] != G[G <= S]).sum())
    m = coz(out[out > S]); rapor["kara_p10_p50_p90_max"] = np.percentile(m, [10, 50, 90]).round().tolist() + [round(float(m.max()))]
    json.dump(rapor, open("notlar/gercek_merak_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(rapor, ensure_ascii=False))


if __name__ == "__main__":
    main()
