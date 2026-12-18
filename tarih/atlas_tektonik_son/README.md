# Atlas tektonik katmanı: son paket (18 Aralık)

Bu paket `atlas_tektonik/` (10 levha, yer tutucu okyanuslar) ve `atlas_tektonik_tam/` (8 katı parça, hatalı alt blok bölmesi) paketlerinin
yerini alır; ikisi geçersizdir. Tek kaynak `tarih/olaylar.py`, üretici `tarih/tektonik_son.py`, denetim `tarih/tektonik_denetim.py`.
Yeniden üretmek için: `python3 tektonik_son.py <16k yükseklik PNG> && python3 tektonik_denetim.py`.

## Kapsam
- 13 dönem, 119 olay (3400 MYÖ'den bugüne).
- 22 blok: 19'u bugün karada (rasterde), 3'ü şematik (Batı Kıtası, Güney Kıtası, Eşik Bloğu).
- 13 bugünkü levha: 6 kıta levhası (Kuzey, Doğu Dil, Orta, Uzun Yarımada, Ada, Kaçış), 1 ince kıta (Eşik), 6 okyanus levhası
  (Doğu Havza, Doğu Okyanusu, Batı Okyanusu, Kutup, Güney Okyanusu, Büyük Okyanus). Bütün küre kaplı; levhasız piksel yok.
- 29 bugünkü sınır, her biri hikâyedeki adı, amaçlanan türü ve hızlardan ölçülen Bird (2003) payıyla.
- 10 eski okyanus (açılış, dalma, kapanış, yakaları) ve 34 satırlık sınır zaman çizelgesi (`tur` kısa, ayrıntı `tur_notu`'nda).
- 91 yaş için geri kurgu (bloklar, okyanus etiketleri, sırtlar, hendekler).
- Okyanus tabanı yaşı (küresel), batık kıtalar dahil.

## Dosyalar
| Dosya | İçerik |
|---|---|
| `bloklar/alt_bloklar_8k.png` | 8000 × 3859, blok kimliği (aşağıdaki tablo); deniz 0 |
| `bloklar/parcalar_8k.png` | 8000 × 3859, eski katı parça kimliği (1 ile 9), `alt_bloklar_8k` ile aynı kara maskesi |
| `bloklar/bloklar.json` | her blok: ad, üst parça, doğum ve birleşme yaşı (MYÖ), bugünkü levhası, dayanak olay, sınırın güveni, birleşmeden önceki göreli konumu |
| `bugun/levha_kimlik_tuval.png` | 4096 × 2048 eşit dikdörtgen küre (atlas tuvali), levha kimliği 1 ile 13 |
| `bugun/levha_kimlik_8k.png` | 8000 × 3859 Merak çerçevesi, levha kimliği; kara 8k bloklardan, deniz küresel haritadan |
| `bugun/levhalar.json` | levha başına: kabuk türü, yön (pusula, derece), hız (cm/yıl), doğu ve kuzey bileşen, dönme, tohum (enlem boylam ve 16k px), Euler vektörü, alan, kara payı, renk |
| `bugun/sinirlar.json` | sınır başına: kısa `ad`, ayrı `aciklama`, ana `tur` (kıta çarpışması, dalma, ayrılma, yanal), `ust` ve `alt` levha, `kesimler` (300 km'den uzun aynı türden kesimler, enlem ve boylam aralığıyla), uzunluk, kara / deniz / hepsi kesimlerinde yanal, yaklaşma, ayrılma payı, amaçlanan türler, uyum |
| `bugun/hendek_olcum.json` | hendek sınırlarının üst levha karasına uzaklığı (km; %10, ortanca, %90) |
| `bugun/okyanus_tabani_yasi_tuval.png` | 4096 × 2048, okyanus tabanı yaşı My (0 ile 230); 255 kıta kabuğu ve sahanlık, 254 batık kıta; 253 ayrılmış, kullanılmıyor |
| `gecmis/gecmis.geojson` | (boylam, enlem). `tur`: `blok` (çokgen), `okyanus` (etiket noktası), `sirt`, `hendek` (çizgi); her öğede `yas_myo` |
| `tarih.json` | dönemler ve olaylar, sınır çizelgesi, okyanuslar, bugünkü levhaların metni, hareket anahtar kareleri, okyanus geometrisi, yer şekilleri (18 kuşak, platolar, ovalar, göller, volkanlar, hendekler, havzalar, parça çizgileri), `yer_adlari` (54 ad, enlem boylam; eski HIKAYE.md tablosunun yerine), `hikaye_numaralari` (olay metnindeki parça numarası → bugünkü levha) |
| `soy_agaci.json` | blok, okyanus ve kıta topluluğu düğümleri: doğum, katıldığı, bugünkü yeri |
| `denetim.json` | otomatik denetimin bütün sonuçları |
| `*/onizleme*.png` | gözle denetim için |

Koordinatlar: 16k piksel (X, Y) → tuval sütun = −541.31 + 0.322635·X, satır = −269.93 + 0.3232725·Y; boylam = sütun/4096·360 − 180,
enlem = 90 − (satır + 0,5)·180/2048. 8k piksel = 16k / 2. Zaman MYÖ (milyon yıl önce). Yön pusula açısı (0 kuzey, 90 doğu).

## Bloklar
| Kimlik | Blok | Üst parça | Doğum | Birleşme | Bugünkü levha |
|---|---|---|---|---|---|
| 11 | Ak Kalkan çekirdeği | 1 | 3400 | | Kuzey |
| 12 | Ak güney eklentisi | 1 | 1950 | 1850 | Kuzey |
| 13 | Ulu kuşağı (Batı Kıtası'nın kaynaşmış kenarı) | 1 | 1300 | 1100 | Kuzey |
| 14 | Ata ofiyoliti | 1 | 490 | | Kuzey |
| 21 | Kır Çekirdeği | 2 | 2700 | 2000 | Kuzey |
| 22 | Boz Kalkan | 2 | 3100 | | Kuzey |
| 23 | Batı eklentileri (Mavi yayı ve mikro kıtası) | 2 | 500 | 445 | Kuzey |
| 24 | Kaçış Bloğu | 2 | 3100 (Boz Kalkan kabuğu) | baştan 2'nin içinde; 26 MYÖ'de koptu | Kaçış |
| 41 | Kızıl Kalkan | 3 | 2900 | | Doğu Dil |
| 42 | Kızıl kenar | 3 | 1800 | | Doğu Dil |
| 43 | Yeni Mor ofiyoliti | 3 | 70 | | Doğu Dil |
| 51 | Kuzey yay temeli | 4 | 400 | 370 | Kuzey |
| 52 | Köz mikro kıtası | 4 | 400 | 345 | Kuzey |
| 53 | Köz ofiyolit kuşağı | 4 | 335 | | Kuzey |
| 3, 6, 7, 8, 9 | İnce Şerit, Orta Blok, Ada, Uzun Yarımada, Köprü Kıstağı | | 400 | | Kuzey, Orta, Ada, Uzun, Kuzey |
| 61, 62, 64 | Batı Kıtası, Güney Kıtası, Eşik Bloğu (şematik) | | 1300, 2900, 25 | birleşmedi (190, 160, 25 MYÖ'de koptu) | Batı Okyanusu, Güney Okyanusu, Eşik |

Doğum yaşı o bloğun geri kurguda ilk göründüğü yaştır. 400 MYÖ'den eski konumların hepsi şematiktir. `bloklar.json`'da `birlesme_myo` boşsa `birlesme_aciklama` nedenini söyler (eksik veri yok); kopan bloklarda `kopma_myo` var.

**Numaralar:** olay metinlerindeki "1", "3", "5" gibi numaralar sahibin çizdiği kıta parçalarıdır, levha kimliği değildir: 3 = Doğu Dil Levhası (2), 5 = Orta Blok (3), 6 = Ada Bloğu (5), 7 = Uzun Yarımada Bloğu (4); 1, 2, 4 ve İnce Şerit Kuzey Levhası'ndadır. Tablo `tarih.json` → `hikaye_numaralari`.

## Atlas'ın yapacağı iş
1. Bugünkü levha katmanı: `levha_kimlik_tuval.png` hem `levha_kimlik_8k.png`'nin hem de atlasın kendi `uzak_okyanus.png` (8 ile 11) uzak okyanus
   levhalarının yerini alır. Atlasın kendi koyduğu 11 "Büyük Okyanus Levhası" artık hikâyede (210 MYÖ'den beri kuzey kenarın altına dalan,
   bugün Batı ve Doğu Hendekleri'nin karşı yakası). Yeni levhalar: 12 Kaçış Bloğu, 13 Eşik Bloğu.
2. Hızlar: `levhalar.json`'daki `hiz_dogu_kuzey_cm_yil` ve `tohum_16k_px` atlasın `levhalar_hikaye.json` biçimine birebir gider. Okyanus levhalarının
   tohumları kıta dışında, hikâyedeki hızın verildiği yerdir (`tohum_enlem_boylam`); atlas tohumu kıtadan seçiyorsa bunu kullanmalı.
3. Sınırlar: `sinirlar.json` atlasın `sinirlar_hikaye.json` yerine; "amaçlanan" türler atlasın Bird sınıflandırmasıyla karşılaştırma içindir.
4. Zaman çubuğu: `gecmis.geojson`'dan yaş seç (91 yaş: 0 ile 400 arası 5 ile 10 My adımlı ve olay yaşları, sonra 3400'e kadar seyrek);
   aradaki yaşlarda en yakın iki yaş. Okyanus adları etiket noktası, sırtlar sarı, hendekler turuncu çizilebilir.
5. Okyanus tabanı yaşı katmanı isteğe bağlı (derinlik ya da renk için).

## Bird (2003) sınıflandırması (20° eşik, hızlardan)
Uzunluğa göre ağırlıklı uyum 0,913 (29 sınırın hepsinin amaçlanan türü var). 0,7'nin altında kalanlar:
| Sınır | Amaçlanan | Uyum | Yorum |
|---|---|---|---|
| Kuzey / Doğu Havza (İç deniz kuzey fayı) | yanal | 0,61 | kıyıyı izleyen kesimler hareket yönüne dik kalıyor, dalma sayılıyor |
| Doğu Havza / Eşik (Eşik doğu kenarı) | yanal, ayrılma | 0,64 | iki levhanın hızı çok yakın (0,5 ve 0,3 cm/yıl) |
| Batı / Güney Okyanusu | yanal, ayrılma | 0,69 | üçlü kavşaklar arası, seçimim |
Tam tablo `denetim.json` → `sinir_uyum`. Atlasın ölçtüğü uyumla en çok ayrılan sınırlarda (Eşik doğu kenarı, Güneydoğu Kanalı güney kolu, Mor, Sarı, Güney Sırtı
Doğu Dil kesimi) farkın nedenini bilmiyorum; paket 4096 × 2048 tuvalde ölçer, hız 0,5 km/My altındaki kesimleri ve 20°'den dar açılı kesimleri yanal sayar,
"kara" kesimi kıyıdan yaklaşık 20 km içidir. Atlas farklı bir ızgara, hız eşiği ya da kesim tanımı kullanıyorsa fark oradan gelir.

## Üst levha, kesimler ve hendekler
- Her sınırda `ust` ve `alt`: yaklaşan kesimlerde hangi levhanın üstte kaldığı. Sıra hikâyeden: Kuzey > Kaçış > Ada > Doğu Dil > Orta > Uzun, Eşik >
  Doğu Havza > Doğu Okyanusu, Batı, Kutup, Güney > Büyük. İstisnalar: Güney / Büyük'te Büyük üstte (uzak yarıkürede Güney dalar), Doğu / Kutup'ta
  Kutup üstte (seçimim), Doğu Havza / Eşik'te Eşik üstte, Orta / Uzun'da Orta üstte (seçimim).
- Her sınırda sürümler arasında değişmeyen `anahtar` (ör. `mor_carpisma`, `sari_carpisma`, `gd_kanal`, `dogu_hendegi`); kurallar bununla aramalı,
  `ad` ve `aciklama` değişebilir. Anahtar levha çiftine bağlıdır.
- `tur` yalnız ana türdür. `kesimler` hızlardan ölçülen Bird sınıfıdır, bilgi içindir; her kesimde `ad` (kesim başına) ve `dalma` (hikâyede gerçekten
  dalma mı) var. Yay kuşağı yalnız `dalma_kesimleri` listesine çizilmeli. Bu listeler: bütün dalma sınırları (Doğu Hendeği ve kolları, Ada, Eşik, Batı,
  Kutup Hendekleri); Sarı çarpışmasının 6°K'nin güneyi (okyanus kabuğu dalıyor; 9,8°G ile 6°K, yaklaşık 1390 km); Büyük Güney Sırtı'nın yalnız uzak
  yarıküre kesimleri (36 ile 16°G, 180 ile 83°B, 9045 km; 36°G, 160 ile 180°D, 1482 km). Kanal Fayı, Orta Blok kuzey kenarı, Havza doğu kenarı,
  Batı Güney dönüşüm kuşağı, Ada yay ardı ve Güneydoğu Kanalı güney kolundaki ölçülmüş yaklaşma kesimleri dalma değildir (Havza doğu kenarında
  sıkışma var ama hikâyede yay yok).
- Doğu Dil / Orta Blok sınırının güneydeki deniz kesimi (10 ile 2°G) kesim adıyla ayrıdır: "Orta Doğu Dil güney açığı"; "Güneydoğu Kanalı" yalnız kuzey kesim.
- Doğu Hendeği tuvalde kıyının en doğu karasının 90 km açığında (`okyanus_geometri.dogu_hendek_km`; atlasın ön yay eşiği 100 km). Üst levha
  karasından sınıra uzaklık, aynı satırda karası olan kesimlerde: Doğu Dil %10 95, ortanca 157, %90 223 km; Kuzey 99, 144, 273 km; Kaçış 84, 101, 124 km.
  Koylarda uzaklık zarf yüzünden 100 km'yi aşar; hendek koyların ağzından geçer, koya girmez.
  Doğu Dil'in güney ucundan sonra hendek dümdüz güneye iner; o kuyrukta uzaklık kıyıdan büyür (karşısında kara yok).
- Ada Hendeği: Ada Bloğu'nun Doğu Havza yönündeki deniz payı en çok 130 km; ortanca 125 km. Seçimim: 90 km'de Doğu Havza iç denizi yutuyor ve uyum düşüyor
  (Ada Hendeği 0,82 → 0,50, Ada yay ardı 0,73 → 0,54, İç deniz kuzey fayı 0,61 → 0,56). Atlasın 100 km kuralı burada yaklaşık 600 hücre taşır; bu bilinçli.
- Güneydoğu Kanalı: iki omuz arasındaki deniz Doğu Havza değil, kanal. Kuzey kesimi Doğu Dil / Orta Blok (yaklaşık 19 ile 24°K), güney kesimi Doğu Dil /
  Uzun Yarımada (yaklaşık 2°G ile 19°K). Doğu Dil / Orta Blok sınırının ikinci, kısa kesimi (10 ile 2°G) kıtanın güneyinde denizdedir ve Güney Sırtı'na uzanır; kanal değildir (kesim adı ayrı). Omuz Doğu Dil Levhası'nın güney yarımadasının batı kıyısında, yaklaşık 13 ile 23°K, 1 ile 5°D (olay 9 MYÖ).
- Doğu Okyanusu Levhası'nın tohumu levhanın içine alındı (20°K 40°D); hız o noktada 261°, 6,5 cm/yıl. Euler vektörü önceki paketle aynı.

## Atlasın son listesine yanıt (kararlar)
1. **Ön yay kuralı:** atlasın "dağlar karada kalsın" kuralı kapatılsın; paket değişmiyor. Gerekçe: hendekler pakette bilerek yerleştirildi
   (Doğu 90 km, Ada 130 km). Kuralın taşıdığı Doğu Dil ve Kuzey hücreleri hendeğin karşısında kara olmayan kuyruklardaki edilgen kenar okyanusudur
   (Doğu Dil'in güneyi, Kuzey'in kuzeydoğusu). Bunlar üst levhanın kendi okyanus kabuğudur, yay bölgesi değil; Güney Amerika Levhası'nın Atlas
   Okyanusu payı gibi. Doğu Okyanusu'na verilirlerse kuzey kıyısının edilgen kenar oluşu (160 MYÖ) bozulur.
2. **Uyum farkları:** olduğu gibi kabul. Paket tuvalin piksel merdiveninde ölçmeye devam ediyor.
3. **Eşik'te volkan yayı yok.** Eşik dalması çok yavaş (göreli yaklaşık 0,3 cm/yıl) ve sığ; kıyıya paralel Dinar tipi bindirme sıraları var, yay yok.
   `dalma_kesimleri`'nde durması dalmanın varlığını gösterir, yay istemez.
4. **19°G'deki düz yaş sınırı** (17,5 ile 43°D): Doğu Okyanusu / Güney Okyanusu sınırı (`dogu_guney_donusum`) dönüşüm fayıdır, sırt değil. Önceki
   pakette Güney tarafının yaşı sınırda 0'dan başlıyordu; bu yanlıştı (sırt ekseni dönüşüm fayı boyunca uzanamaz). Düzeltildi: Güney Levhası'nın yaşı
   sınırda Doğu Okyanusu'nun yaşından başlar (20°D'de 73, 30°D'de 45, 40°D'de 17 My) ve güneye doğru 1,5 cm/yıl yarı hızla artar; sınırda yaş sıçraması yok.
   17,4°D'nin batısında Güney Sırtı başlar (sırt ile dönüşüm fayının kesiştiği yer).
5. **Kararlılık:** anahtar değerleri, alan adları (ad, ust, alt, tur, kesimler, dalma_kesimleri, yer_adlari, hikaye_numaralari), levha kimlikleri ve
   tuval boyutu (4096 × 2048) bundan sonra değişmeyecek. Ad ve açıklama metinleri değişebilir.

## Bu sürümde düzeltilen çelişkiler
1. **Alt blok bölmesindeki 5° kayma:** önceki pakette 1 ve 2'nin alt blokları HIKAYE.md'deki enlem boylamla konmuştu; o değerler başka bir
   kayıttan geliyordu ve yaklaşık 5° (115 çerçeve px) güneydeydi. Bloklar artık yer adlarının çerçeve pikselinden kuruluyor.
2. **Kır ve Boz:** metinler "Kır batıda", "Boz doğu yarısı" diyordu, oysa çanak 2'nin ortasında. Okuma: Kır, çanağın (Tuzak Çanağı) altındaki
   merkez çekirdek; Boz, kuzey ve kenarlar. Kaynak Okyanusu Boz'un altına daldı; dikiş L biçimli: Kaynak Sırası (kuzey güney) ve
   Uzak Sıra / Çanak Sıraları (doğu batı).
3. **Kuzey Tuzakları:** kalın akıntılar Boz'un üstünde çanağın kuzeyinde, ince akıntılar çanak tabanının altında.
4. **Doğu Havza:** "eski" ve "Yeni Mor" karışıklığı; Yeni Mor Okyanusu kalıntısıdır.
5. **Hayalet kıtalar:** Batı Kıtası ve Güney Kıtası koptuktan sonra kayboluyordu. Bugün ikisi de çoğu batık kıta: Batı Platosu
   (Batı Sırtı'nın batısında, 4 ile 52°K, 71 ile 104°B) ve Güney Kıtası (Güney Sırtı'nın güneyinde, 30 ile 73°G).
6. **Ata Okyanusu sırasında 1 ve 2 bitişik çiziliyordu:** 1 artık 540 MYÖ'de 3000 km batıda (DERIN_1).
7. **3 ve Şerit 320 ile 400 MYÖ arasında duruyordu, Güney Kıtası hareket ederken:** birlikte hareket ediyorlar.
8. **Güney Kıtası kutbu aşıyordu:** ölçek küçültüldü, bugün kutbun kuzeyinde.
9. **Eşik Bloğu** haritada (v23) vardı ama hikâyede yoktu: olaylar (25, 18, 15, 10, 8 MYÖ) ve levha eklendi.
10. **Kaçış Bloğu** levhalarda yoktu: 26 MYÖ'den beri Büyük Kaçış Fayı (sol yanal, yaklaşık 300 km) ile doğuya kaçıyor.
11. **6'nın kabuğu, Yarımada parçası, Doğu Okyanusu, kuzey kenarın tarihi:** kökenleri yoktu; olaylar eklendi (370, 40, 90, 215, 160).
12. **Atlasın yer tutucu Büyük Okyanus'u** hikâyeye alındı.
13. **Atlas kurulumunda bulunanlar (18 Aralık, ikinci tur):** Doğu Hendeği tuvalde kıyıdan çok açıktaydı (ortanca 579 km), artık 157 km;
    Doğu Okyanusu tohumu Büyük Okyanus'a düşüyordu; üst levha verilmiyordu; sınır adı ile açıklaması aynı alandaydı; Güneydoğu Kanalı'nın kuzeyi Doğu Havza'ya
    verilmişti; okyanus tabanı yaşında Kutup Sırtı yakınında basamaklar ve Batı Platosu'nun güneyinde kare yama vardı (kural sınırları sert geçişliydi);
    HIKAYE.md'nin yerine `yer_adlari` geldi (eski HIKAYE.md'nin enlemleri yaklaşık 5° güneye kaymıştı, kullanılmamalı).
14. **Olay ve blok yaşları:** her blok doğumunun ve her okyanus açılışının bir olayı var (1300 Batı Kıtası yaklaşır, 780 Orta Okyanus açılır,
    400 Güney kenar blokları eklendi; Batı eklentileri 500'de doğar; Doğu Sırtı olayı doğru döneme taşındı).

## Seçimlerim (hikâyede sayı yok, tutarlılık için ben koydum)
- Alt blok sınırları: Ulu kuşağı Ulu Dağlar çizgisinin 150 km doğusuna kadar; Ata ofiyoliti Mavi dikişinin 70 km batısı; Ak Kalkan 1'in kuzeyi;
  Batı eklentileri Mavi dikişinin 370 km doğusuna kadar; Kaçış Bloğu 2'nin güneydoğu köşesi; Kır doğu sınırı Derin Göl yarığı; Yeni Mor ofiyoliti
  3'ün kuzey kenarında 60 km; Köz ofiyoliti dikişin iki yanında 75 km. Kızıl Kalkan (Kızıl Basamaklar) ve Köz dikişi dosyadaki çizgilerdir.
- Okyanus geometrisi: Batı Sırtı kıyıdan 2280 km, Batı Hendeği 5600 km; Kutup Sırtı 500 km; Güney Sırtı 2400 km; Doğu Sırtı 3000 km;
  sırtlar dönüşüm faylarıyla basamaklı.
- Batı Kıtası 650 km genişlik, bugün 4440 km batıda; Güney Kıtası 160 MYÖ'den beri yaklaşık 6900 km güneye (ortalama 4,3 cm/yıl;
  bugünkü 1,5 cm/yıl yavaşlamış hızdır); asimetrik açılma.
- 400 MYÖ'den eski bütün konumlar şematik (göreli konum tabloları `olaylar.py`'de, `bloklar.json` → `goreli_konum`).
- Eşik Bloğu çokgeni `notlar/MIKRO_LEVHA_ONERISI.md`'deki kutudan; Eşik'in kara payı 0 (ince kıta, çoğu sığ deniz; haritadaki adaları 8k'da Kuzey'e yazıldı).
- Okyanus tabanı yaşı sırttan uzaklık / yarı hız; en yaşlı 230 My'de kesilir.
- Okyanus levhalarının hız tohumları kıta dışında (Doğu 20°K 40°D, Batı 25°K 85°B, Kutup 76°K 0°, Güney 45°G 0°, Büyük 0° 135°D).

## Bilinmeyenler
- 400 MYÖ'den eski kıta konumları için hiçbir kanıt yok; şematik.
- Kalkan çekirdeklerinin birleşmeden önceki şekilleri bilinmiyor; bugünkü şekilleri geri taşınıyor.
- Batık kıtaların bugünkü derinliği bilinmiyor (atlas ya da sahip belirler).
- Atlasın kendi Bird sonucunun bu tablodan ne kadar sapacağını bilmiyorum (atlasın kayıt ve tohum seçimi farklıysa sapma olur).
