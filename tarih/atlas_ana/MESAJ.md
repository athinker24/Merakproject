Arazi ve kıyı değişti (v22b, 13 Aralık), sahibin yeni Merak sürümü üzerine:
- v22: Kaynak Sırası'nın güneyindeki kıyı sırası (16k x 7840 ile 8140, y 2490 ile 2660; sahibin ikinci işaretiyle batıya, ana sıranın eteğine kadar uzatıldı, mevcut sırt çizgisi izlendi) yükseltildi; tepe 1000 ile 1500 m'den 2000 ile 3500 m'ye (Pontus Dağları dokusu, deniz güneye çevrildi). Amaç: İç Deniz'den gelen nemi sırada tutmak. Atlas motorunda engellenme adım başına (25 km) 300 m tırmanış üstünde başlıyor; kıyıdan sırta 25 km'lik tırmanış 100 ile 240 m'den 350 ile 790 m'ye çıktı (x 7920 ile 8060, 8000 hariç hepsi eşik üstü). Zayıf kalan yerler: x≈7980, x≈8080 (deniz girintisi), x≥8100 (tırmanış 280 ile 400 m). Kuzeyindeki bölgede yağış ve biyomu yeniden ölç; çıktı yağışı kesmediyse hangi sütunda sızdığını bildir. Kıyı ve deniz değişmedi (kara farkı 0). Land p10/50/90: 69/553/1627 m, en yüksek 5540 m.
- v21: Sarı Sıradağları'nın doğusundaki ova ve plato Mezopotamya ve İç Anadolu dokusuyla yeniden kuruldu; plato ortancası 635 → 389 m (çevre 379 m), yalnız bu bölge değişti. Bu bölgede yağış, nem ve biyomu yeniden ölç.
- v20: Uzun Yarımada (7) İtalya'nın Apenin dokusuyla yeniden kuruldu (ortanca 419 → 354 m, en yüksek 1833 m); ucundaki ada döndürülüp yarımadadan en az 17 km uzağa çekildi (boğaz), Sicilya dokusu. Kara payı değişimini ve boğazın atlasta göründüğünü doğrula.
- v19: İç Deniz'in kuzey kıyısında (Kaynak Sırası'nın güneyi) sivri kıyı dilleri yumuşatıldı; kıyı yer yer 2 ile 3 piksel (16k) oynadı.
- v18: bütün dünyanın kıyısı sahibin ilk maskesine (maske.png) döndü; köprü bölgesi (Batı Körfezi ağzı ve Köprü Kıstağı) ve orta
  ada hariç. Kıyı çoğu yerde 1 ile 3 atlas pikseli dışarı çıktı, kıyı önündeki tek piksellik benekler kalktı. Kara payını ve
  kıyı kuşağındaki biyomları yeniden ölç.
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
- Adacıklar (16k'da 15 piksel ve üstü) tuvale ayrıca işlendi: 21 adacık, 2752 tuval pikseli.
1. dunyam_heightmap.png → heightmap bloğundaki file yolu (data/work/dunyam_heightmap.png; tuvali _mk_heightmap.py üretiyorsa kaynak
   olarak bu paketle gelen Merak 16k dosyasını worldinfo/'ya koy ve tuvali yeniden üret, ikisi aynı araziyi verir). 4096 × 2048, 16 bit.
   Okyanus pikselleri aynen.
2. heightmap_blogu.json → girdi/dunyam.json içindeki heightmap bloğunda yalnız max_elev_m (5540),
   elev_gamma (1.0) ve elev_curve (doğrusal) alanlarını değiştir.
3. kabartma_kaynak.jpg → girdi/kabartma_kaynak.jpg (aynı çerçeve, yeni araziden).
4. Kıyı değişti (v18: bütün kıyılar maskeye göre; kıstak, orta ada boğazı, adacıklar): akıntıları yeniden kur (_akinti_kur.py), sonra uret.py ve araziye bağlı katmanlar.
Kara yükseklikleri %10/%50/%90: [68.0, 552.0, 1622.0] m. Kayıt IoU 0.9756 (atlasın eski kıyısına göre; düşüş yeni kıyıdan); tuvalde 10526 piksel denizden karaya,
829 piksel karadan denize.
Kaynak eşiğini aynı yöntemle (çanak tabanı 41,7°K 4,8°D) ölç ve bildir.
Bitince kara payını, iklim bölgelerinin ve bozkır poligonunda BS payının önceki sürüme göre değişimini sayılarla bildir; orta adanın
boğazının ve adacıkların atlasta göründüğünü, orta adada yeni dağların (en yüksek yaklaşık 2400 m) yağış ve biyomdaki etkisini doğrula.
