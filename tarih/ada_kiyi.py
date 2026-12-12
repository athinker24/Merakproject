"""Ortadaki adanın (6) kıyı çizgisi: sahibin isteğiyle (11 Aralık) ilk taslağın kıyısına (maske.png) döner.

Güncel Merak haritasında adanın batı kolu ve güneydoğu lobu küçük parçalara bölünmüştü, kıyılar her yerde bir iki piksel geri
çekilmişti. Adanın çevresinde (eski maskede en yakın karası 6 olan ve ona 30 pikselden yakın hücreler) kara ve deniz eski
maskeden alınır. Yeni kara geçici bir yükseklik alır (gerçek yükseklik sonraki aşamalarda gelir); denize dönen kara en yakın
deniz pikselinin derinliğini alır. Haritanın geri kalanı değişmez.
İkinci kullanım (12 Aralık): sahibin önceki dışa aktarımı (ESKI) verilirse, sahibin sonradan eklediği kara (ESKI'de deniz, GIRDI'de
kara: yeni adacıklar) denize çevrilmez. Yeni kara geçici 30 m yerine en yakın karanın yüksekliğinin yarısını alır (kıyı işlemi
sonra biçimlendirir).
Kullanım: python3 ada_kiyi.py GIRDI_16k.png CIKTI_16k.png [ESKI_16k.png]
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import kodla, S
import benzer as B
from gercek_merak import kayit

Image.MAX_IMAGE_PIXELS = None
YARICAP = 30          # maske pikseli


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    eski = np.asarray(Image.open("maske.png").convert("L")) > 127
    lab, adlar = B.parca_etiket(*eski.shape)
    ada = lab == adlar.index("6") + 1
    d, (ii, jj) = ndimage.distance_transform_edt(~eski, return_indices=True)
    R = (ada[ii, jj]) & (d <= YARICAP)
    ys, xs = np.nonzero(R)
    ileri, geri = kayit(H, W)
    yk, xk = ileri(np.array([ys.min(), ys.max()], float), np.array([xs.min(), xs.max()], float))
    a0, a1 = int(yk.min()) - 4, int(yk.max()) + 5; b0, b1 = int(xk.min()) - 4, int(xk.max()) + 5
    blok = G[a0:a1, b0:b1].copy()
    Y, X = np.mgrid[a0:a1, b0:b1].astype(np.float64)
    my, mx = geri(Y, X)
    ef = ndimage.gaussian_filter(eski.astype(np.float32), 0.6)
    hedef = ndimage.map_coordinates(ef, [my, mx], order=1) > 0.5
    bolge = ndimage.map_coordinates(R.astype(np.float32), [my, mx], order=0) > 0.5
    kara = blok > S
    yeni_kara = bolge & hedef & ~kara
    yeni_deniz = bolge & ~hedef & kara
    if len(sys.argv) > 3:                                                        # sahibin sonradan eklediği kara kalır
        E = np.asarray(Image.open(sys.argv[3]))[a0:a1, b0:b1] > S
        yeni_deniz &= E
    _, (qi, qj) = ndimage.distance_transform_edt(kara, return_indices=True)     # en yakın deniz pikseli
    blok = np.where(yeni_deniz, blok[qi, qj], blok)
    from merak_birlestir import coz
    _, (ki, kj) = ndimage.distance_transform_edt(~kara, return_indices=True)    # en yakın kara pikseli
    # eski kıyıdan yeni kıyıya doğrusal inen yüzey ve iki ölçekli doku (düz, boş görünmesin)
    yk_kara = (blok > S) | yeni_kara
    ds = ndimage.distance_transform_edt(yk_kara); dl = ndimage.distance_transform_edt(~kara)
    zn = coz(blok[ki, kj])
    rng = np.random.default_rng(11)
    n1 = ndimage.gaussian_filter(rng.standard_normal(blok.shape), 4.0); n1 /= n1.std()
    n2 = ndimage.gaussian_filter(rng.standard_normal(blok.shape), 1.5); n2 /= n2.std()
    # doku: eski kıyıya göre aynalanmış kara dokusu (en yakın kara pikselinin içeri doğru simetriği)
    zb = coz(np.where(kara, G[a0:a1, b0:b1], S)).astype(np.float32)
    hp = zb - ndimage.gaussian_filter(zb, 3.0)
    Y_, X_ = np.mgrid[0:blok.shape[0], 0:blok.shape[1]]
    ry = np.clip(2 * ki - Y_, 0, blok.shape[0] - 1); rx = np.clip(2 * kj - X_, 0, blok.shape[1] - 1)
    tex = np.where(kara[ry, rx], hp[ry, rx], 0.0)
    hk = 5.0 + (zn - 5.0) * ds / np.maximum(ds + dl, 1) * np.clip(1 + 0.3 * n1, 0.3, 1.8)
    hk = np.maximum(hk + tex * np.clip(ds / 4.0, 0, 1) * 0.8, 3.0)
    blok = np.where(yeni_kara, kodla(hk).astype(np.int32), blok)
    out = G.copy(); out[a0:a1, b0:b1] = blok
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    L, n = ndimage.label(np.where(bolge, blok > S, False))
    rapor = {"yeni_kara_16k": int(yeni_kara.sum()), "denize_donen_16k": int(yeni_deniz.sum()), "ada_bolgesi_parca_sayisi": int(n),
             "pencere_16k": [a0, a1, b0, b1]}
    json.dump(rapor, open("notlar/ada_kiyi_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(rapor)


if __name__ == "__main__":
    main()
