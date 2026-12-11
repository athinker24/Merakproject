"""Güneydoğu yarımada ile 3'ün doğu ucu arasındaki halka adanın iç lagününü karaya çevirir (sahibin isteği: "adanın içi boş gibi").
Halka, sahibin Merak çiziminde dolgusuz bir kıyı çizgisi olarak duruyordu. Yalnız pencere içinde, halkanın kapattığı deniz
hücreleri (2 piksellik kapama ile birlikte delik doldurma) karaya döner; yeni kara kodla(30). Başka piksele dokunulmaz.
Kullanım: python3 lagun_doldur.py GIRDI_16K.png CIKTI_16K.png"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import kodla, S

Image.MAX_IMAGE_PIXELS = None
PENCERE = (3620, 3740, 8190, 8310)                      # y0, y1, x0, x1 (16k)


def main():
    A = np.asarray(Image.open(sys.argv[1])).copy()
    y0, y1, x0, x1 = PENCERE
    b = A[y0:y1, x0:x1].astype(np.int64); kara = b > S
    lab, n = ndimage.label(kara)
    # halka: pencerenin ortasına en yakın, pencere kenarına değmeyen bileşen
    kenar = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    adaylar = [i for i in range(1, n + 1) if i not in kenar]
    halka = max(adaylar, key=lambda i: (lab == i).sum())
    h = lab == halka
    dolu = ndimage.binary_fill_holes(ndimage.binary_closing(h, iterations=2))
    yeni = dolu & ~kara
    b = np.where(yeni, int(kodla(np.array([30.0]))[0]), b)
    A[y0:y1, x0:x1] = b.astype(A.dtype)
    Image.fromarray(A).save(sys.argv[2])
    r = {"halka_piksel": int(h.sum()), "yeni_kara_16k": int(yeni.sum()), "pencere": list(PENCERE)}
    json.dump(r, open("notlar/lagun_doldur_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(r)


if __name__ == "__main__":
    main()
