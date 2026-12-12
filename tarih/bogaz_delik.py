"""Orta adada (6) iki düzeltme (sahibin isteği, 12 Aralık: "şurası ayrı, ayrıca delikleri de doldur").

1. Güneybatı lob ile doğusundaki kol arasındaki boğaz yeniden açılır. Sahibin dışa aktarımında ve maske.png'de bu boğaz var;
   ada_kiyi.py maskeyi 16k'ya taşırken kayıt burada yaklaşık 8 piksel kaydığı için boğazı karaya çevirmişti. Sahibin işaretlediği
   çizgi boyunca (BOGAZ_EKSEN, ± BOGAZ_YARI px) sahibin dışa aktarımında (HAM) deniz olan her piksel yeniden deniz olur.
2. Delikler: adanın çevresinde dış denize bağlı olmayan bütün deniz parçaları karaya döner. Bir iki piksellik kıyı yarıkları da
   kapanır (açılan boğaz hariç). Dolan yerler çevredeki karanın yalnız karada süzülmüş yüksekliğini alır.
Kullanım: python3 bogaz_delik.py GIRDI_16k.png HAM_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
PENCERE = (2700, 3200, 7280, 7920)                 # y0, y1, x0, x1 (16k): ada ve çevresi
BOGAZ_EKSEN = [(2940, 7514), (2980, 7491), (3019, 7465), (3051, 7456), (3072, 7449)]   # sahibin kırmızı çizgisi
BOGAZ_YARI = 16


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1].copy()
    ham = np.asarray(Image.open(sys.argv[2]))[y0:y1, x0:x1].astype(np.int32)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
    e = np.array(BOGAZ_EKSEN, float); t = np.linspace(0, 1, 300); tt = np.linspace(0, 1, len(e))
    py, px = np.interp(t, tt, e[:, 0]), np.interp(t, tt, e[:, 1])
    d = np.full(yy.shape, 1e9)
    for k in range(len(t)):
        d = np.minimum(d, np.hypot(yy - py[k], xx - px[k]))
    serit = d < BOGAZ_YARI
    ac = serit & (ham <= S) & (b > S)
    b = np.where(ac, ham, b)
    # bağlantı denetimi: boğaz kuzeydeki koydan güney denize bağlı mı
    deniz = b <= S
    L, _ = ndimage.label(deniz & serit)
    kuzey = L[int(e[0, 0] - y0), int(e[0, 1] - x0)]
    guney = L[int(e[-1, 0] - y0), int(e[-1, 1] - x0)]
    # delikler: pencere kenarına değmeyen deniz parçaları
    kara = b > S
    Ld, nd = ndimage.label(~kara)
    kenar = np.unique(np.concatenate([Ld[0], Ld[-1], Ld[:, 0], Ld[:, -1]]))
    sz = ndimage.sum(~kara, Ld, range(1, nd + 1))
    ic = np.setdiff1d(np.arange(1, nd + 1), kenar)
    delik = np.isin(Ld, ic)
    # bir iki piksellik yarıklar (açılan boğazın şeridi hariç)
    yarik = ndimage.binary_closing(kara, iterations=1) & ~kara & ~delik & ~serit
    dol = delik | yarik
    z = coz(b).astype(np.float64)
    w = ndimage.gaussian_filter(kara.astype(np.float64), 4.0)
    v = ndimage.gaussian_filter(np.where(kara, z, 0.0), 4.0)
    zd = np.maximum(v / np.maximum(w, 1e-6), 3.0)
    b = np.where(dol, kodla(zd).astype(np.int32), b)
    out = G.copy(); out[y0:y1, x0:x1] = b
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[3])
    r = {"bogaz_acilan_piksel": int(ac.sum()), "bogaz_bagli": bool(kuzey > 0 and kuzey == guney),
         "doldurulan_delik_sayisi": int(len(ic)), "doldurulan_delik_piksel": int(delik.sum()),
         "en_buyuk_delikler": sorted((int(sz[i - 1]) for i in ic), reverse=True)[:6], "kapanan_yarik_piksel": int(yarik.sum())}
    json.dump(r, open("notlar/bogaz_delik_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
