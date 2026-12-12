"""Bütün dünyanın kıyısı ilk taslağın kıyısına (maske.png) döner (sahibin isteği, 12 Aralık: "Maske.png kıyılarını uygula",
"Köprü hariç").

Maske 16k'ya gercek_merak.kayit ile taşınır (0,6 piksel Gauss, 0,5 eşik; bir maske pikseli yaklaşık 0,81 piksel 16k). Maskede kara
olup haritada deniz olan yer karaya, tersi denize döner. Hariç tutulanlar:
  * KORU kutuları: köprü. Maskede Batı Körfezi'nin batı ağzı kara ile kapalıdır (yaklaşık 8500 piksel); haritada ağız açık ve
    Köprü Kıstağı doğuda (merak_kiyi.py sonradan ekler). Sahip köprüyü hariç tuttu: bu kutulardaki fark parçaları değişmez.
  * Orta ada (6) çevresi: ada_kiyi.py aynı maskeyi orada zaten uygular; boğaz ve burun sonraki adımlarda.
Yeni kara: en yakın karadan yeni kıyıya doğrusal inen yüzey ve eski kıyıya göre aynalanmış kara dokusu (ada_kiyi.py ile aynı).
Denize dönen kara en yakın deniz pikselinin derinliğini alır. Kıyı biçimlendirmesi sonra merak_kiyi.py'de yapılır.
Kullanım: python3 maske_kiyi.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import benzer as B
from gercek_merak import kayit

Image.MAX_IMAGE_PIXELS = None
ESIK_SIGMA = 0.6
KORU = {"Batı köprüsü": (2650, 2960, 6560, 6800)}    # y0, y1, x0, x1 (16k); merkezi bu kutuda olan fark parçaları
KORU_EN_AZ = 500                                     # piksel; daha küçük kıyı şeridi parçaları uygulanır
# Sahibin işaretlediği keskin kıyı (12 Aralık: "kıyı çok keskin, biraz yumuşat"): etiketli haritadaki kırpıntıda (1329 × 715, başlangıç
# maske (1434,0, 881,97), 2 katı ölçek) işaret çevresi; kıyı bu çokgende Gauss ile yumuşatılır, kenarda 15 piksellik geçiş.
YUMUSAT = [(345, 215), (420, 240), (700, 300), (935, 380), (935, 470), (870, 485), (700, 480), (440, 420), (370, 380)]
YUMUSAT_ORIGIN = (1434.03, 881.97)               # maske x, y
YUMUSAT_SIGMA = 6.0
YUMUSAT_GECIS = 15.0
ADA_YARICAP = 30                                     # maske pikseli (ada_kiyi.py ile aynı)


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    m = np.asarray(Image.open("maske.png").convert("L")) > 127
    ny, nx = m.shape
    ileri, geri = kayit(H, W)
    yk, xk = ileri(np.array([0, ny - 1.]), np.array([0, nx - 1.]))
    a0, a1 = max(0, int(yk.min())), min(H, int(yk.max()) + 1); b0, b1 = max(0, int(xk.min())), min(W, int(xk.max()) + 1)
    Y, X = np.mgrid[a0:a1, b0:b1].astype(np.float32)
    my, mx = geri(Y, X); del Y, X
    hedef = ndimage.map_coordinates(ndimage.gaussian_filter(m.astype(np.float32), ESIK_SIGMA), [my, mx], order=1, cval=0) > 0.5
    from matplotlib.path import Path
    pm = np.array([(YUMUSAT_ORIGIN[0] + cx / 2, YUMUSAT_ORIGIN[1] + cy / 2) for cx, cy in YUMUSAT])   # (x, y) maske
    ic0 = Path(pm).contains_points(np.c_[mx.ravel(), my.ravel()]).reshape(mx.shape)
    wy = ndimage.gaussian_filter(ic0.astype(np.float32), YUMUSAT_GECIS)
    wy = np.clip(wy * 1.6, 0, 1); del ic0
    hs = ndimage.gaussian_filter(hedef.astype(np.float32), YUMUSAT_SIGMA)
    hedef = (wy * hs + (1 - wy) * hedef.astype(np.float32)) > 0.5
    ic = (my >= 0) & (my <= ny - 1) & (mx >= 0) & (mx <= nx - 1)
    lab, adlar = B.parca_etiket(ny, nx)
    d, (ii, jj) = ndimage.distance_transform_edt(~m, return_indices=True)
    R = (lab[ii, jj] == adlar.index("6") + 1) & (d <= ADA_YARICAP)
    ada = ndimage.map_coordinates(R.astype(np.float32), [my, mx], order=0, cval=0) > 0.5
    ada = ndimage.binary_dilation(ada, iterations=3)
    del my, mx, d, ii, jj, lab
    blok = G[a0:a1, b0:b1].copy(); kara = blok > S
    fark = (hedef ^ kara) & ic & ~ada
    L, n = ndimage.label(fark); sz = np.bincount(L.ravel()); kor = np.zeros(n + 1, bool)
    com = ndimage.center_of_mass(fark, L, np.arange(1, n + 1))
    korunan = {}
    for ad, (y0, y1, x0, x1) in KORU.items():
        sec = [i + 1 for i, c in enumerate(com) if sz[i + 1] >= KORU_EN_AZ and y0 <= c[0] + a0 < y1 and x0 <= c[1] + b0 < x1]
        kor[sec] = True; korunan[ad] = int(sz[sec].sum())
    fark &= ~kor[L]
    yeni_kara = fark & hedef; yeni_deniz = fark & ~hedef
    _, (qi, qj) = ndimage.distance_transform_edt(kara, return_indices=True)      # en yakın deniz pikseli
    blok = np.where(yeni_deniz, blok[qi, qj], blok); del qi, qj
    _, (ki, kj) = ndimage.distance_transform_edt(~kara, return_indices=True)     # en yakın kara pikseli
    yk_kara = (blok > S) | yeni_kara
    ds = ndimage.distance_transform_edt(yk_kara); dl = ndimage.distance_transform_edt(~kara)
    zn = coz(blok[ki, kj]).astype(np.float32)
    rng = np.random.default_rng(13)
    n1 = ndimage.gaussian_filter(rng.standard_normal(blok.shape).astype(np.float32), 4.0); n1 /= n1.std()
    zb = coz(np.where(kara, G[a0:a1, b0:b1], S)).astype(np.float32)
    hp = zb - ndimage.gaussian_filter(zb, 3.0)
    Y_, X_ = np.mgrid[0:blok.shape[0], 0:blok.shape[1]]
    ry = np.clip(2 * ki - Y_, 0, blok.shape[0] - 1); rx = np.clip(2 * kj - X_, 0, blok.shape[1] - 1)
    tex = np.where(kara[ry, rx], hp[ry, rx], 0.0); del Y_, X_, ry, rx
    hk = 5.0 + (zn - 5.0) * ds / np.maximum(ds + dl, 1) * np.clip(1 + 0.3 * n1, 0.3, 1.8)
    hk = np.maximum(hk + tex * np.clip(ds / 4.0, 0, 1) * 0.8, 3.0)
    blok = np.where(yeni_kara, kodla(hk).astype(np.int32), blok)
    out = G.copy(); out[a0:a1, b0:b1] = blok
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    son = blok > S
    alan = ic & ~ada
    iou0 = float((hedef & kara & alan).sum() / max(((hedef | kara) & alan).sum(), 1))
    iou1 = float((hedef & son & alan).sum() / max(((hedef | son) & alan).sum(), 1))
    rapor = {"yeni_kara_16k": int(yeni_kara.sum()), "denize_donen_16k": int(yeni_deniz.sum()), "korunan_16k": korunan,
             "orta_ada_disarida_16k": int(ada.sum()), "maske_IoU_once_sonra": [round(iou0, 4), round(iou1, 4)],
             "yeni_kara_yukseklik_p50_p90": [round(float(np.percentile(hk[yeni_kara], q))) for q in (50, 90)] if yeni_kara.any() else None,
             "kutu_16k": [a0, a1, b0, b1]}
    json.dump(rapor, open("notlar/maske_kiyi_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(rapor)


if __name__ == "__main__":
    main()
