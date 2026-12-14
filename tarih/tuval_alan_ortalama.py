"""Atlas tuvalini (4096 x 2048, 16 bit) 16k ana haritadan yeniden üretir: her tuval pikseli, 16k'da kapladığı alanın GERÇEK ALAN ORTALAMASI (metreyle).
(14 Aralık, atlas oturumunun isteği: atlas iklimi tuvalden hesaplıyor, ince ayrıntıyı 16k'dan alıyor; tuval alan ortalamasıyla uyuşmalı.)

Yöntem:
1. 16k gri → metre: Merak eğrisi (merak_birlestir.coz). Kara: m = 8000 · ((g − 14642) / 50893)², deniz: m = −6840 · (1 − g / 14642)^(1 / 0,607).
   Ortalama griyle değil METREYLE alınır. 16k AYNEN alınır: tek piksellik 8000 m'lik zirve pikselleri dahil (SIVRI_TEMIZLE=1 ile eski atlas_ana temizliği: 3×3 ortancadan 1500 m'den fazla yüksek pikseller ortancaya iner).
2. Kayıt (sabit, değişmez): tuval sütunu = -541.31 + 0.322635 · X, satırı = -269.93 + 0.3232725 · Y (X, Y 16k piksel indeksi, piksel merkezi).
   Tuval pikselinin ayak izi, merkezi etrafında 1/0,322635 × 1/0,3232725 (≈ 3,10 × 3,09) 16k pikselidir; kesirli kapsama integral görüntüyle tam hesaplanır.
3. Kara/deniz: ayak izinin en az yarısı kara olan tuval pikseli kara. Karada ortalama YALNIZ kara piksellerinin metre ortalamasıdır (kıyı pikseli denizin negatif
   derinliğiyle çekilmez). Adacıklar (16k'da 15 ile 5000 piksellik kara parçaları; sahibin 12 Aralık isteği "atlasa çıkacak şekilde") yarı kuralıyla kaybolsa da
   kendi tuval pikselini kara olarak korur. Deniz pikselleri eski tuvalden aynen; yeni denize dönen eski kara deniz seviyesinin 400 gri altına iner (atlas_ana.py ile aynı).
4. Kodlama doğrusal: değer = 11934 + m / EN_YUKSEK · (65535 − 11934); EN_YUKSEK tuvaldeki en parlak pikselin metresi (0,1 m yukarı yuvarlanmış), o piksel 65535.
Kullanım: python3 tuval_alan_ortalama.py ANA_16K.png ESKI_TUVAL.png CIKTI_DIZINI
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, S

Image.MAX_IMAGE_PIXELS = None
OX, SX = -541.31, 0.322635
OY, SY = -269.93, 0.3232725
DENIZ = 11934.0
ESKI_ADACIK = (15, 5000)
SIVRI_TEMIZLE = os.environ.get("SIVRI_TEMIZLE", "0") == "1"       # varsayılan: 16k aynen (sahibin 8000 m'lik zirve pikselleri dahil)


def uret(ana_yol, eski_tuval, cik):
    os.makedirs(cik, exist_ok=True)
    A = np.asarray(Image.open(ana_yol)).astype(np.int32); H, W = A.shape
    kara = A > S
    m = coz(A).astype(np.float32)
    orta = ndimage.median_filter(m, 3)
    sivri = kara & (m - orta > 1500)
    n_sivri = int(sivri.sum())
    if SIVRI_TEMIZLE:
        m = np.where(sivri, orta, m)
    del orta
    old = np.asarray(eski_tuval).astype(np.float64) if not isinstance(eski_tuval, str) else np.asarray(Image.open(eski_tuval)).astype(np.float64)
    TH, TW = old.shape
    hx, hy = 0.5 / SX, 0.5 / SY                                  # ayak izi yarı genişliği (16k piksel)
    cx = (np.arange(TW) - OX) / SX + 0.5; cy = (np.arange(TH) - OY) / SY + 0.5       # kenar koordinatında merkez
    x0e, x1e = cx - hx, cx + hx; y0e, y1e = cy - hy, cy + hy
    iç_x = (x0e >= 0) & (x1e <= W); iç_y = (y0e >= 0) & (y1e <= H)
    # kırpma kutusu
    xa = int(np.floor(x0e[iç_x].min())); xb = int(np.ceil(x1e[iç_x].max())) + 1
    ya = int(np.floor(y0e[iç_y].min())); yb = int(np.ceil(y1e[iç_y].max())) + 1
    xa, ya = max(xa, 0), max(ya, 0); xb, yb = min(xb, W), min(yb, H)
    kk = kara[ya:yb, xa:xb]; mm = np.where(kk, m[ya:yb, xa:xb], 0.0)
    def integral(a):
        I = np.zeros((a.shape[0] + 1, a.shape[1] + 1), np.float64)
        np.cumsum(np.cumsum(a, axis=0, dtype=np.float64), axis=1, out=I[1:, 1:]); return I
    IM = integral(mm); IN = integral(kk.astype(np.float64)); del mm
    def kutu(I, ya_, yb_, xa_, xb_):
        # kesirli kenarlı dikdörtgen toplamı: I bilineer (kesirli koordinatta tam)
        def f(Y, X):
            Y = np.clip(Y - ya, 0, I.shape[0] - 1); X = np.clip(X - xa, 0, I.shape[1] - 1)
            return ndimage.map_coordinates(I, [Y, X], order=1, mode="nearest")
        return f(yb_, xb_) - f(ya_, xb_) - f(yb_, xa_) + f(ya_, xa_)
    YY0, XX0 = np.meshgrid(y0e, x0e, indexing="ij"); YY1, XX1 = np.meshgrid(y1e, x1e, indexing="ij")
    topla = kutu(IM, YY0, YY1, XX0, XX1); say = kutu(IN, YY0, YY1, XX0, XX1)
    alan = (2 * hx) * (2 * hy)
    icerde = (iç_y[:, None] & iç_x[None, :])
    frac = np.where(icerde, say / alan, 0.0)
    ort = np.where(say > 1e-6, topla / np.maximum(say, 1e-6), 0.0)
    kara_t = icerde & (frac >= 0.5)
    # adacıklar
    Lk, nk = ndimage.label(kara); szk = ndimage.sum(kara, Lk, range(1, nk + 1))
    kucuk = np.nonzero((szk >= ESKI_ADACIK[0]) & (szk <= ESKI_ADACIK[1]))[0] + 1
    iy, ix = np.nonzero(np.isin(Lk, kucuk)); del Lk
    tr = np.round(iy * SY + OY).astype(int); tc = np.round(ix * SX + OX).astype(int)
    ok = (tr >= 0) & (tr < TH) & (tc >= 0) & (tc < TW)
    adacik = np.zeros((TH, TW), bool); adacik[tr[ok], tc[ok]] = True
    adacik &= icerde & (say > 1e-6)
    yeni_kara = kara_t | adacik
    eski_kara = old >= DENIZ
    h = np.where(yeni_kara, ort, 0.0)
    h = np.maximum(h, 0.0)
    # kapsama dışı yeni kara yok (tuval 16k içinde); dışarıda eski tuval
    en = float(np.ceil(h[yeni_kara].max() * 10) / 10)
    out = old.copy()
    v = DENIZ + np.clip(h / en, 0, 1) * (65535 - DENIZ)
    out[yeni_kara] = np.maximum(np.round(v[yeni_kara]), DENIZ + 1)
    batan = eski_kara & ~yeni_kara & icerde
    out[batan] = DENIZ - 400
    i = np.unravel_index(np.where(yeni_kara, h, -1).argmax(), h.shape); out[i] = 65535
    out = out.astype(np.uint16)
    Image.fromarray(out).save(f"{cik}/dunyam_heightmap.png")
    cikan = yeni_kara & ~eski_kara
    ak = h[yeni_kara]
    ozet = dict(en_yuksek_m=en, en_yuksek_tuval_piksel_satir_sutun=[int(i[0]), int(i[1])], kara_hucresi=int(yeni_kara.sum()), denizden_karaya=int(cikan.sum()),
                karadan_denize=int(batan.sum()), adacik_pikseli=int((adacik & ~kara_t).sum()), sivri_hata_pikseli_sayilan=n_sivri, sivri_temizlendi=SIVRI_TEMIZLE,
                kara_yuksekligi_p10_p50_p90=np.percentile(ak, [10, 50, 90]).round().tolist(),
                kayit=dict(ox=OX, sx=SX, oy=OY, sy=SY), kodlama="değer = 11934 + m / en_yuksek_m × (65535 − 11934)")
    return out, h, yeni_kara, ozet


def metre(out, en):
    return np.where(out >= DENIZ, (out.astype(np.float64) - DENIZ) / (65535 - DENIZ) * en, np.nan)


if __name__ == "__main__":
    out, h, kara_t, oz = uret(sys.argv[1], sys.argv[2], sys.argv[3])
    json.dump(oz, open(f"{sys.argv[3]}/tuval_ozet.json", "w"), ensure_ascii=False, indent=1); print(oz)
