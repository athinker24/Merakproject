"""atlas_tektonik_son/ çıktılarını denetler, sonucu atlas_tektonik_son/denetim.json'a yazar.
Kullanım: python3 tektonik_denetim.py"""
import json, collections
import numpy as np
from PIL import Image
import olaylar as O

CIK = "atlas_tektonik_son"


def main():
    D = {}; sorun = []
    S = np.array(Image.open(f"{CIK}/bloklar/alt_bloklar_8k.png")); P = np.array(Image.open(f"{CIK}/bloklar/parcalar_8k.png"))
    bl = json.load(open(f"{CIK}/bloklar/bloklar.json"))["bloklar"]
    kim = [b["kimlik"] for b in bl]
    D["blok_sayisi"] = len(bl)
    D["kimlikler_tekil"] = len(kim) == len(set(kim))
    if not D["kimlikler_tekil"]: sorun.append("blok kimliği yineleniyor")
    # alt bloklar parçayı tam kaplıyor mu
    D["kara_px_parca"] = int((P > 0).sum()); D["kara_px_alt_blok"] = int((S > 0).sum())
    D["alt_blok_parca_esit"] = bool(((P > 0) == (S > 0)).all())
    if not D["alt_blok_parca_esit"]: sorun.append("alt blok kara maskesi parça maskesiyle aynı değil")
    rast = sorted(int(k) for k in np.unique(S[S > 0]))
    D["rasterde_olup_belgede_olmayan"] = [k for k in rast if k not in kim]
    D["belgede_olup_rasterde_olmayan"] = [k for k in kim if k not in rast]
    sem = {v["kimlik"] for v in O.SEMATIK_BLOKLAR.values()}
    if D["rasterde_olup_belgede_olmayan"]: sorun.append("rasterde belgesiz blok")
    if set(D["belgede_olup_rasterde_olmayan"]) - sem: sorun.append("belgede olup rasterde olmayan (şematik dışı) blok")
    # her alt blok tek bir parçada mı
    ust = {}
    for k in rast:
        u, c = np.unique(P[S == k], return_counts=True); ust[k] = {int(a): int(b) for a, b in zip(u, c)}
    D["alt_blok_ust_parca_px"] = ust
    cok = [k for k, v in ust.items() if len(v) > 1]
    if cok: sorun.append(f"birden çok parçaya taşan alt blok: {cok}")
    # küresel levha rasteri
    L = np.array(Image.open(f"{CIK}/bugun/levha_kimlik_tuval.png"))
    lev = json.load(open(f"{CIK}/bugun/levhalar.json"))["levhalar"]
    lk = sorted(v["kimlik"] for v in lev.values())
    D["levha_sayisi"] = len(lk); D["tuval_boyut"] = list(L.shape)
    D["tuval_sifir_px"] = int((L == 0).sum())
    D["tuvalde_olup_belgede_olmayan_levha"] = sorted(set(int(x) for x in np.unique(L)) - set(lk))
    D["belgede_olup_tuvalde_olmayan_levha"] = sorted(set(lk) - set(int(x) for x in np.unique(L)))
    if D["tuval_sifir_px"]: sorun.append("tuvalde levhasız piksel")
    # tohumlar kendi levhalarında mı
    yanlis_t = []
    for ad, v in lev.items():
        la, lo = v["tohum_enlem_boylam"]; r = min(L.shape[0] - 1, int((90 - la) / 180 * L.shape[0])); c = int((lo + 180) / 360 * L.shape[1]) % L.shape[1]
        if L[r, c] != v["kimlik"]: yanlis_t.append((ad, int(L[r, c])))
    D["tohumu_baska_levhada"] = yanlis_t
    if yanlis_t: sorun.append(f"tohumu başka levhaya düşen: {yanlis_t}")
    # hendekler: üst levhanın karasından sınıra uzaklık (km), tektonik_son.py'nin ölçümü
    D["hendek_kiyi_uzakligi_km"] = json.load(open(f"{CIK}/bugun/hendek_olcum.json"))
    for k, v in D["hendek_kiyi_uzakligi_km"].items():
        if v["kiyi_karsisi"]["p50"] > 250: sorun.append(f"{k}: kıyı karşısı hendek ortanca {v['kiyi_karsisi']['p50']} km")
    if D["tuvalde_olup_belgede_olmayan_levha"] or D["belgede_olup_tuvalde_olmayan_levha"]: sorun.append("tuval ile levhalar.json uyuşmuyor")
    # 8k levha kimliği: kara parçaları kıta levhalarında
    L8 = np.array(Image.open(f"{CIK}/bugun/levha_kimlik_8k.png"))
    D["levha8k_sifir_px"] = int((L8 == 0).sum())
    kara_lev = collections.Counter(L8[P > 0].tolist())
    D["levha8k_kara_dagilimi"] = {int(k): int(v) for k, v in kara_lev.items()}
    yanlis = {k: v for k, v in kara_lev.items() if k not in (1, 2, 3, 4, 5, 12)}
    if yanlis: sorun.append(f"8k kara pikseli okyanus levhasında: {yanlis}")
    # okyanus tabanı yaşı
    Y = np.array(Image.open(f"{CIK}/bugun/okyanus_tabani_yasi_tuval.png"))
    D["taban_yasi_kod_px"] = {"255_kita": int((Y == 255).sum()), "254_batik_kita": int((Y == 254).sum()), "253": int((Y == 253).sum()),
                              "okyanus": int((Y < 253).sum()), "okyanus_en_yasli_my": int(Y[Y < 253].max())}
    # sınırlar ve Bird uyumu
    sn = json.load(open(f"{CIK}/bugun/sinirlar.json"))
    D["sinir_sayisi"] = len(sn)
    D["sinir_uyum"] = [dict(levhalar=s["levhalar"], uzunluk_km=s["uzunluk_km"], tur=s["tur"], uyum=s.get("uyum")) for s in sn]
    dus = [s["levhalar"] for s in sn if s.get("uyum") is not None and s["uyum"] < 0.6]
    D["uyum_0_6_alti"] = dus
    D["niyetsiz_sinir"] = [s["levhalar"] for s in sn if s.get("amaclanan") is None]
    u = [s["uyum"] for s in sn if s.get("uyum") is not None]; w = [s["uzunluk_km"] for s in sn if s.get("uyum") is not None]
    D["uyum_uzunluk_agirlikli"] = round(float(np.average(u, weights=w)), 3)
    # geçmiş
    g = json.load(open(f"{CIK}/gecmis/gecmis.geojson"))["features"]
    yas = sorted({f["properties"]["yas_myo"] for f in g})
    D["gecmis_yas_sayisi"] = len(yas); D["gecmis_oge"] = dict(collections.Counter(f["properties"]["tur"] for f in g))
    kutup = []
    for f in g:
        if f["properties"]["tur"] != "blok": continue
        c = np.array(f["geometry"]["coordinates"][0]); lo = c[:, 0]
        if np.abs(np.diff(lo)).max() > 180: kutup.append((f["properties"]["anahtar"], f["properties"]["yas_myo"]))
    D["gecmis_tarih_cizgisini_kesen_blok"] = sorted(set(kutup))[:40]
    if kutup: sorun.append(f"geçmişte tarih çizgisini kesen {len(kutup)} blok çokgeni (çizimde sarmayı kır)")
    # bugün her blok var mı, doğumundan eskide yok mu
    var = collections.defaultdict(set)
    for f in g:
        if f["properties"]["tur"] == "blok": var[f["properties"]["anahtar"]].add(f["properties"]["yas_myo"])
    D["bugun_eksik_blok"] = [b["anahtar"] for b in bl if 0 not in var[b["anahtar"]]]
    D["dogumundan_eski_yasta_gorunen"] = [b["anahtar"] for b in bl if b["dogum_myo"] and max(var[b["anahtar"]], default=0) > b["dogum_myo"]]
    if D["bugun_eksik_blok"]: sorun.append("bugün çizilmeyen blok")
    if D["dogumundan_eski_yasta_gorunen"]: sorun.append("doğumundan eski yaşta görünen blok")
    # olaylar: dönem aralığı ve blok doğumlarının olay dayanağı
    disari = []; yaslar = set()
    for d in O.DONEMLER:
        a, b = d["aralik"]
        for o in d["olaylar"]:
            yaslar.add(o[0])
            if not (min(a, b) <= o[0] <= max(a, b)): disari.append((d["ad"], o[0], o[1]))
    D["olay_sayisi"] = sum(len(d["olaylar"]) for d in O.DONEMLER)
    D["donem_disi_olay"] = disari
    if disari: sorun.append("dönem aralığı dışında olay")
    D["olaysiz_dogum"] = [(b["anahtar"], b["dogum_myo"]) for b in bl if b["dogum_myo"] and b["dogum_myo"] not in yaslar]
    if D["olaysiz_dogum"]: sorun.append("doğum yaşına denk olay yok")
    for oc in O.OKYANUSLAR:
        if not any(0 <= y - oc["acilis"] <= 20 for y in yaslar):  # açılıştan en çok 20 My önce bir olay (yarık) olmalı
            D.setdefault("olaysiz_okyanus_acilisi", []).append((oc["ad"], oc["acilis"])); sorun.append(f"okyanus açılışına olay yok: {oc['ad']}")
    D["sorunlar"] = sorun
    json.dump(D, open(f"{CIK}/denetim.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: D[k] for k in ("blok_sayisi", "levha_sayisi", "sinir_sayisi", "tuval_sifir_px", "uyum_uzunluk_agirlikli", "uyum_0_6_alti",
                                        "olay_sayisi", "olaysiz_dogum", "sorunlar")}, ensure_ascii=False))
    print("okyanus açılışı olaysız:", D.get("olaysiz_okyanus_acilisi"))


if __name__ == "__main__":
    main()
