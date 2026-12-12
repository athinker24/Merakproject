Arazi değişti (v17, 12 Aralık), sahibin yeni Merak sürümü üzerine:
- v17: Kaynak Sırası'nın güneybatı ucu gerçek bir sıra ucuyla (Yüksek Atlas'ın batı ucu) değiştirildi: dallanarak alçalır,
  tepelere dağılır, kıyıya ulaşmaz.
- v14: Kaynak Sırası'nın güneyindeki İç Deniz kıyı şeridi kabartıldı; kıyıda ova alçak kalır (0 ile 3 km ortanca 6 m), içeriye
  doğru yumuşakça yükselir (25 ile 50 km ortanca 82 m'den 304 m'ye), dağ eteği yumuşak geçişli (etek bandı ortancası 280 m'den 666
  m'ye). Kıyı ve deniz değişmedi. Bu şeritte yağış ve biyom değişimini (özellikle kıyı ovası ile etek arasında) bildir.
- Orta ada (6) ve çevresindeki adacıkların yüksekliği Yunanistan karşılığıyla sıfırdan kuruldu; kıyı değişmedi. Güneybatı lob Mora'dan, gövde Teselya ve Pindos'tan, doğu kol Eğriboz, Othrys ve Attika'dan geldi. Ada artık daha dağlık ve parçalı; ortada alçak bir ova var.
- Güneybatı lob ile doğusundaki kol arasındaki boğaz yeniden açıldı.
- Adada kapalı su delikleri ve kıyı yarıkları dolduruldu.
- Güneybatı köşede, iki yanında boğaz bulunan küçük bir ada var. v13: boğazın iki yakası burun gibi incelerek biter, adanın kendi
  kabartısı var (tepe yaklaşık 310 m); orta adada dağlar kıyıda kesilmez, kıyıya doğru alçalır.
- Köprü Kıstağı yerinde.
- Kıyılar gerçek kıyı ölçümlerine göre biçimlendirildi.
- Adacıklar (16k'da 15 piksel ve üstü) tuvale ayrıca işlendi: 22 adacık, 2212 tuval pikseli.
1. dunyam_heightmap.png → heightmap bloğundaki file yolu (data/work/dunyam_heightmap.png; tuvali _mk_heightmap.py üretiyorsa kaynak
   olarak bu paketle gelen Merak 16k dosyasını worldinfo/'ya koy ve tuvali yeniden üret, ikisi aynı araziyi verir). 4096 × 2048, 16 bit.
   Okyanus pikselleri aynen.
2. heightmap_blogu.json → girdi/dunyam.json içindeki heightmap bloğunda yalnız max_elev_m (5450),
   elev_gamma (1.0) ve elev_curve (doğrusal) alanlarını değiştir.
3. kabartma_kaynak.jpg → girdi/kabartma_kaynak.jpg (aynı çerçeve, yeni araziden).
4. Kıyı değişti (kıstak, orta ada boğazı, adacıklar): akıntıları yeniden kur (_akinti_kur.py), sonra uret.py ve araziye bağlı katmanlar.
Kara yükseklikleri %10/%50/%90: [78.0, 578.0, 1627.0] m. Kayıt IoU 0.9898; tuvalde 4110 piksel denizden karaya,
736 piksel karadan denize.
Kaynak eşiğini aynı yöntemle (çanak tabanı 41,7°K 4,8°D) ölç ve bildir.
Bitince kara payını, iklim bölgelerinin ve bozkır poligonunda BS payının önceki sürüme göre değişimini sayılarla bildir; orta adanın
boğazının ve adacıkların atlasta göründüğünü, orta adada yeni dağların (en yüksek yaklaşık 2400 m) yağış ve biyomdaki etkisini doğrula.
