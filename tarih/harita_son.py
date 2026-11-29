"""Sahibin Merak'taki son haritasından (16 bit, Merak kodlaması) etiketli topografik harita; benzer.ciz ile aynı biçim.

Merak haritası bizim maske çerçevesine (3808 × 2914) geri taşınır: maske → v2 kıta kutusu → v2 dünyası → Merak 8k → 16k
(merak/v2_olcek.json, merak/birlesik_olcek.json). Kara ve deniz (derinlik dahil) Merak haritasından; kıyı yeni haritanınki.
Yağış ve nehirler arazi.py ile bu yeni araziden hesaplanır. Tek piksellik sivri hatalar (3×3 ortancadan 1500 m yüksek) temizlenir.
Kullanım: python3 harita_son.py MERAK_16K.png → cikti/topografya_son.png, cikti/topografya_son_etiketli.png (7616 × 5828)
"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from merak_birlestir import coz
import olaylar as O
import arazi as AR
import benzer as B

Image.MAX_IMAGE_PIXELS = None
# Atlas enlemi (atlas_cikti.py kaydı): maske satırı → atlas tuval satırı = satır·SY + OY, enlem = 90 − tuval·180/2048.
# Üst kenar 60,0°K, alt kenar 7,1°G; atlas gezegeninde bir maske pikseli 0,02303° (yaklaşık 2,56 km).
SY, OY = 0.262088002, 341.325717
MASKE_GEN = 3808


def atlas_enlem(y2000):
    return 90 - (np.asarray(y2000, float) * MASKE_GEN / O.GEN * SY + OY) * 180 / 2048


def atlas_satir(la):
    return ((90 - la) * 2048 / 180 - OY) / SY * O.GEN / MASKE_GEN


O.enlem = atlas_enlem                          # kar çizgisi ve yağış da atlas enlemiyle
KM_PX_ATLAS = SY * 180 / 2048 * 111.2 * MASKE_GEN / O.GEN


def main():
    g = np.asarray(Image.open(sys.argv[1])).astype(np.int32); H, W = g.shape
    m16 = coz(g)
    orta = ndimage.median_filter(m16, 5)
    m16 = np.where((m16 > 0) & (m16 - orta > 1200), orta, m16)
    del g, orta
    v = json.load(open("merak/v2_olcek.json")); c0, r0 = v["kita_kutusu_px"][:2]; ksy, ksx, koy, kox = v["kayit"]
    s, sy, ox, oy = json.load(open("merak/birlesik_olcek.json"))["kayit"]
    kt0 = np.asarray(Image.open("maske.png").convert("L")) > 127
    ny, nx = kt0.shape
    my, mx = np.mgrid[0:ny, 0:nx].astype(np.float64)
    ky, kx = (my - koy) / ksy, (mx - kox) / ksx                 # v2 kıta kutusu
    y8, x8 = (ky + r0 - oy) / sy, (kx + c0 - ox) / s            # Merak 8k
    y16, x16 = (y8 + 0.5) * H / 3859 - 0.5, (x8 + 0.5) * W / 8000 - 0.5
    # bir maske pikseli yaklaşık 0,9 Merak 16k pikseli: örtüşme yok, doğrudan örnekle
    zt = ndimage.map_coordinates(m16, [y16, x16], order=1, mode="nearest").astype(np.float32)
    kt = ndimage.map_coordinates((m16 > 0).astype(np.float32), [y16, x16], order=1, mode="nearest") > 0.5
    zt = np.where(kt, np.maximum(zt, 1.0), np.minimum(zt, -5.0))
    print("kara farkı (eski maske ile)", int((kt ^ kt0).sum()), "en yüksek", round(float(zt.max())))
    del m16, my, mx, ky, kx, y8, x8, y16, x16
    import gc; gc.collect()
    kara = np.asarray(Image.fromarray(kt.astype(np.uint8) * 255).resize((AR.NX, AR.NY), Image.BOX)) > 127
    zg = ndimage.zoom(np.where(kt, zt, 0), (AR.NY / ny, AR.NX / nx), order=1)[:AR.NY, :AR.NX]
    lat = atlas_enlem(AR.RR / AR.G)
    P = AR.yagis(kara, np.where(kara, zg, 0.0), lat)
    Pt = ndimage.zoom(P, (ny / AR.NY, nx / AR.NX), order=1)[:ny, :nx]
    pur = ndimage.gaussian_filter(np.random.default_rng(12).standard_normal(zt.shape), 3.0)
    nh = AR.nehirler(np.where(kt, zt, 0) + 4.0 * pur / pur.std(), kt, Pt, AR.H_M / 2)
    print("nehir parçası", len(nh))
    gol = np.zeros_like(kt)
    OL = 2                                                        # yüksek çözünürlük: 7616 × 5828
    im, _, _ = AR.ciz(zt, kt, Pt, None, gol, OL, AR.H_M / 2, nh, kar_kurak=0.0, kar_bolge=True, kiyi=kt)
    im.save("cikti/topografya_son.png")
    et = B.etiketle(im.copy(), enlem_y=atlas_satir, km_px=KM_PX_ATLAS)
    d = ImageDraw.Draw(et); sc = et.size[0] / O.GEN
    f = ImageFont.truetype(B.YAZI, int(12 * sc))
    # Köprü Kıstağı: Merak 16k (7020, 2920) → maske çerçevesi
    y8k, x8k = (2920 + 0.5) * 3859 / H - 0.5, (7020 + 0.5) * 8000 / W - 0.5
    kyy, kxx = y8k * sy + oy - r0, x8k * s + ox - c0
    k_ = et.size[0] / nx
    d.text(((kxx * ksx + kox) * k_, (kyy * ksy + koy) * k_ + 22 * sc), "Köprü Kıstağı", font=f, fill=(255, 255, 255), anchor="mm",
           stroke_width=max(1, int(2 * sc)), stroke_fill=(0, 0, 0))
    et.save("cikti/topografya_son_etiketli.png")
    np.save("cikti/son_harita_z.npy", zt)


if __name__ == "__main__":
    main()
