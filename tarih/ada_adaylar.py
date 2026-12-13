"""6 numaralı büyük ada (iç deniz) için gerçek topografya adayları (13 Aralık, sahip: "adanın konumuna uygun daha uygun bir topografik ada bul ve seçenekleri sun").
Her aday kaynak kutusundan, adanın kara maskesine en iyi oturan benzerlik dönüşümüyle (döndürme, ölçek, isteğe bağlı ayna; kara maskeleri IoU'sunu
en büyükleyen) yerleştirilir; yalnız önizleme üretir, harita dosyasını değiştirmez. Kıyı ve deniz sabit: yalnız ada karasının yüksekliği örneklenir.
Kullanım: python3 ada_adaylar.py GIRDI_16k.png CIKTI_PREVIEW.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, S
import benzer as B
import dem
from gercek_merak import kayit

Image.MAX_IMAGE_PIXELS = None
PX = 2.46
PENCERE = (2700, 3120, 7330, 7880)
ADAYLAR = {
    "Sulawesi": dict(kutu=(117.5, 126.5, -6.5, 2.5), merkez=(-1.9, 121.4)),
    "Ege (Yunanistan ve Batı Anadolu)": dict(kutu=(18.5, 30.5, 34.0, 42.5), merkez=(38.3, 24.0)),
    "Filipinler (Visayas, Mindanao)": dict(kutu=(119.5, 127.5, 5.0, 13.5), merkez=(9.2, 123.7)),
}
Z = 7
TOHUM = 7


def donustur(yy, xx, c, p, merkez, ayna, donme, olcek):
    # hedef piksel (yy, xx) → kaynak (enlem, boylam); c: hedef merkezi (y, x)
    u = ((xx - c[1]) * (-1.0 if ayna else 1.0) + 1j * (-(yy - c[0]))) * PX
    s = u * np.exp(-1j * np.radians(donme)) / olcek
    la0, lo0 = merkez
    return la0 + s.imag / 110.6, lo0 + s.real / (111.32 * np.cos(np.radians(la0)))


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]; kara = b > S; z = coz(b).astype(np.float64)
    lab, adlar = B.parca_etiket(2914, 3808)
    ileri, geri = kayit(H, W)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    my, mx = geri(yy, xx)
    ada = (ndimage.map_coordinates(lab.astype(np.float32), [my, mx], order=0) == adlar.index("6") + 1) & kara
    ada = ndimage.binary_opening(ada, iterations=1)
    cy, cx = [float(v.mean()) for v in np.nonzero(ada)]; cy += y0; cx += x0
    print("ada piksel", int(ada.sum()), "merkez", round(cy), round(cx))
    rng = np.random.default_rng(TOHUM)
    st = 4
    ys, xs = yy[::st, ::st].astype(float), xx[::st, ::st].astype(float)
    hedef = ada[::st, ::st]
    sonuc = {}
    for ad, A in ADAYLAR.items():
        K = dem.Kaynak(*A["kutu"], z=Z).doldur(kutu=A["kutu"])
        def iou(p):
            donme, olcek, ayna, dla, dlo = p
            la, lo = donustur(ys, xs, (cy, cx), None, (A["merkez"][0] + dla, A["merkez"][1] + dlo), ayna, donme, olcek)
            src = K.ornek(lo, la, dolu=False) > 0
            inb = (lo > A["kutu"][0]) & (lo < A["kutu"][1]) & (la > A["kutu"][2]) & (la < A["kutu"][3])
            src = src & inb
            return (src & hedef).sum() / max((src | hedef).sum(), 1)
        en, enp = -1, None
        for i in range(500):
            p = (rng.uniform(0, 360), rng.uniform(0.7, 1.5), bool(rng.integers(0, 2)), rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5))
            v = iou(p)
            if v > en: en, enp = v, p
        for i in range(250):                             # yerel ince ayar
            d, o, a, dl, dn = enp
            p = (d + rng.normal(0, 6), max(0.5, o + rng.normal(0, 0.05)), a, dl + rng.normal(0, 0.25), dn + rng.normal(0, 0.25))
            v = iou(p)
            if v > en: en, enp = v, p
        donme, olcek, ayna, dla, dlo = enp
        la, lo = donustur(yy.astype(float), xx.astype(float), (cy, cx), None, (A["merkez"][0] + dla, A["merkez"][1] + dlo), ayna, donme, olcek)
        zs = K.ornek(lo, la)
        inb = (lo > A["kutu"][0]) & (lo < A["kutu"][1]) & (la > A["kutu"][2]) & (la < A["kutu"][3])
        deniz = (K.ornek(lo, la, dolu=False) <= 0) | ~inb
        sonuc[ad] = dict(iou=float(en), donme=float(donme), olcek=float(olcek), ayna=bool(ayna), zs=zs,
                         kaynak_deniz_payi=float(deniz[ada].mean()), maks=float(zs[ada].max()), ortanca=float(np.median(zs[ada])))
        print(ad, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in sonuc[ad].items() if k != "zs"})
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.colors import LightSource
    ls = LightSource(315, 45)
    n = 1 + len(sonuc)
    fig, ax = plt.subplots(1, n, figsize=(7 * n, 7 * (y1 - y0) / (x1 - x0)))
    def ciz(a, zz, bas):
        zz = np.where(ada, zz, z)
        rgb = ls.shade(np.clip(zz, 0, 3000), plt.cm.terrain, vmin=-300, vmax=3000, vert_exag=0.04, blend_mode="soft")
        rgb[~kara, :3] = [0.25, 0.42, 0.75]
        a.imshow(rgb, extent=(x0, x1, y1, y0)); a.set_title(bas, fontsize=11); a.tick_params(labelsize=6)
    ciz(ax[0], z, f"Şimdiki ada (en yüksek {z[ada].max():.0f} m, ortanca {np.median(z[ada]):.0f} m)")
    for a, (ad, r) in zip(ax[1:], sonuc.items()):
        ciz(a, r["zs"], f"{ad}: IoU {r['iou']:.2f}, kaynak deniz payı {100 * r['kaynak_deniz_payi']:.0f}%, en yüksek {r['maks']:.0f} m")
    plt.tight_layout(); plt.savefig(sys.argv[2], dpi=80)
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "zs"} for k, v in sonuc.items()}, open("notlar/ada_adaylari_raporu.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
