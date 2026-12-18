# Atlas tektonik katmanı: tam tarih paketi (3400 MYÖ'den bugüne)

Tektonik hikâyenin makine okunur tam hâli bu pakette. Atlas tektonik katmanı bugün yalnız 10 levha ve 21 sınır gösteriyor; hikâye ise 13 dönem, 106 olay, 8 katı parça,
18 dağ kuşağı ve onların geçmiş konumlarını taşıyor. Atlas deposu bu paketi okuyup her yaş için parçaları, olayları ve şekilleri çizebilir.

## Dosyalar
- `tarih.json`: her şey (konumlar hem enlem boylam hem 16k piksel).
  - `donemler`: 13 dönem (ad, aralık MYÖ, özet, olaylar[yas_myo, baslik, aciklama]); kalkanların doğuşundan (3400 MYÖ) buzul çağlarına ve bugüne.
  - `parcalar`, `parca_cizgileri`: 8 katı parça (1, 2, ince şerit, 3, 4, 5, 6, 7) ve onları ayıran çizgiler (mavi, mor, sarı, yeşil, şerit, köprü).
  - `hareket_anahtar_kareleri`, `hareket_tablosu`: her parça için geçmişe dönüşüm (açı, öteleme, ağırlık merkezi) 0 ile 400 MYÖ arası 5 ile 10 MYÖ adımlarla ve olay yaşlarında; 5 ve 7'nin 22 MYÖ'ye kadar 3'e bağlılığı; Güney Kıtası'nın şematik yolu.
  - `bugunku_levhalar`: 11 levha (boyut, kapsam, hız).
  - `kusaklar` (18 dağ kuşağı: yükseklikler, yarı genişlik, yaş), `platolar`, `ovalar`, `goller`, `volkanlar`, `hendekler`, `havzalar`.
- `parcalar_8k.png`: 8000 × 3859, parça kimliği (1 kuzeybatı, 2 kuzeydoğu, 3 ince şerit, 4 doğu dil, 5 güneybatı, 6 güney orta, 7 ada, 8 uzun yarımada, 9 Köprü Kıstağı). 18 Aralık düzeltmesi: batıdaki eski köprü artığı (eski maskeden gelen, ana gövdeden kopuk 1 parçası) 5'e (güneybatı, 4) verildi; yeni Köprü Kıstağı (16k x 6900 ile 7150, y 2800 ile 3050, Batı Körfezi'nin doğu ağzı) ayrı kimlik 9, 3 MYÖ'de kapanır, 1 ile sabit; parça ana hatları artık 16k kıyısından türetiliyor.
- `parca_gecmis.geojson`: her parçanın ana hattı, 58 yaş için (boylam, enlem), katı dönüşümle geri kurgu; 1 ve 2 sabit çerçeve.

## Koordinat ve zaman
Tuval: sütun = -541.31 + 0.322635 · X, satır = -269.93 + 0.3232725 · Y (X, Y 16k piksel); boylam = sütun/4096 · 360 − 180, enlem = 90 − satır/2048 · 180.
Hareket denklemi: p_geçmiş = R(açı) · (p − c) + c + d (görüntüde saat yönü +, c parça ağırlık merkezi, d çerçeve pikselinde, 1 piksel = 4 km). Zaman MYÖ.
Bu iki geri kurgu, 0, 50, 150 ve 300 MYÖ için çizilip doğrulandı: 3 kuzeye koşup 50 MYÖ'de 2'ye (ince şeride) çarpıyor, 4 makas açılmasıyla 1'e kapanıyor, 5 ve 7 yarı kapalı kanalda 3'e bitişik.

## Atlas'ın yapacağı iş
1. Zaman çubuğu: yaş seç, `parca_gecmis.geojson`'dan o yaşın parçalarını (en yakın iki yaş arasında doğrusal ara değer) ve `donemler` olay listesini göster.
2. Bugünkü levha katmanını `levha_kimlik_8k.png` ve `sinirlar.json` ile kur (önceki paket); geçmiş yaşlarda parçalar ve olaylar, bugünkü levha sınırları ayrı katman.
3. Şekiller (`kusaklar`, `platolar` vb.) yaşlarına göre (`yas_myo`) açılıp kapanır; yaş 0 olanlar bugün etkin.

## Bilinmeyenler ve eksikler (uydurma yok)
- Kalkan çekirdeklerinin (Ak, Boz, Kızıl, Kır) çokgenleri YOK: hikâyede yalnız yerleri sözle tanımlı (Ak Kalkan 1'in kuzeyi, Boz Kalkan 2'nin doğu yarısı, Kır Çekirdeği 2'nin batısı, Kızıl Kalkan 3'ün ortası). 3400 ile 400 MYÖ arası için katı parça hareketi de YOK; yalnız dönemler ve olaylar var.
- Parçalar dışındaki levhalar için geçmiş geometri YOK: Eski Mor Okyanusu (210 MYÖ kapanır), Yeni Mor Okyanusu, Ata Okyanusu, Orta Okyanus, Güney Kıtası (yalnız şematik yol), Kaçış Bloğu (2'nin güneydoğu köşesi) ve Eşik Bloğu (notlar/MIKRO_LEVHA_ONERISI.md, yalnız yaklaşık kutu 16k x 7750 ile 8250, y 2570 ile 2800).
- Levha sınırlarının zaman çizelgesi (hangi sınır ne zaman doğdu, türü) YOK; yalnız bugünkü 21 sınır (`sinirlar.json`) ve olay metinleri var.
- Soy ağacı (hangi levha hangisinden koptu, hangi yaşta) tablo olarak YOK, olay metninde dağınık.
Bunları üretmek için benim seçimlerim gerekir (kalkan çokgenleri, eski okyanus levhaları, sınır çizelgesi); onay verilirse ayrı tabloya dökeriz.

## Alt bloklar (18 Aralık eki)
Bileşik parçalar hikâyedeki bloklarına bölündü: `alt_parcalar_8k.png` (kimlik), `alt_parcalar.json` (ust_parca, birlesme_myo, dayanak, sinir_guveni), `alt_parca_gecmis.geojson` (yaş başına ana hat; alt blok yalnız birleşme yaşından gençse çizilir, eski konumu bilinmiyor), `alt_parcalar_onizleme.png`.
Kimlikler: 11 Ak Kalkan çekirdeği, 12 Ak güney eklentisi (1); 21 Kır Çekirdeği, 22 Boz Kalkan, 23 Batı eklentileri, 24 Kaçış Bloğu (2); 41 Kızıl Kalkan, 42 Kızıl kenar (3 doğu dil); 51 Kuzey yay temeli, 52 Köz mikro kıtası, 53 Köz ofiyolit kuşağı (4 güneybatı). İnce Şerit, Güney Orta, Ada, Uzun Yarımada ve Köprü Kıstağı bölünmedi (hikâyede tek blok).
Sınırların güveni: yalnız Köz Masifleri çizgisi ve Kızıl Basamaklar çokgeni dosyada çizgi olarak var; diğerleri hikâye metnindeki adlı konumlardan çıkarılmış seçimdir. Kır/Boz metinleri birbiriyle çelişir (Kır "batı", Boz "doğu yarı" denir, Kaynak Sırası çanağın batısındadır); okuma: Kaynak Sırası batısı = Batı eklentileri, çanak çevresi = Kır, kuzey ve doğu kalanı = Boz. Kaçış Bloğu için hareket modeli yok. Kalkan çekirdeklerinin birleşmeden önceki konumları bilinmiyor.
