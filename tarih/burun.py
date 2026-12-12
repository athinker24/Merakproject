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
# Sahibin işaretleriyle sırası: (1) uzun burun "çok sivri"; (2) "aradaki denizi kapatıp geçiş boğazları oluşturacak bir ada";
# (3) köşe "adanın şekline uygun" olsun; (4) "şu sıranın devamı gibi olsa"; (5) "bu onun devamı gibi gözükmüyor";
# (6) "hâlâ bıçakla kesilmiş gibi": boğazın iki yakası INCELME_PX boyunca burun gibi incelir, boğaz verev ve daha geniş.
# Son biçim: köşedeki sıranın güneybatı ucundan güneye tek bir sırt çizilir (aynı genişlik, aynı doku), sonra bu sırt dar ve kıvrık
# bir boğazla kesilir; sırt boğaza doğru eğer gibi alçalır ve öbür yanda yeniden yükselir. Güney parça (ada) ile güneydeki çıkıntı
# arasında da en az BOGAZ px boğaz kalır.
EKSEN = [(3046, 7410, 11.0), (3058, 7404, 10.0), (3070, 7401, 9.0), (3082, 7401, 8.5), (3088, 7400, 8.0), (3094, 7396, 7.0),
         (3100, 7394, 5.5), (3107, 7391, 3.0)]                     # (y, x, yarı genişlik px); önceki dışa aktarımdaki dar dili içine alır
