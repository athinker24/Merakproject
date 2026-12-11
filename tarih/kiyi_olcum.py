"""Gerçek kıyıların yükseklik profili ölçümü (AWS Terrain Tiles, terrarium, z8 ≈ 0,45 km/piksel).

Her referans kıyı için: kıyıdan uzaklık kuşaklarında (km) yükseklik yüzdelikleri, kıyı boyunca 2 km içinde 20 m altı kalan
(sahil/ova) kıyı oranı, 200/500/1000 m eşiklerine kıyıdan ulaşma uzaklığı (kıyı boyunca ortanca ve yüzdelikler) ve
iç kesim kabartısı (40 ile 80 km kuşağının 90. yüzdeliği). Kıyı: denize (en büyük deniz bileşeni) komşu kara pikseli.
Kutunun kenarına 15 km'den yakın kıyı noktası sayılmaz; iç tarafa 20 km'den kısa uzanan kıyı hücreleri eşik ölçümüne girmez.
Çıktı: notlar/kiyi_olcum.json. Kullanım: python3 kiyi_olcum.py
"""
import json, math
import numpy as np
from scipy import ndimage
import dem

Z = 8
# ad, tür, (boylam0, boylam1, enlem0, enlem1), açıklama
KIYILAR = [
    ("BigSur", "dag_aktif", (-122.6, -120.4, 35.2, 36.9), "Santa Lucia Sıradağı, Pasifik yanal fay kenarı"),
    ("Dalmaçya", "dag_karst", (15.6, 18.6, 42.5, 44.2), "Dinar Alpleri, Biokovo; batık karst kıyısı ve adalar"),
    ("DoguKaradeniz", "dag_aktif", (39.0, 42.2, 40.2, 41.6), "Doğu Karadeniz Dağları (Kaçkar), dar sahil şeridi"),
    ("Soçi", "dag_aktif", (38.0, 41.2, 42.9, 44.8), "Büyük Kafkas'ın Karadeniz yamacı"),
    ("Toroslar", "dag_aktif", (29.2, 33.2, 35.9, 37.6), "Likya, Antalya ovası ve Alanya kıyısı"),
    ("Ligurya", "dag_aktif", (7.3, 10.3, 43.6, 45.0), "Ligurya Alpleri ve Apenin, Riviera"),
    ("Atakama", "dag_aktif", (-71.3, -69.0, -25.5, -20.5), "Kıyı Kordilleri ve kıyı yarı; hiper kurak"),
    ("TayvanDogu", "dag_aktif", (120.6, 122.2, 22.3, 24.9), "Merkez Dağları doğu yamacı, çarpışma kıyısı"),
    ("YZBatiKiyi", "dag_aktif", (168.6, 172.2, -44.4, -41.8), "Güney Alpler batı yamacı, Alp Fayı; dar ova"),
    ("NorvecFiyort", "fiyort", (4.2, 8.6, 60.3, 62.3), "Sognefjord ve Nordfjord, buzul kıyısı ve strandflat"),
    ("Lubnan", "dag_aktif", (34.8, 36.7, 32.9, 34.8), "Lübnan Dağı, dar kıyı şeridi"),
    ("Korsika", "dag_ada", (8.3, 9.8, 41.2, 43.1), "Dağlık ada, ria tipi batı kıyısı"),
    ("Girit", "dag_ada", (23.3, 26.5, 34.7, 35.8), "Dağlık ada, Helen yayı"),
    ("Cukurova", "delta_dag", (33.8, 36.6, 36.2, 37.8), "Seyhan ve Ceyhan deltası, Toroslar arkada"),
    ("Kolhis", "ova_dag", (40.9, 43.2, 41.3, 43.3), "Kafkasların arasında üçgen alçak ova (ön ülke havzası)"),
    ("KuzeyKarolina", "ova_pasif", (-80.5, -75.3, 33.6, 37.0), "Atlantik Kıyı Ovası, edilgen kenar"),
    ("Teksas", "ova_pasif", (-98.4, -93.6, 26.9, 31.0), "Meksika Körfezi kıyı ovası, set adaları"),
    ("PoDeltasi", "delta_ova", (11.2, 13.8, 43.8, 46.0), "Po ovası ve deltası, Apenin güneyde"),
    ("Bretanya", "ria_alcak", (-5.2, -1.4, 47.2, 49.0), "Alçak masif üstünde ria kıyısı"),
]
KUSAK = [(0, 1), (1, 2), (2, 5), (5, 10), (10, 20), (20, 40), (40, 80)]


