Arazi değişti: gerçek dünya dokulu sürüm. Kara maskesi önceki sürümle aynı; yalnız orta ada (6) kıyısı sahibin ilk taslağına (maske.png) göre geri getirildi. Bütün kara yüzeyi gerçek DEM karşılıklarından yeniden dokulandı; kıyı profilleri gerçek kıyılarla doğrulandı (dağlık kıyıda sahil oranı 0.15, ortada 0.35, alçakta 0.78). İç denizin kuzey kıyısı (Kaynak ucu ile yarımada arası) Yemen/Asir Kızıldeniz kıyısı karşılığıyla basamaklı bir kıyı ovası ve yamaç oldu. Kaynak Sırası güneybatıya uzayıp denize varmadan incelerek biter; ucu ile doğudaki plato arasındaki boğaz yaklaşık 1500 m plato düzeyine dolduruldu (yağış kaçışını kapatmak için). Koyun kuzeyi ve yarımada kıyı seti korunur. Ekteki dosyalar atlas girdisi, kayıt yapıldı.
1. dunyam_heightmap.png → dunya/dunyam_heightmap.png (4096 × 2048, 16 bit). Okyanus pikselleri aynen.
2. heightmap_blogu.json → dunya/dunyam.json içindeki heightmap bloğunda yalnız max_elev_m (4960; önceki 5440), elev_gamma (1.0) ve elev_curve (doğrusal) alanlarını değiştir.
3. kabartma_kaynak.jpg → dunya/kabartma_kaynak.jpg (aynı çerçeve). Bu sürümde yeni araziden üretildi; eski Merak görüntüsü yeni dokuya uymadığı için kullanılmadı.
4. Orta adanın kıyısı değiştiği için akıntıları yeniden kur (_akinti_kur.py), sonra uret.py ve araziye bağlı katmanlar.
Kara yükseklikleri %10/%50/%90: [73.0, 511.0, 1553.0] m (önceki [93.0, 594.0, 1641.0]).
Kaynak eşiğini aynı yöntemle (çanak tabanı 41,7°K 4,8°D) ölç ve bildir; Kaynak ucu ile plato arasındaki geçidin en düşük noktasını ayrıca bildir.
Bitince kara payını, iklim bölgelerinin ve bozkır poligonunda BS payının önceki sürüme göre değişimini sayılarla bildir.
Yağışı yeniden hesapla ve iç deniz kuzey kıyısının arkasındaki yağış bandını ve iç kesime sızan nemi önceki sürümle karşılaştırarak bildir.