KANAL = (3077.5, 7400.0)                         # boğazın sırtı kestiği nokta
KANAL_YARI = 2.3                                 # px; boğaz genişliği yaklaşık 2 × 2,3 × 2,46 ≈ 11 km
KANAL_VEREV = 0.2                               # boğaz eksene dik değil, verev
INCELME_PX = (11.0, 14.0)                         # boğaza doğru incelme boyu: kuzey (lob), güney (ada), px
INCELME_UC = 0.28                                # boğaz kıyısında kalan genişlik payı
SIRA_KAYMA = (-50, 20)                           # yükseklik kaynağı (y + dy, x + dx): sıranın güneybatı ucundaki sırt çizgisi
SIRA_OLCEK = 1.0
BOGAZ = 3                                        # güneydeki çıkıntıyla arasındaki en dar boğaz, px
DORUK_M = 190.0


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    E = np.asarray(Image.open(sys.argv[2])) > S
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1].copy(); kara = b > S; eski = E[y0:y1, x0:x1]
    ham = np.asarray(Image.open(sys.argv[3]))[y0:y1, x0:x1] > S
    sonradan = kara & ~eski & ham                                       # yalnız sahibin eklediği (ada kıyısı onarımı değil)
    sonradan[:, 7406 - x0:] = False                                  # adanın batı kıyısının doğusuna dokunulmaz
    sonradan[3062 - y0:, 7406 - x0:7414 - x0] = (kara & ~eski & ham)[3062 - y0:, 7406 - x0:7414 - x0]   # sarkan lobun kalıntısı
    sonradan[3090 - y0:, :] = False                                  # güneydeki çıkıntı (alttaki parça) kalır
    # sonradan eklenen ama ana adaya değmeyen ya da yumru olan her şey kalkar
    _, (qi, qj) = ndimage.distance_transform_edt(kara & ~sonradan, return_indices=True)
    _, (di, dj) = ndimage.distance_transform_edt(kara, return_indices=True)     # en yakın deniz
    b = np.where(sonradan, b[di, dj], b)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
    e = np.array(EKSEN)
    t = np.linspace(0, 1, 400); tt = np.linspace(0, 1, len(e))
    py, px, pw = (np.interp(t, tt, e[:, k]) for k in range(3))
    yay = np.concatenate([[0], np.cumsum(np.hypot(np.diff(py), np.diff(px)))])          # eksen boyunca uzunluk, px
    d = np.full(yy.shape, 1e9); w = np.ones(yy.shape); s = np.zeros(yy.shape); a = np.zeros(yy.shape)
    for k in range(len(t)):
        dk = np.hypot(yy - py[k], xx - px[k]); m = dk < d
        d = np.where(m, dk, d); w = np.where(m, pw[k], w); s = np.where(m, t[k], s); a = np.where(m, yay[k], a)
    a0 = yay[np.argmin(np.hypot(py - KANAL[0], px - KANAL[1]))]
    rng = np.random.default_rng(5)
    nz = ndimage.gaussian_filter(rng.standard_normal(yy.shape), 1.6); nz /= nz.std()
    nm = ndimage.gaussian_filter(rng.standard_normal(yy.shape), 2.5); nm /= nm.std()
    nb = ndimage.gaussian_filter(rng.standard_normal(yy.shape), 4.0); nb /= nb.std()
    # boğaza doğru iki yan da burun gibi incelir (12 Aralık, "hâlâ bıçakla kesilmiş gibi": geniş sırtın dik kesilmesi
    # iki düz, paralel kıyı bırakıyordu). Kuzeyde uzun, güneyde kısa incelme; boğaz verev.
    ak0 = a - a0 + 1.5 * np.clip(nb, -2, 2) + KANAL_VEREV * (xx - KANAL[1])
    L_ = np.where(ak0 < 0, INCELME_PX[0], INCELME_PX[1]) * (1 + 0.25 * np.clip(nm, -2, 2))
    q = np.clip(np.abs(ak0) / L_, 0, 1)
    w = w * (INCELME_UC + (1 - INCELME_UC) * q * q * (3 - 2 * q))
    sirt = d < w * (1 + 0.15 * np.clip(nz, -2, 2) + 0.28 * np.clip(nm, -2, 2) + 0.15 * np.clip(nb, -2, 2))
    sirt = ndimage.binary_opening(sirt, iterations=1)
    # boğaz: sırtı eksene dik kesen, kıvrık kanal
    ak = ak0
    kanal = (np.abs(ak) < KANAL_YARI * (1 + 0.2 * np.clip(nm, -2, 2))) & (d < w * 2.2)
    burun = sirt & (ak < 0) & ~kanal
    ada = sirt & (ak > 0) & ~kanal
    obur = (b > S) & ~sonradan & ~sirt
    obur[:3075 - y0, :] = False                                                            # yalnız güneydeki çıkıntı
    ada &= ndimage.distance_transform_edt(~obur) > BOGAZ + 0.5 + 0.8 * np.clip(nb, 0, 2)
    ada = ndimage.binary_opening(ada, iterations=1)
    yeni = burun | ada
    # yükseklik: sıranın kendi yüksekliği eksen boyunca kaydırılarak; uca doğru alçalır, kıyıya iner, boğaza doğru eğer olur
    ky, kx = SIRA_KAYMA
    Zs = coz(G[y0 + ky:y1 + ky, x0 + kx:x1 + kx]).astype(np.float64)
    kenar = np.clip(1 - d / np.maximum(w, 1), 0, 1)
    eyer = np.clip(np.abs(ak) / 8.0, 0.25, 1) ** 0.7
    h = np.maximum(SIRA_OLCEK * Zs * (1 - 0.35 * s), DORUK_M * 0.5 * kenar) * np.clip(kenar * 1.3, 0, 1) ** 1.5 * eyer
    h = np.maximum(h, 4.0)
    eklenecek = yeni & ~(b > S)
    b = np.where(eklenecek, kodla(h).astype(np.int32), b)
    # kanal deniz olur (önceki dışa aktarımdaki dil kanala uzanıyorsa o da)
    _, (di, dj) = ndimage.distance_transform_edt(b > S, return_indices=True)
    kanal_deniz = kanal & (b > S) & (d < w * 1.6)
    b = np.where(kanal_deniz, b[di, dj], b)
    b = np.where(kanal_deniz & (b > S), S - 400, b)
    # sırt üstündeki mevcut kara alçaksa sırt yüksekliğine çıkar (geçiş)
    z = coz(b); ust = yeni & (b > S) & (z < h)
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
        & ~ndimage.binary_dilation(ada | kanal, iterations=BOGAZ)
    _, (li, lj) = ndimage.distance_transform_edt(~k, return_indices=True)     # en yakın kara
    b = np.where(kap, b[li, lj], b)
    out = G.copy(); out[y0:y1, x0:x1] = b
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[4])
    r = {"kaldirilan_sonradan_kara": int(sonradan.sum()), "eklenen_kara": int(eklenecek.sum()),
         "burun_piksel": int(burun.sum()), "adacik_piksel": int(ada.sum()), "kanal_piksel": int(kanal_deniz.sum())}
    json.dump(r, open("notlar/burun_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
