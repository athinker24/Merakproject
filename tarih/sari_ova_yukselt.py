"""Sarı Sıradağları'nın doğusundaki ovanın (Sarı Ön Havzası) ortalama yüksekliğini yükseltir (13 Aralık, atlas oturumunun isteği:
bölgede en soğuk ay 19,5 °C, Köppen eşiği 18 °C; savan (Aw) yerine Cwa için yükseklik +300 ile +600 m).
Bölge: Sarı Sıradağları'nın doğusunun tamamı, Uzun Yarımada'ya (7) kadar (atlasın istediği 7,5 ile 14,5 °K, 11 ile 1,5 °B bunun içinde); yarımada ve dağ duvarı hariç.
Yöntem: bölge olduğu gibi, EŞİT bir toplamsal yükseltiyle kaldırılır (sahip: "genel olarak bütün bölgeyi olduğu gibi sadece eşit şekilde yükseltmeyi dene"; modüleli ve kıyıdan
uzun rampalı ilk sürüm yapay bulundu). Mevcut doku, vadiler ve nehir yatakları aynen korunur. Yalnız kenarlar yumuşak: bölge sınırı, Uzun Yarımada ve dağ duvarı
kenarı ve kıyıdan 100 km'lik kısa rampa (kıyıda uçurum olmasın). Kıyı ve deniz değişmez.
Kullanım: python3 sari_ova_yukselt.py GIRDI_16k.png CIKTI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz, kodla, S
import benzer as B
import dem
from gercek_merak import kayit

Image.MAX_IMAGE_PIXELS = None
PX = 2.46
SX, SY, OX, OY = 0.32269, 0.323025, -542.28, -269.5          # girdi/tektonik/kayit.json: 16k → tuval (4096 × 2048)
LON = (-11.0, -1.5); LAT = (7.5, 14.5)
PENCERE = (3280, 3900, 7560, 8060)
YUKSELTI_M = 600.0                                            # bölge içi tam değer; ortalama yükselti kıyı rampası ve kenarla ~450 m
KIYI_KM = (0.0, 100.0)
DAG_M = (750.0, 1150.0)                                       # yumuşatılmış yükseklik bu aralıkta ise (dağ duvarı) yükselti sıfıra iner
KENAR_PX = 40.0
Y_KUZEY, Y_GUNEY = 3330, 3800
MOD = 0.25
KUTU_A = (30.0, 38.5, 36.5, 40.8); CAPA_A = ((3600, 7900), (38.4, 33.5)); OLCEK_A = 2.0
TAVAN = 5400.0


def tuval(lon, lat):
    return (lon + 180) / 360 * 4096, (90 - lat) / 180 * 2048


def main():
    G = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = G.shape
    y0, y1, x0, x1 = PENCERE
    b = G[y0:y1, x0:x1]; kara = b > S; z = coz(b).astype(np.float64)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
    # bölge dikdörtgeni (16k)
    cx = [(tuval(lo, 0)[0] - OX) / SX for lo in LON]
    cy = [(tuval(0, la)[1] - OY) / SY for la in LAT[::-1]]
    # sahibin isteği: kutu değil, Sarı Sıradağları'nın doğusunun tamamı, Uzun Yarımada'ya kadar; yalnız pencerenin kuzey ve güney uçları yumuşak kapanır
    kutu = ((xx > 7570) & (yy > Y_KUZEY) & (yy < Y_GUNEY)).astype(float)
    kutu = ndimage.gaussian_filter(kutu, KENAR_PX / 2.5)
    lab, adlar = B.parca_etiket(2914, 3808)
    ileri, geri = kayit(H, W)
    my, mx = geri(yy.astype(np.float32), xx.astype(np.float32))
    p7 = ndimage.map_coordinates(lab.astype(np.float32), [my, mx], order=0) == adlar.index("7") + 1
    p7d = ndimage.distance_transform_edt(~p7)
    p7r = np.clip(p7d / 90.0, 0, 1); p7r = p7r * p7r * (3 - 2 * p7r)      # Uzun Yarımada kenarından 90 px'te tam değere açılır
    zk = np.where(kara, z, 0.0)
    zl = ndimage.gaussian_filter(zk, 10.0) / np.maximum(ndimage.gaussian_filter(kara.astype(float), 10.0), 1e-3)
    dag = 1 - np.clip((zl - DAG_M[0]) / (DAG_M[1] - DAG_M[0]), 0, 1)
    dag = ndimage.gaussian_filter(dag, 6.0)
    dk = ndimage.distance_transform_edt(kara) * PX
    kiyi = np.clip((dk - KIYI_KM[0]) / (KIYI_KM[1] - KIYI_KM[0]), 0, 1); kiyi = kiyi * kiyi * (3 - 2 * kiyi)
    w = kutu * dag * kiyi * p7r * kara
    w = ndimage.gaussian_filter(w, 6.0) * kara
    U = YUKSELTI_M * w                                          # eşit yükselti (sahibin isteği: bölge olduğu gibi, eşit şekilde)
    yeni = np.where(kara, np.minimum(z + U, np.maximum(z, TAVAN)), z)
    out = G.copy()
    degisti = kara & (yeni > z + 0.5)
    out[y0:y1, x0:x1] = np.where(degisti, kodla(yeni).astype(np.int32), b)
    Image.fromarray(out.astype(np.uint16)).save(sys.argv[2])
    bol = w > 0.05
    kb = bol & kara
    r = {"kutu_16k_x": [round(c, 1) for c in cx], "kutu_16k_y": [round(c, 1) for c in cy],
         "kara_farki_px": int(((out > S) != (G > S)).sum()), "deniz_degisen_px": int(((G <= S) & (out != G)).sum()),
         "bolge_px": int(kb.sum()),
         "once_ort_ortanca_p5_p95": [round(float(z[kb].mean())), round(float(np.median(z[kb]))), *[round(float(np.percentile(z[kb], q))) for q in (5, 95)]],
         "sonra_ort_ortanca_p5_p95": [round(float(yeni[kb].mean())), round(float(np.median(yeni[kb]))), *[round(float(np.percentile(yeni[kb], q))) for q in (5, 95)]],
         "yukselti_ort_m": round(float((yeni - z)[kb].mean())), "yukselti_maks_m": round(float((yeni - z).max())),
         "yerel_rolyef_degisti_mi_std_m": round(float((ndimage.gaussian_filter(yeni - z, 0.1)[kb]).std()))}
    json.dump(r, open("notlar/sari_ova_yukselt_raporu.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False))


main()
