Arazi değişti: sahibin son Merak haritası, kıyıları alçaltılmış ve Kaynak eşiği tamamlanmış sürüm. Ekteki dosyalar atlas girdisi, kayıt yapıldı.
1. dunyam_heightmap.png → dunya/dunyam_heightmap.png (4096 × 2048, 16 bit). Kıyı artık ana haritadan: tuvalde 2062 piksel denizden
   karaya, 18363 piksel karadan denize döndü (çoğu kıyı boyunca bir piksellik şerit; ikincisi deniz seviyesinin 400 gri altına kondu).
   Okyanus pikselleri aynen.
2. heightmap_blogu.json → dunya/dunyam.json içindeki heightmap bloğunda yalnız max_elev_m (5500), elev_gamma (1.0) ve elev_curve
   (doğrusal) alanlarını değiştir; diğer alanlar aynı.
3. kabartma_kaynak.jpg → dunya/kabartma_kaynak.jpg (aynı çerçeve, aynı sx sy ox oy).
4. Kıyı değiştiği için akıntıları yeniden kur (_akinti_kur.py), sonra uret.py; su/, bitki, toprak ve diğer katmanlar araziye bağlıysa
   onları da yeniden üret. kontrol.png'de kırmızı denizden karaya, mavi karadan denize dönen pikseller.
Kaynak eşiği: önceki arazide Tuzak Çanağı'nın batı lobu üçgen koyun başındaki bir gedikten iç denize açıktı. Gedik kapatıldı;
bu tuvalde çanak tabanından (41,7°K 4,8°D) iç denize en alçak geçit 991 m (36,2°K 0,3°D), 2 ve 4 kat kaba ızgarada 1011 ve 1052 m.
Aynı yöntemle önceki tuvalde geçit 882 m çıkıyordu, senin ölçtüğün 550 m değil; ölçtüğün yolu (başlangıç noktası, geçit noktası,
ızgara) yaz ki karşılaştırayım. Kendi model ızgaranda geçidi yeniden ölç. Mor'un doruğu tuvalde 5500 m: 16k haritadaki 6,4 km'lik tek doruk bu çözünürlükte yumuşuyor;
max_elev_m bir sınır değil, tuvalin en yüksek değeri.
Bitince kara payını, iklim bölgelerinin ve bozkırın değişimini sayılarla bildir.