def olc(ad, tur, kutu):
    lon0, lon1, lat0, lat1 = kutu
    K = dem.Kaynak(lon0, lon1, lat0, lat1, z=Z)
    h = K.h
    ny, nx = h.shape
    # piksel boyu (km): Web Mercator, kutunun orta enleminde
    lat_c = (lat0 + lat1) / 2
    px_km = 40075.0 * math.cos(math.radians(lat_c)) / (2 ** Z * 256)
    deniz = h <= 0
    L, n = ndimage.label(deniz)
    if n == 0:
        return None
    buyuk = np.argmax(ndimage.sum(deniz, L, range(1, n + 1))) + 1
    acik = L == buyuk
    kara = ~acik
    d = ndimage.distance_transform_edt(kara) * px_km            # kıyıdan uzaklık (km), karada
    kiyi = kara & ndimage.binary_dilation(acik)
    # kutunun kenarına yakın noktaları at; ayrıca kutu ölçüsünü sınırla (mozaik kutudan geniştir)
    yy, xx = np.mgrid[0:ny, 0:nx]
    xm0, ym1 = dem.merc(lon0, lat0, Z); xm1, ym0 = dem.merc(lon1, lat1, Z)
    gx = K.tx0 * 256 + xx; gy = K.ty0 * 256 + yy
    ic = (gx >= xm0) & (gx <= xm1) & (gy >= ym0) & (gy <= ym1)
    kenar = np.minimum.reduce([gx - xm0, xm1 - gx, gy - ym0, ym1 - gy]) * px_km
    gecerli = ic & (kenar > 10)
    r = {"tur": tur, "kutu": kutu, "piksel_km": round(px_km, 3), "kusak": {}}
    for a, b in KUSAK:
        m = kara & gecerli & (d > a) & (d <= b) & (h > -50)
        if m.sum() < 50:
            continue
        r["kusak"][f"{a}-{b}"] = np.percentile(h[m], [10, 25, 50, 75, 90]).round().astype(int).tolist()
    # kıyı noktası başına: en yakın kıyıya göre Voronoi (karada), eşik ulaşma uzaklığı
    _, (iy, ix) = ndimage.distance_transform_edt(~kiyi, return_indices=True)
    kid = iy * nx + ix
    kn = np.flatnonzero((kiyi & gecerli & (kenar > 15)).ravel())
    if len(kn) < 20:
        return r
    sec = (kara & gecerli).ravel() & (d.ravel() <= 80)
    kd = kid.ravel()[sec]; hd = h.ravel()[sec]; dd = d.ravel()[sec]
    sira = np.argsort(kd, kind="stable"); kd, hd, dd = kd[sira], hd[sira], dd[sira]
    bas = np.searchsorted(kd, kn); son = np.searchsorted(kd, kn, side="right")
    esik = {200: [], 500: [], 1000: []}
    sahil = []; tepe20 = []
    for b0, b1 in zip(bas, son):
        if b1 - b0 < 5:
            continue
        hh, ddd = hd[b0:b1], dd[b0:b1]
        if ddd.max() < 20:
            continue
        sahil.append(np.percentile(hh[ddd <= 2.0], 50) < 20 if (ddd <= 2.0).any() else False)
        tepe20.append(hh[ddd <= 20].max() if (ddd <= 20).any() else 0)
        for e in esik:
            u = ddd[hh >= e]
            esik[e].append(u.min() if len(u) else np.nan)
    if len(sahil) < 10:
        return r
    r["kiyi_noktasi"] = len(sahil)
    r["sahil_orani_2km_20m"] = round(float(np.mean(sahil)), 3)
    r["kiyi_20km_icinde_en_yuksek_p50"] = round(float(np.median(tepe20)))
    for e, v in esik.items():
        v = np.array(v, float)
        r[f"esik_{e}m_km"] = {"ulasan_oran": round(float(np.isfinite(v).mean()), 3),
                              "p25_p50_p75": [round(float(x), 1) for x in np.nanpercentile(v, [25, 50, 75])] if np.isfinite(v).any() else None}
    m = kara & gecerli & (d > 40) & (d <= 80)
    r["ic_kabarti_p90"] = round(float(np.percentile(h[m], 90))) if m.sum() > 50 else None
    return r


def main():
    out = {}
    for ad, tur, kutu, acik in KIYILAR:
        try:
            r = olc(ad, tur, kutu)
        except Exception as e:                      # karo inmezse kıyıyı atla, nedenini yaz
            r = {"hata": str(e)}
        if r is not None:
            r["aciklama"] = acik
        out[ad] = r
        print(ad, json.dumps({k: v for k, v in (r or {}).items() if k not in ("kusak", "kutu")}, ensure_ascii=False), flush=True)
    json.dump(out, open("notlar/kiyi_olcum.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
