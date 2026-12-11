"""Tamamen gerçek dünya dokularıyla harita: ilk taslağın (benzer.py karşılıkları) güncel kıyı çizgisiyle yeniden kurulması.

Aşamalar (her biri ayrı çağrılır, ara sonuçlar cikti/ altında):
  taban  GIRDI_16k  : güncel Merak haritasının kara maskesi maske çerçevesine (3808 × 2914) taşınır; benzer.py karşılıkları bu
                      maskeyle, eski tek tip 45 km kıyı rampası kapalı olarak yeniden birleştirilir. Ortadaki ada (6) için Ege
                      yerine Balkan Yarımadası karşılığı (kaynağı neredeyse tamamı kara ve dağlık) kullanılır.
                      Çıktı: cikti/gercek_maske.png, cikti/gercek_taban_z.npy
Sonraki aşamalar kiyi_gercek.py (kıyı biçimlendirmesi) ve gercek_merak.py (yağmur seti, Merak 16k) içindedir.
Kullanım: python3 gercek_harita.py taban GIRDI_16k.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from merak_birlestir import coz
import benzer as B

Image.MAX_IMAGE_PIXELS = None

# Ortadaki ada (6): Ege karşılığı kıyılara ve parmak yarımadalarına oturur, ama kaynağın ortası Ege Denizi olduğu için adanın içi
# alçak dolgu kalıyordu. Kaynağın deniz olduğu yerde dolgu yerine Balkan Yarımadası'nın iç dağları (Rila, Pirin, Rodoplar, Balkan
# Dağları, Kopaonik) bükülmeden, bire bir ölçekte ve döndürülmeden konur; geçiş, kaynaktaki deniz payının yumuşatılmasıyla olur.
# Hedef 2000 px çerçevesi; benzerlik: (hedef x, hedef y, boylam, enlem, açı, ölçek, ayna).
BALKAN = {
    "ad": "Balkan", "kutu": (17.0, 30.0, 39.0, 46.5), "parca": {"6"}, "carpan": 1.1,
    "benzerlik": (790, 780, 23.6, 42.2, 0.0, 1.0, False),
    "bolge": [(540, 640), (950, 640), (960, 1000), (540, 1000)],
}
ADA_CARPAN = 1.1
# Kaynak Sırası'nın güney kolu (sahibin isteği, 11 Aralık): birleşme noktasından dümdüz güneye inmek yerine güneybatıya kıvrılarak
# iç denizin kuzey kıyısına iner (sahibin çizdiği yay). 2000 px çerçevesi. Kafkas dokusu yeni hat boyunca aynı sırayla örneklenir.
KAYNAK_GUNEY_HAT = [(958, 368), (941, 408), (922, 440), (895, 467), (856, 486), (816, 503), (790, 536)]          # Ege kara dokusu da biraz kabartılır (Pindos, Batı Anadolu horstları)


def maske_cercevesi(yol16):
    """Merak 16k haritası → maske çerçevesi (harita_son.py ile aynı kayıt). Döner: kara (bool), yükseklik (m), (y16, x16)."""
    g = np.asarray(Image.open(yol16)).astype(np.int32); H, W = g.shape
    m16 = coz(g)
    v = json.load(open("merak/v2_olcek.json")); c0, r0 = v["kita_kutusu_px"][:2]; ksy, ksx, koy, kox = v["kayit"]
    s, sy, ox, oy = json.load(open("merak/birlesik_olcek.json"))["kayit"]
    kt0 = np.asarray(Image.open("maske.png").convert("L")) > 127
    ny, nx = kt0.shape
    my, mx = np.mgrid[0:ny, 0:nx].astype(np.float64)
    ky, kx = (my - koy) / ksy, (mx - kox) / ksx
    y8, x8 = (ky + r0 - oy) / sy, (kx + c0 - ox) / s
    y16, x16 = (y8 + 0.5) * H / 3859 - 0.5, (x8 + 0.5) * W / 8000 - 0.5
    kt = ndimage.map_coordinates((m16 > 0).astype(np.float32), [y16, x16], order=1, mode="nearest") > 0.5
    zt = ndimage.map_coordinates(m16, [y16, x16], order=1, mode="nearest").astype(np.float32)
    return kt, zt, (y16, x16), (H, W)


def taban(yol16):
    kt, _, _, _ = maske_cercevesi(yol16)
    Image.fromarray(kt.astype(np.uint8) * 255).save("cikti/gercek_maske.png")
    print("kara hücresi", int(kt.sum()), "eski maskeyle fark", int((kt ^ (np.asarray(Image.open("maske.png").convert("L")) > 127)).sum()))
    eski = B.parca_etiket
    def parca_etiket(ny, nx):                      # parçalar eski maskeden; yeni kara en yakın parçaya katılır
        lab, adlar = eski(ny, nx)
        bos = kt & (lab == 0)
        _, (ii, jj) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
        lab = np.where(bos, lab[ii, jj], lab)
        return np.where(kt, lab, 0).astype(lab.dtype), adlar
    B.parca_etiket = parca_etiket
    B.MASKE = "cikti/gercek_maske.png"
    B.KIYI_RAMPA = False
    B.CIKTI_AD = "gercek_taban"
    g = B.SIRT_GUNEY
    eski_kay = np.array([p[2:] for p in g["karsilik"]["nokta"]], float)
    yeni = np.array(KAYNAK_GUNEY_HAT, float)
    t_y = np.r_[0, np.cumsum(np.hypot(*np.diff(yeni, axis=0).T))]; t_y /= t_y[-1]
    t_e = np.linspace(0, 1, len(eski_kay))
    kay = np.stack([np.interp(t_y, t_e, eski_kay[:, 0]), np.interp(t_y, t_e, eski_kay[:, 1])], 1)
    g["cizgi"] = KAYNAK_GUNEY_HAT
    g["karsilik"]["nokta"] = [(float(x), float(y), float(lo), float(la)) for (x, y), (lo, la) in zip(yeni, kay)]
    eski_ornekle = B.ornekle
    def ornekle(k, ny, nx, s, maske_w, kaynaklar, bukme=None):
        z, deniz = eski_ornekle(k, ny, nx, s, maske_w, kaynaklar, bukme)
        if k["ad"] != "Ege":
            return z, deniz
        zb, _ = eski_ornekle(BALKAN, ny, nx, s, maske_w, kaynaklar, None)
        w = np.clip(ndimage.gaussian_filter(deniz.astype(np.float32), 10 * s / 2) * 1.4, 0, 1)   # yaklaşık 20 km geçiş
        w = np.where(maske_w > 1e-3, w, 0)
        print("ada 6: Balkan dokusu alan payı", round(float((w * (maske_w > 0.5)).sum() / max((maske_w > 0.5).sum(), 1)), 3))
        return (z * ADA_CARPAN * (1 - w) + zb * w).astype(np.float32), deniz * 0
    B.ornekle = ornekle
    B.bilesik()


if __name__ == "__main__":
    if sys.argv[1] == "taban":
        taban(sys.argv[2])
