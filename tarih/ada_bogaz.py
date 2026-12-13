"""Boğaz adası (13 Aralık, sahip: atlas ekran görüntüsünde yeşille gösterdiği gibi, "biraz eksenini değiştirerek olduğu yerde döndürerek, biraz büyüterek,
deniz-okyanus birleşimini daraltmasını ve bir boğaz haline getirmesini istiyorum").
Ada: 7'nin (Uzun Yarımada) doğu ucu ile Sarı Ön Havzası kıyısı arasındaki açıklıkta duran küçük ada. Bu adım KIYIYI değiştirir (sahibin açık isteği): ada, yeşil çokgene
en iyi oturan döndürme ve büyütmeyle yeniden konur (kendi maskesi ve yüksekliği örneklenir; ada dışı hiçbir piksele dokunulmaz, eski ada alanı denize döner).
Kullanım: python3 ada_bogaz.py GIRDI_16k.png CIKTI_16k.png [onizleme.png]
"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
PENCERE = (3540, 3820, 8080, 8460)          # y0, y1, x0, x1
ADA_YAKIN = (3682, 8268)                      # eski adanın yaklaşık merkezi (y, x)
# sahibin yeşil çokgeni (ekran görüntüsü pikseli, 900 geniş)
POLI = [(342, 975), (335, 1005), (305, 1055), (340, 1085), (400, 1115), (450, 1150), (500, 1165), (560, 1177), (640, 1170), (665, 1140),
        (685, 1100), (650, 1055), (580, 1030), (530, 990), (480, 1010), (430, 1010), (380, 995), (345, 995)]
EKRAN_ADA = (360, 610, 1015, 1245)            # ekran görüntüsünde eski adanın sınır kutusu (x0, x1, y0, y1)
YUKSEKLIK_CARPAN = 1.15                       # seçimim: ada büyüdüğü için rölyef biraz artar
MIN_BOGAZ_PX = 12                             # yeni ada ile komşu kara arasında en az bu kadar deniz


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]; kara = b > S; z = coz(b).astype(np.float64)
    lab, n = ndimage.label(kara)
    ay, ax = ADA_YAKIN[0] - y0, ADA_YAKIN[1] - x0
    ids = [i for i in range(1, n + 1) if abs(ndimage.center_of_mass(lab == i)[0] - ay) < 40 and abs(ndimage.center_of_mass(lab == i)[1] - ax) < 40 and (lab == i).sum() < 6000]
    assert len(ids) == 1, ids
    ada = lab == ids[0]
    ys, xs = np.nonzero(ada)
    cy, cx = ys.mean(), xs.mean()
    print("eski ada: piksel", int(ada.sum()), "merkez", round(cy + y0), round(cx + x0), "kutu x", xs.min() + x0, xs.max() + x0, "y", ys.min() + y0, ys.max() + y0)
    # ekran → 16k: eski ada kutusunun ekran kutusuyla eşlenmesi
    ex0, ex1, ey0, ey1 = EKRAN_ADA
    sx = (ex1 - ex0) / (xs.max() - xs.min() + 1); sy = (ey1 - ey0) / (ys.max() - ys.min() + 1); sc = 0.5 * (sx + sy)
    print("ekran piksel / 16k piksel", round(sx, 2), round(sy, 2))
    ex_c, ey_c = 0.5 * (ex0 + ex1), 0.5 * (ey0 + ey1)
    bx_c, by_c = 0.5 * (xs.min() + xs.max()), 0.5 * (ys.min() + ys.max())
    poli16 = [(bx_c + (px - ex_c) / sc, by_c + (py - ey_c) / sc) for px, py in POLI]
    hed = Image.new("L", (x1 - x0, y1 - y0), 0); ImageDraw.Draw(hed).polygon(poli16, fill=255); hed = np.asarray(hed) > 0
    # diğer kara (komşu): ada hariç
    diger = kara & ~ada
    dd = ndimage.distance_transform_edt(~diger)
    # kaynak: ada maskesi (yumuşak) ve yükseklik (kara dışına en yakın kara değeriyle doldurulmuş)
    sm = ndimage.gaussian_filter(ada.astype(float), 1.0)
    idx = ndimage.distance_transform_edt(~ada, return_distances=False, return_indices=True)
    zf = z[idx[0], idx[1]]
    yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(float)
    def donustur(th, o, dy, dx, step=1):
        # hedef (y,x) → kaynak: ters dönüşüm
        c, s = np.cos(th), np.sin(th)
        u = (xx[::step, ::step] - (cx + dx)); v = (yy[::step, ::step] - (cy + dy))
        sxk = (c * u + s * v) / o + cx; syk = (-s * u + c * v) / o + cy
        return syk, sxk
    def maske(p, step=1):
        syk, sxk = donustur(*p, step=step)
        return ndimage.map_coordinates(sm, [syk, sxk], order=1, mode="constant") > 0.5
    rng = np.random.default_rng(3)
    def skor(p):
        m = maske(p, step=2)
        h2 = hed[::2, ::2]
        iou = (m & h2).sum() / max((m | h2).sum(), 1)
        # komşu karaya çok yaklaşmayı cezalandır
        yak = (m & (dd[::2, ::2] < MIN_BOGAZ_PX / 2)).sum()
        return iou - 0.02 * yak
    en, enp = -9, None
    for i in range(500):
        p = (rng.uniform(-np.pi / 2, np.pi / 2), rng.uniform(1.3, 2.1), rng.uniform(-12, 12), rng.uniform(-12, 12))
        v = skor(p)
        if v > en: en, enp = v, p
    for i in range(400):
        th, o, dy, dx = enp
        p = (th + rng.normal(0, 0.06), max(1.1, o + rng.normal(0, 0.05)), dy + rng.normal(0, 1.5), dx + rng.normal(0, 1.5))
        v = skor(p)
        if v > en: en, enp = v, p
    th, o, dy, dx = enp
    print("uyum skoru %.3f, dönme %.1f°, ölçek %.2f, kayma (%.1f, %.1f)" % (en, np.degrees(th), o, dy, dx))
    yeni = maske(enp)
    syk, sxk = donustur(*enp)
    zy = ndimage.map_coordinates(zf, [syk, sxk], order=1, mode="nearest") * YUKSEKLIK_CARPAN
    # kıyıdan içeri alçalan rampa (kıyıda uçurum olmasın)
    dk = ndimage.distance_transform_edt(yeni)
    zy = np.maximum(zy * np.clip(dk / 6.0, 0.15, 1.0), 4.0)
    # eski ada alanı denize: en yakın deniz pikselinin değeri
    sea_src = ~kara
    gs = b.copy()
    isea = ndimage.distance_transform_edt(~sea_src, return_distances=False, return_indices=True)
    deniz_deger = b[isea[0], isea[1]]
    yeni_b = b.copy()
    yeni_b[ada] = deniz_deger[ada]
    # yeni ada: yalnız denize (başka karaya binme olmasın)
    bin_ = yeni & diger
    assert not bin_.any(), "komşu karaya biniyor"
    yeni_b = np.where(yeni, kodla(zy), yeni_b)
    out = G.copy(); out[y0:y1, x0:x1] = yeni_b
    gap = float(ndimage.distance_transform_edt(~diger)[yeni].min())
    # pencere dışı fark yok
    mask_win = np.zeros_like(G, bool); mask_win[y0:y1, x0:x1] = True
    assert not ((out != G) & ~mask_win).any()
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    rap = dict(eski_piksel=int(ada.sum()), yeni_piksel=int(yeni.sum()), donme_derece=float(np.degrees(th)), olcek=float(o), uyum=float(en),
               yeni_ada_ile_komsu_kara_en_kucuk_aralik_px=gap, aralik_km=gap * 2.46, yeni_maks_m=float(zy[yeni].max()), eski_maks_m=float(z[ada].max()),
               degisen_piksel=int((out != G).sum()))
    json.dump(rap, open("notlar/ada_bogaz_raporu.json", "w"), indent=1); print(rap)
    if len(sys.argv) > 3:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        from matplotlib.colors import LightSource
        ls = LightSource(315, 45)
        fig, ax = plt.subplots(1, 2, figsize=(14, 6.2))
        for a, bb, bas in ((ax[0], b, "v27"), (ax[1], yeni_b, "boğaz adası")):
            zz = np.where(bb > S, coz(bb), -300)
            rgb = ls.shade(np.clip(zz, 0, 2000), plt.cm.terrain, vmin=-300, vmax=2000, vert_exag=0.05, blend_mode="soft")
            rgb[bb <= S, :3] = [0.25, 0.42, 0.75]
            a.imshow(rgb, extent=(x0, x1, y1, y0)); a.set_title(bas)
        px, py = zip(*(poli16 + [poli16[0]])); ax[0].plot(np.array(px) + x0, np.array(py) + y0, color="lime", lw=1.2)
        plt.tight_layout(); plt.savefig(sys.argv[3], dpi=80)


main()
