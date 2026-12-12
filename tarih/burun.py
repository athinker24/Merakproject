"""Ortadaki adanın (6) güneybatı köşesi ile güneydeki çıkıntı arasını sahibin istediği biçime getirir (12 Aralık, üç istek:
"adanın genel şeklini takip etsin", "çok sivri olmuş daha normal bir çıkıntı olsun", "aradaki denizi kapatıp geçiş boğazları
oluşturacak bir ada"; son işaret: köşe kısmı adanın şekline uygun olsun).

Adanın kolları kuzey kuzeydoğudan güney güneybatıya uzanır ve uçlarında incelir. Pencerede sahibin sonradan eklediği kara (önceki
dışa aktarımda deniz) kaldırılır; güneydeki çıkıntı kalır. Köşe, önceki dışa aktarımdaki dar dili izleyen ve güney güneybatıya
incelen bir lob olur. Lobun ucundan aynı yönde uzanan bir ada çizilir; ada ile lob ve ada ile güneydeki çıkıntı arasında en az
BOGAZ piksellik boğaz kalır. Kıyılar iki ölçekli gürültüyle kıvrılır; doku adanın iç kesiminden alınır.
Kullanım: python3 burun.py GIRDI_16k.png ESKI_16k.png HAM_16k.png CIKTI_16k.png (HAM: sahibin yeni dışa aktarımı)
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
PENCERE = (3035, 3115, 7330, 7420)               # y0, y1, x0, x1 (16k)
# burun ekseni (y, x, yarı genişlik px): köşeden güney güneybatıya
# ikinci istek ("çok sivri olmuş, daha normal bir çıkıntı olsun"): kısa, geniş, küt uçlu; uç adacığı yok
# üçüncü istek (Merak görüntüsüyle): "aradaki denizi kapatıp geçiş boğazları oluşturacak bir ada": köşe yuvarlak bir lob,
# lob ile güneydeki çıkıntı arasında doğu batı uzanan bir ada; iki yanında en az BOGAZ px boğaz
EKSEN = [(3047, 7410, 11.0), (3057, 7403, 8.5), (3065, 7400, 5.5), (3071, 7399, 3.5)]   # önceki dışa aktarımdaki dar dili izler
# dördüncü işaret ("şu sıranın devamı gibi olsa"): ada, köşedeki sıranın devamı olarak güneye uzanır; sırtı oradan alçalarak sürer
ADA_EKSEN = [(3080, 7402, 3.0), (3084, 7402, 6.0), (3090, 7400, 8.0), (3097, 7396, 6.5), (3104, 7393, 3.5)]   # adanın kolları gibi KKD-GGB
BOGAZ = 3                                        # px (yaklaşık 7 km)
ADA_DORUK_M = 190.0                              # köşedeki sıranın doruğu yaklaşık 200 ile 230 m
DORUK_M = 210.0
KAYDIR = (-60, 70)                               # doku kaynağı: adanın iç kesimi


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    E = np.asarray(Image.open(sys.argv[2])) > S
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1].copy(); kara = b > S; eski = E[y0:y1, x0:x1]
    ham = np.asarray(Image.open(sys.argv[3]))[y0:y1, x0:x1] > S
    sonradan = kara & ~eski & ham                                       # yalnız sahibin eklediği (ada kıyısı onarımı değil)
    sonradan[:, 7406 - x0:] = False
    sonradan[3062 - y0:, 7406 - x0:7414 - x0] = (kara & ~eski & ham)[3062 - y0:, 7406 - x0:7414 - x0]   # sarkan lobun kalıntısı
    sonradan[3090 - y0:, :] = False                                  # güneydeki çıkıntı (alttaki parça) kalır                                  # adanın batı kıyısının doğusuna dokunulmaz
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
    ea = np.array(ADA_EKSEN); tta = np.linspace(0, 1, len(ea))
    qy, qx, qw = (np.interp(t, tta, ea[:, k]) for k in range(3))
    da = np.full(yy.shape, 1e9); wa = np.ones(yy.shape); sa = np.zeros(yy.shape)
    for k in range(len(t)):
        dk = np.hypot(yy - qy[k], xx - qx[k]); m = dk < da
        da = np.where(m, dk, da); wa = np.where(m, qw[k], wa); sa = np.where(m, t[k], sa)
    nb = ndimage.gaussian_filter(rng.standard_normal(yy.shape), 4.0); nb /= nb.std()   # iri ölçekli kıvrım
    ra = np.random.default_rng(11)                                   # ada kıyısı için ayrı gürültü
    nb = ndimage.gaussian_filter(ra.standard_normal(yy.shape), 4.0); nb /= nb.std()
    nm = ndimage.gaussian_filter(ra.standard_normal(yy.shape), 2.0); nm /= nm.std()
    ada = da < wa * (1 + 0.15 * np.clip(nz, -2, 2) + 0.25 * np.clip(nm, -2, 2) + 0.2 * np.clip(nb, -2, 2))
    ada = ndimage.binary_opening(ada, iterations=2)                    # ince dil ve çıkıntı kalmasın
    # boğazlar: ada, öteki karadan en az BOGAZ px uzak kalır
    obur = ((b > S) & ~sonradan) | burun
    ada &= ndimage.distance_transform_edt(~obur) > BOGAZ + 0.5 + 0.8 * np.clip(nb, 0, 2)   # Öklid uzaklığı: boğaz kenarı düz kesik olmasın
    burun &= ~ada
    yeni = burun | ada
    # yükseklik: sırt ekseninde en yüksek, uca doğru alçalır; kıyıya doğru iner; doku
    n2 = ndimage.gaussian_filter(rng.standard_normal(yy.shape), 1.6); n2 /= n2.std()
    h_b = DORUK_M * (1 - 0.4 * s) * np.clip(1 - d / np.maximum(w, 1), 0, 1) ** 0.8
    h_a = ADA_DORUK_M * (1 - 0.55 * sa) * np.clip(1 - da / np.maximum(wa, 1), 0, 1) ** 1.1   # sırt güneye alçalır
    # doku: adanın kendi iç kesiminden (KAYDIR kadar ötedeki) yüksek geçirgen doku; boru görünmesin
    oy, ox = KAYDIR
    Z = coz(G[y0 + oy:y1 + oy, x0 + ox:x1 + ox]).astype(np.float32)
    tex = np.clip(Z - ndimage.gaussian_filter(Z, 3.0), -60, 60)
    h = np.where(burun, h_b, h_a) * (1 + 0.1 * n2) + tex * 0.9 * np.clip(np.where(burun, d, da) / 3.0, 0, 1)
    h = np.maximum(h, 4.0)
    eklenecek = yeni & ~(b > S)
    b = np.where(eklenecek, kodla(h).astype(np.int32), b)
    # burunun adaya değdiği yerde mevcut kara alçaksa burun yüksekliğine çıkar (geçiş)
    z = coz(b); ust = burun & (b > S) & (z < h)
    b = np.where(ust, kodla(h).astype(np.int32), b)
    # gürültü eşiğinin bıraktığı benekler: burun çevresindeki küçük kara parçaları denize, küçük deniz delikleri karaya
    k = b > S; L, n = ndimage.label(k); sz = ndimage.sum(k, L, range(1, n + 1))
    yakin = ndimage.binary_dilation(burun | ada, iterations=12)
    sec = [i + 1 for i in np.nonzero(sz < 12)[0] if (yakin & (L == i + 1)).any()]
    kucuk = np.isin(L, sec)
    _, (si, sj) = ndimage.distance_transform_edt(k, return_indices=True)       # en yakın deniz pikseli
    b = np.where(kucuk, b[si, sj], b)
    k = b > S; Ld, nd = ndimage.label(~k); szd = ndimage.sum(~k, Ld, range(1, nd + 1))
    sec = [i + 1 for i in np.nonzero(szd < 12)[0] if (yakin & (Ld == i + 1)).any()]
    b = np.where(np.isin(Ld, sec), int(kodla(np.array([6.0]))[0]), b)
    # lob ile ada kıyısı arasındaki 1 ile 2 piksellik dikiş kanalları kapanır (boğazlar ada çevresinde, burada değil)
    k = b > S
    kap = ndimage.binary_closing(k, iterations=2) & ~k & ndimage.binary_dilation(burun, iterations=4) \
        & ~ndimage.binary_dilation(ada, iterations=BOGAZ)
    _, (li, lj) = ndimage.distance_transform_edt(~k, return_indices=True)     # en yakın kara
    b = np.where(kap, b[li, lj], b)
    out = G.copy(); out[y0:y1, x0:x1] = b
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[4])
    r = {"kaldirilan_sonradan_kara": int(sonradan.sum()), "eklenen_kara": int(eklenecek.sum()),
         "burun_piksel": int(burun.sum()), "adacik_piksel": int(ada.sum())}
    json.dump(r, open("notlar/burun_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
