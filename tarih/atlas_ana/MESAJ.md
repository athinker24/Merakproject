Arazi değişti: sahibin yeni Merak sürümü (12 Aralık, kendi elle işlediği arazi; önceki gerçek dokulu sürüm geçersiz). Üzerine:
Köprü Kıstağı geri eklendi (3134 piksel 16k, yükseklik ortanca yaklaşık 130 m); orta adanın (6) kıyısı yine bölünmüştü, ilk taslağa
(maske.png) göre onarıldı, sahibin bu sürümde eklediği adacıklar korundu; adanın güneybatı köşesindeki yumru, adanın kolları gibi
güney güneybatıya incelen bir burun ve ucundaki adacık oldu; kabartısız (deniz seviyesinde düz) 60 küçük adaya kabartı verildi
(30 ile 70 m doruk); karaya gömülü 922 küçük su deliği karaya çevrildi; kıyılar gerçek kıyı ölçümlerine göre biçimlendirildi
(kıyıya dik inen yüksek kesimler alçaldı, ırmak ağızlarında delta ovaları). Adacıklar (16k'da 15 piksel ve üstü) atlas tuvaline
ayrıca işlendi: 24 adacık, 2226 tuval pikseli; önceden 4 pikselden küçük benek elemesinde kayboluyorlardı.
1. dunyam_heightmap.png → heightmap bloğundaki file yolu (data/work/dunyam_heightmap.png; tuvali _mk_heightmap.py üretiyorsa kaynak
   olarak bu paketle gelen Merak 16k dosyasını worldinfo/'ya koy ve tuvali yeniden üret, ikisi aynı araziyi verir). 4096 × 2048, 16 bit.
   Okyanus pikselleri aynen.
2. heightmap_blogu.json → girdi/dunyam.json içindeki heightmap bloğunda yalnız max_elev_m (5450; önceki 5440),
   elev_gamma (1.0) ve elev_curve (doğrusal) alanlarını değiştir.
3. kabartma_kaynak.jpg → girdi/kabartma_kaynak.jpg (aynı çerçeve, yeni araziden).
4. Kıyı değişti (kıstak, orta ada, adacıklar): akıntıları yeniden kur (_akinti_kur.py), sonra uret.py ve araziye bağlı katmanlar.
Kara yükseklikleri %10/%50/%90: [70.0, 571.0, 1627.0] m. Kayıt IoU 0.9896; tuvalde 4196 piksel denizden karaya,
751 piksel karadan denize.
Kaynak eşiğini aynı yöntemle (çanak tabanı 41,7°K 4,8°D) ölç ve bildir.
Bitince kara payını, iklim bölgelerinin ve bozkır poligonunda BS payının önceki sürüme göre değişimini sayılarla bildir; orta adanın
ve yeni adacıkların atlasta göründüğünü doğrula.
