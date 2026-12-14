# 16k gri değerinden metreye (Merak eğrisi, ölçülmüş) ve tuval kodlaması

**16k (Merak 16 bit) → metre.** Deniz seviyesi S = 14642 (%22,3 gri). Kara g ≥ S:
`m = 8000 · ((g − 14642) / 50893)²`  (beyaz 65535 = 8000 m). Ters: `g = 14642 + 50893 · sqrt(m / 8000)`.
Deniz g < S: `m = −6840 · (1 − g / 14642)^(1/0,607)`; ters: `g = 14642 · (1 − (−m / 6840)^0,607)`.
Ortalama her zaman METREYLE alındı (griyle değil).

| 16k gri | metre |
|---|---|
| 14642 | 0.0 |
| 15000 | 0.4 |
| 17000 | 17.2 |
| 20000 | 88.7 |
| 25000 | 331.4 |
| 30000 | 728.5 |
| 35000 | 1280.1 |
| 40000 | 1986.1 |
| 45000 | 2846.6 |
| 47400 | 3314.4 |
| 50000 | 3861.4 |
| 55000 | 5030.8 |
| 60000 | 6354.5 |
| 65535 | 8000.0 |

**Tuval (4096 × 2048, 16 bit).** Deniz seviyesi 11934. Kara: `değer = 11934 + m / EN_YUKSEK × (65535 − 11934)`, **EN_YUKSEK = 6783,0 m**
(tuvaldeki en parlak piksel, satır 559, sütun 2214, Mor zirvesi). Ters: `m = (değer − 11934) / 53601 × 6783,0`.
Deniz pikselleri eski tuvalden aynen (değişen 0), eskiden kara olup 16k'da deniz olan pikseller 11934 − 400.

**Kayıt (sabit).** tuval sütunu = −541,31 + 0,322635 · X, satırı = −269,93 + 0,3232725 · Y (X, Y 16k piksel indeksi, piksel merkezi); bir tuval pikselinin ayak izi
3,10 × 3,09 16k pikseli, kesirli kapsama integral görüntüyle tam hesaplandı. Kara: ayak izinin en az yarısı kara. Kara pikselinin metresi yalnız ayak izindeki kara
piksellerinin ortalaması (denizin negatif derinliği ortalamaya girmez). Adacıklar (16k'da 15 ile 5000 piksellik) yarı kuralıyla kaybolsa da korunur (432 piksel).

**Kontrol.** Volkan (16k x 7665, y 3133) tuval pikseli (satır 743, sütun 1932): **3493 m** (eski tuval 2297 m; 16k tepesi 4300 m). Komşu piksel (satır 744, sütun 1931): 2906 m.
Mor zirvesi (satır 559, sütun 2214): **6783 m**. Rastgele 300 kara pikselinde bağımsız kaba hesapla (piksel piksel kesirli ağırlık) en büyük fark 0,06 m.
