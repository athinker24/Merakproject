Arazi değişti: sahibin Merak'ta elle işlediği son sürüm (kendi batimetrisi ve kara değişiklikleri; Köprü Kıstağı geri eklendi; iç denizin kuzey kıyısında, Kaynak'ın güney ucundan koyun doğu kıyısına kadar dağlar kıyıdan 40 ile 70 km içeriye doğru yükselen bir eteğe dönüştürüldü ve koy başından çanağa inen bir nehir vadisi açıldı; ardından iç kesime nem sızdığı için koyun kuzey kıyısı ve koy ile dar giriş arasındaki yarımada kıyı seti olarak yükseltildi: doğudaki dağ sırası koyun kuzeyini dolanarak yarımadaya bağlanır). Ekteki dosyalar atlas girdisi, kayıt yapıldı.
1. dunyam_heightmap.png → dunya/dunyam_heightmap.png (4096 × 2048, 16 bit). Kıyı ana haritadan: tuvalde 2064 piksel denizden karaya,
   18755 piksel karadan denize (çoğu kıyı boyunca bir piksellik şerit; ikincisi deniz seviyesinin 400 gri altına kondu). Okyanus pikselleri aynen.
2. heightmap_blogu.json → dunya/dunyam.json içindeki heightmap bloğunda yalnız max_elev_m (5440), elev_gamma (1.0) ve elev_curve
   (doğrusal) alanlarını değiştir.
3. kabartma_kaynak.jpg → dunya/kabartma_kaynak.jpg (aynı çerçeve). Sahibin son Merak görüntüsünden; Köprü Kıstağı önceki görüntüden yamalandı. Kuzey kıyı ovası ve vadi bu görüntüye işlenmedi (görüntü sahibin Merak çıktısı).
4. Kıyı değiştiği için akıntıları yeniden kur (_akinti_kur.py), sonra uret.py ve araziye bağlı katmanlar.
Kara yükseklikleri %10/%50/%90: [93.0, 594.0, 1641.0] m.
Bilgi: bu sürümde Tuzak Çanağı'nın batı lobu iç denize kendi taban düzeyinde (yaklaşık 665 m) açık; önceki sürümdeki yaklaşık 990 m'lik
Kaynak eşiği bu arazide yok. Çanak merkezinden (yaklaşık 972 m) denize de engel yok. Aynı yöntemle (çanak tabanı 41,7°K 4,8°D) geçidi ölç ve bildir.
Bitince kara payını, iklim bölgelerinin ve bozkır poligonunda BS payının önceki sürüme göre değişimini sayılarla bildir.
Yağışı yeniden hesapla ve iç deniz kuzey kıyısının arkasındaki yağış bandının kıyı düzenlemesinden önceki sürüme dönüp dönmediğini bildir.
