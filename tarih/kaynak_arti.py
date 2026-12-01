"""Kaynak Sırası'nın tamamına sabit bir yükseklik ekler (varsayılan +1000 m); doku bozulmaz.

Yöntem: ekleme yumuşak bir ağırlıkla çarpılmış TOPLAMSAL kaydırmadır (ölçekleme yok), yani ince doku ve yerel eğim aynen kalır.
Ağırlık = (sıranın etrafında koridor) × (süzülmüş yükseklikten gelen yumuşak basamak: yalnız sırtın kendisi; dağlar arasında kalan
alçak vadiler, etekler, çanak tabanı ve ova yok) × (kuzey uçta Çanak Sıraları'na kaynaşırken 0'dan 1'e yükselen rampa) × (kıyıdan içeri 0'dan 1'e yükselen rampa, Kafkas kıyısı
gibi kıyı hemen dik yükselmesin). Eşik sırtı (Kaynak'ın güney ucu, Mor'un batı ucuna kaynaşan) sıranın parçası sayılır.
Kıyı çizgisi ve deniz değişmez. Kullanım: python3 kaynak_arti.py GIRDI_16k.png CIKTI_16k.png [METRE]
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
from merak_birlestir import coz, kodla, S

Image.MAX_IMAGE_PIXELS = None
Y0, Y1, X0, X1 = 1600, 4200, 6300, 9700
KM = 2.5
# sıranın tepe hattı (16k piksel), kuzeyden güneye; son iki nokta kıyı. Eşik sırtı ayrı hat.
KAYNAK = [(8290, 2060), (8215, 2105), (8130, 2190), (8040, 2245), (7960, 2275), (7915, 2310), (7900, 2400), (7895, 2500), (7885, 2570)]
ESIK = [(7930, 2605), (7990, 2585), (8040, 2560), (8090, 2538), (8150, 2522), (8215, 2508), (8270, 2495)]
KORIDOR_PX = (60, 95)           # tam / sıfır ağırlık (16k piksel; 2,5 km)
YUK_ESIK = (1900.0, 2700.0)      # süzülmüş yükseklik: bu aralıkta ağırlık 0'dan 1'e (dağlar arası 1500-2000 m'lik vadiler dışarıda kalır)
KUZEY_RAMPA = 0.22               # hat uzunluğunun bu kadarı boyunca kuzeyden yükselir
KIYI_RAMPA_KM = 40.0


def sm(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def hat_agirlik(cizgi, shape, uc_rampa=0.0, uc_taraf="bas"):
    pts = np.vstack([np.array(cizgi[i], float) + (np.array(cizgi[i + 1], float) - np.array(cizgi[i])) * t
                     for i in range(len(cizgi) - 1) for t in np.linspace(0, 1, 60)[:, None]]) - [X0, Y0]
    yy, xx = np.mgrid[0:shape[0]:2, 0:shape[1]:2]
    d, i = cKDTree(pts).query(np.c_[xx.ravel(), yy.ravel()])
    d = ndimage.zoom(d.reshape(xx.shape), 2, order=1)[:shape[0], :shape[1]]
    t = ndimage.zoom((i / (len(pts) - 1)).reshape(xx.shape), 2, order=1)[:shape[0], :shape[1]]
    w = 1 - sm((d - KORIDOR_PX[0]) / (KORIDOR_PX[1] - KORIDOR_PX[0]))
    if uc_rampa > 0:
        w = w * sm(t / uc_rampa)
    return w


def main():
    g = np.asarray(Image.open(sys.argv[1])).astype(np.int32)
    ARTI = float(sys.argv[3]) if len(sys.argv) > 3 else 1000.0
    E = coz(g[Y0:Y1, X0:X1]); land = E > 0
    Es = ndimage.gaussian_filter(np.where(land, E, 0), 4) / np.maximum(ndimage.gaussian_filter(land.astype(np.float32), 4), 1e-3)
    wy = sm((Es - YUK_ESIK[0]) / (YUK_ESIK[1] - YUK_ESIK[0]))
    w = np.maximum(hat_agirlik(KAYNAK, E.shape, KUZEY_RAMPA), hat_agirlik(ESIK, E.shape))
    w = w * wy
    su = ~land; L, n = ndimage.label(su); sz = ndimage.sum(su, L, range(1, n + 1))
    acik = np.isin(L, np.nonzero(sz >= 5000)[0] + 1)
    dk = ndimage.distance_transform_edt(~acik) * KM
    w = w * sm(dk / KIYI_RAMPA_KM)
    w = ndimage.gaussian_filter(w, 3)                                # ağırlık pürüzsüz: eğim ve doku korunur
    Yeni = np.where(land, E + ARTI * w, E)
    out = g.copy(); blok = out[Y0:Y1, X0:X1]
    ch = land & (w > 1e-3)
    blok[ch] = kodla(np.minimum(Yeni[ch], 7999)).astype(np.int32); out[Y0:Y1, X0:X1] = blok
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    np.save("/tmp/claude-0/-home-user/1cb340b3-df7d-519b-96f4-5170b8cfb37a/scratchpad/kaynak_w.npy", w.astype(np.float32))
    r = {"arti_m": ARTI, "degisen_piksel": int(ch.sum()), "tam_agirlik_piksel": int((w > 0.98).sum()),
         "en_yuksek_once_m": round(float(E[w > 0.5].max())), "en_yuksek_sonra_m": round(float(Yeni[w > 0.5].max())),
         "kara_maskesi_farki": int(((out > S) != (g > S)).sum()), "deniz_degisen": int((out[g <= S] != g[g <= S]).sum())}
    json.dump(r, open("notlar/kaynak_arti_raporu.json", "w"), ensure_ascii=False, indent=1); print(r)


if __name__ == "__main__":
    main()
