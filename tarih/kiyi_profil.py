"""Gerçek dünya kıyı tiplerinin yükseklik profili: kıyıdan uzaklığa göre kara yüksekliği (ortanca, %25, %75).

AWS Terrain Tiles (dem.py). Uzaklık km olarak, Mercator piksel boyu enleme göre düzeltilir. Çıktı: notlar/kiyi_profilleri.json
"""
import json
import numpy as np
from scipy import ndimage
import dem

TIPLER = {
    "fiyort":      ("Norveç batı kıyısı", (4.5, 8.0, 59.0, 63.0)),
    "kalkan":      ("Botni Körfezi, Finlandiya kıyısı", (21.0, 26.0, 60.5, 65.0)),
    "ova":         ("Karadeniz kuzeyi, Ukrayna ovası", (29.5, 37.0, 45.5, 47.5)),
    "arktik":      ("Yamal ve Gıdan, Sibirya Arktik kıyısı", (70.0, 80.0, 67.5, 72.0)),
    "tepe":        ("İskoçya doğu kıyısı", (-4.5, -1.5, 56.0, 58.5)),
    "kafkas":      ("Kafkas Karadeniz kıyısı (Soçi)", (37.5, 41.5, 42.5, 45.0)),
    "konkan":      ("Konkan kıyısı ve Batı Gatlar", (72.5, 74.8, 15.0, 20.0)),
    "volkan":      ("Sumatra batı kıyısı", (98.0, 102.5, -3.0, 2.5)),
    "tihama":      ("Tihama ve Asir, Kızıldeniz kıyısı", (40.0, 44.0, 14.0, 20.0)),
    "kantabria":   ("Kantabria kıyısı", (-6.5, -2.0, 42.8, 43.7)),
    "ria":         ("Galiçya ria kıyısı", (-9.5, -7.0, 42.0, 44.0)),
    "delta":       ("Basra Körfezi başı, Mezopotamya", (46.5, 51.5, 28.5, 31.5)),
    "ege":         ("Mora ve Ege adaları", (21.5, 24.8, 36.3, 38.5)),
    "baja":        ("Aşağı Kaliforniya", (-115.5, -111.0, 26.0, 30.5)),
    "hürmüz":      ("Hürmüz kıyısı, Zagros güney ucu", (54.5, 58.5, 25.5, 27.8)),
}
KUTU_KM = [0, 2, 5, 10, 20, 40, 80, 150]


def profil(kutu, z=7):
    K = dem.Kaynak(*kutu, z=z)
    h = K.h
    kara = h > 0.5
    L, n = ndimage.label(kara); s = ndimage.sum(kara, L, range(1, n + 1)); kara = np.isin(L, np.nonzero(s >= 30)[0] + 1)
    deniz = ~kara
    L, n = ndimage.label(deniz); s = ndimage.sum(deniz, L, range(1, n + 1)); deniz = np.isin(L, np.nonzero(s >= 200)[0] + 1)  # göller deniz sayılmaz
    kara = ~deniz
    lat = np.mean(kutu[2:])
    px = 40075.0 * np.cos(np.radians(lat)) / (256 * 2 ** z)
    d = ndimage.distance_transform_edt(kara) * px
    # kutu kenarına yakın karayı at (kıyı kutunun dışında olabilir)
    kenar = np.zeros_like(kara); m = int(60 / px); kenar[m:-m, m:-m] = True
    out = []
    for a, b in zip(KUTU_KM[:-1], KUTU_KM[1:]):
        sel = kara & kenar & (d > a) & (d <= b)
        if sel.sum() < 30:
            out.append(None); continue
        q = np.percentile(h[sel], [25, 50, 75])
        out.append([round(float(v)) for v in q])
    return out, round(px, 2)


def main():
    sonuc = {"uzaklik_km": KUTU_KM, "tipler": {}}
    for ad, (aciklama, kutu) in TIPLER.items():
        p, px = profil(kutu)
        sonuc["tipler"][ad] = {"kaynak": aciklama, "kutu": kutu, "piksel_km": px, "p25_p50_p75": p}
        print(ad, aciklama, [q[1] if q else None for q in p])
    json.dump(sonuc, open("notlar/kiyi_profilleri.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
