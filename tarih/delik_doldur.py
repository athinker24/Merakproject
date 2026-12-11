"""Karaya gömülü küçük su deliklerini (ana okyanusa bağlı olmayan, en çok ESIK piksellik deniz bileşenleri) karaya çevirir
(sahibin isteği: "haritanın çoğu yerinde delikler var"). Delikler sahibin Merak çiziminden gelir (fırça boşlukları); etiketli
haritada koyu çerçeveli noktalar olarak görünür, kıyı işlemi de çevrelerinde çukur açar. Daha büyük kapalı su (göller) kalır.
Yeni kara, delik çevresindeki kara piksellerinin ortanca kodlu değerini alır (çukur kalmasın). Başka piksele dokunulmaz.
Kullanım: python3 delik_doldur.py GIRDI_16K.png CIKTI_16K.png"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import S

Image.MAX_IMAGE_PIXELS = None
ESIK = 50


def main():
    A = np.asarray(Image.open(sys.argv[1])).copy()
    deniz = A <= S
    lab, n = ndimage.label(deniz)
    al = ndimage.sum(deniz, lab, range(1, n + 1))
    ana = int(np.argmax(al)) + 1
    sec = [i + 1 for i, a in enumerate(al) if i + 1 != ana and a <= ESIK]
    delik = np.isin(lab, sec)
    # her deliğe çevresindeki kara halkasının ortancası
    halka = ndimage.binary_dilation(delik, iterations=2) & ~deniz
    lh, _ = ndimage.label(ndimage.binary_dilation(delik, iterations=2))
    yeni = A.copy()
    for sl_i, sl in enumerate(ndimage.find_objects(lh), start=1):
        if sl is None:
            continue
        m = lh[sl] == sl_i
        d = delik[sl] & m
        if not d.any():
            continue
        h = halka[sl] & m
        v = int(np.median(A[sl][h])) if h.any() else int(S + 200)
        blok = yeni[sl]; blok[d] = v; yeni[sl] = blok
    Image.fromarray(yeni).save(sys.argv[2])
    kalan = [int(a) for i, a in enumerate(al) if i + 1 != ana and a > ESIK]
    r = {"delik_sayisi": len(sec), "doldurulan_piksel": int(delik.sum()), "kalan_kapali_su_px": kalan, "esik_px": ESIK}
    json.dump(r, open("notlar/delik_doldur_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(r)


if __name__ == "__main__":
    main()
