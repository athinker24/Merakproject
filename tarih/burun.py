"""Ortadaki adanın (6) güneybatı köşesindeki yumruyu adanın genel biçimine uyan bir buruna çevirir (sahibin isteği, 12 Aralık:
"bu kısmı asıl büyük adanın genel şeklini takip edecek şekilde düzelt ve doğal bir görünüm ver").

Adanın kolları kuzey kuzeydoğudan güney güneybatıya uzanır ve uçlarında incelir. Sahibin Merak'ta eklediği yumru batıya taşıyordu.
Pencerede sahibin sonradan eklediği kara (önceki dışa aktarımda deniz) kaldırılır; yerine köşeden güney güneybatıya incelerek
uzanan bir burun ve ucunun ötesinde küçük bir adacık çizilir. Kıyı gürültüyle kıvrılır; sırt ekseni boyunca yükselir.
Kullanım: python3 burun.py GIRDI_16k.png ESKI_16k.png HAM_16k.png CIKTI_16k.png (HAM: sahibin yeni dışa aktarımı)
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
PENCERE = (3035, 3115, 7355, 7420)               # y0, y1, x0, x1 (16k)
# burun ekseni (y, x, yarı genişlik px): köşeden güney güneybatıya
EKSEN = [(3046, 7404, 10.0), (3058, 7399, 8.5), (3070, 7394, 6.5), (3082, 7389, 4.5), (3092, 7385, 2.5), (3097, 7383, 1.0)]
ADACIK = (3104, 7379, 2.6)                       # merkez y, x, yarıçap px
DORUK_M = 170.0
KAYDIR = (-60, 70)                               # doku kaynağı: adanın iç kesimi


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    E = np.asarray(Image.open(sys.argv[2])) > S
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1].copy(); kara = b > S; eski = E[y0:y1, x0:x1]
    ham = np.asarray(Image.open(sys.argv[3]))[y0:y1, x0:x1] > S
    sonradan = kara & ~eski & ham                                       # yalnız sahibin eklediği (ada kıyısı onarımı değil)
    sonradan[:, 7406 - x0:] = False                                  # adanın batı kıyısının doğusuna dokunulmaz
    # sonradan eklenen ama ana adaya değmeyen ya da yumru olan her şey kalkar
    _, (qi, qj) = ndimage.distance_transform_edt(kara & ~sonradan, return_indices=True)
    _, (di, dj) = ndimage.distance_transform_edt(kara, return_indices=True)     # en yakın deniz
    b = np.where(sonradan, b[di, dj], b)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
    e = np.array(EKSEN)
    t = np.linspace(0, 1, 200); tt = np.linspace(0, 1, len(e))
    py, px, pw = (np.interp(t, tt, e[:, k]) for k in range(3))
    d = np.full(yy.shape, 1e9); w = np.ones(yy.shape); s = np.zeros(yy.shape)
    for k in range(len(t)):
        dk = np.hypot(yy - py[k], xx - px[k])
        m = dk < d
        d = np.where(m, dk, d); w = np.where(m, pw[k], w); s = np.where(m, t[k], s)
    rng = np.random.default_rng(5)
    nz = ndimage.gaussian_filter(rng.standard_normal(yy.shape), 1.6); nz /= nz.std()
    burun = d < w * (1 + 0.28 * np.clip(nz, -2, 2))
    ay, ax, ar = ADACIK
    ada = np.hypot(yy - ay, (xx - ax) * 1.3) < ar * (1 + 0.3 * np.clip(nz, -2, 2))
    yeni = burun | ada
    # yükseklik: sırt ekseninde en yüksek, uca doğru alçalır; kıyıya doğru iner; doku
    n2 = ndimage.gaussian_filter(rng.standard_normal(yy.shape), 1.6); n2 /= n2.std()
    h_b = DORUK_M * (1 - 0.75 * s) * np.clip(1 - d / np.maximum(w, 1), 0, 1) ** 0.8
    h_a = 60.0 * np.clip(1 - np.hypot(yy - ay, (xx - ax) * 1.3) / ar, 0, 1)
    # doku: adanın kendi iç kesiminden (KAYDIR kadar ötedeki) yüksek geçirgen doku; boru görünmesin
    oy, ox = KAYDIR
    Z = coz(G[y0 + oy:y1 + oy, x0 + ox:x1 + ox]).astype(np.float32)
    tex = Z - ndimage.gaussian_filter(Z, 3.0)
    h = np.where(burun, h_b, h_a) * (1 + 0.1 * n2) + tex * 0.9 * np.clip(d / 3.0, 0, 1) * (s < 0.95)
    h = np.maximum(h, 4.0)
    eklenecek = yeni & ~(b > S)
    b = np.where(eklenecek, kodla(h).astype(np.int32), b)
    # burunun adaya değdiği yerde mevcut kara alçaksa burun yüksekliğine çıkar (geçiş)
    z = coz(b); ust = burun & (b > S) & (z < h)
    b = np.where(ust, kodla(h).astype(np.int32), b)
    out = G.copy(); out[y0:y1, x0:x1] = b
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[4])
    r = {"kaldirilan_sonradan_kara": int(sonradan.sum()), "eklenen_kara": int(eklenecek.sum()),
         "burun_piksel": int(burun.sum()), "adacik_piksel": int(ada.sum())}
    json.dump(r, open("notlar/burun_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
