# Kıyı araştırması ve gerçek dokulu haritanın kıyı düzeni

Bu belge, gerçek dünya dokularıyla kurulan haritanın kıyılarının hangi ölçüme ve hangi kaynaklara dayanarak yeniden biçimlendirildiğini anlatır. Üç bölümdür: yazın taraması, gerçek kıyıların sayısal yükseklik modelinden (DEM) ölçülmesi, bu ölçümlerden türetilen kalıpların haritaya uygulanması ve doğrulanması.

## 1. Yazın

**Kıyıların ne kadarı yalıyardır.** Emery ve Kuhn (1982) dünya kıyılarının yaklaşık %80'inin yalıyar olduğunu yazmıştı (GSA Bulletin 93: 644–654). Young ve Carilli (2019) küresel bir kıyı çizgisi veri setini sistematik olarak sınıflayıp bu oranı yaklaşık %52 buldu ("Global distribution of coastal cliffs", Earth Surface Processes and Landforms, doi:10.1002/esp.4544). Yani yalıyar kıyı yaygındır ama eski tahmin abartılıdır.

**Kumsal oranı.** Luijendijk ve arkadaşları (2018) uydu görüntüsüyle buzsuz kıyıların %31'inin kumlu olduğunu ölçtü ("The State of the World's Beaches", Scientific Reports 8: 6641, doi:10.1038/s41598-018-24630-6).

**Tektonik sınıflama.** Inman ve Nordstrom (1971) kıyıları levha konumuna göre üçe ayırır ("On the tectonic and morphologic classification of coasts", Journal of Geology 79: 1–21, doi:10.1086/627583). Çarpışma kıyıları (collision coasts) dar şelfli, yalıyarlı ve dağlıdır; örnekleri And kıyısı, Kaliforniya ve Tayvan doğusudur. Arkada kalan kenar kıyıları (trailing edge) geniş kıyı ovası ve şelf taşır; ABD Atlantik kıyısı tipiktir. Kenar deniz kıyıları (marginal sea) bu ikisinin arasında, büyük ırmak deltalarıyla öne çıkar.

**Kıyı önü eğimi.** Athanasiou ve arkadaşları (2019) küresel kıyı önü eğimlerini ölçüp yaygın 1:100 varsayımının kıyı gerilemesini yaklaşık %40 eksik hesapladığını gösterdi ("Global distribution of nearshore slopes with implications for coastal retreat", Earth System Science Data 11: 1515–1529, doi:10.5194/essd-11-1515-2019). Kıyı eğimi tek bir değerle temsil edilemez, kıyı türüne göre bir mertebe değişir.

**Alçak kıyı kuşağı.** McGranahan, Balk ve Anderson (2007) 10 m altındaki kıyı kuşağının (LECZ) karaların yaklaşık %2'si olduğunu ve nüfusun yaklaşık %10'unu barındırdığını hesapladı (Environment and Urbanization 19: 17–37, doi:10.1177/0956247807076960). Alçak kıyı ovası dar bir kuşaktır, ama varlığı kuraldır.

**Dağlık kıyı örnekleri (ölçü değerleriyle).**
Big Sur: Cone Peak 1571 m, denizden yaklaşık 4,8 km içeride; Santa Lucia Sıradağları hiçbir yerde kıyıdan 18 km'den fazla uzaklaşmaz.
Biokovo (Dalmaçya): 1762 m, Makarska rivierasının yaklaşık 1500 m üzerinde, yer yer denizden 3 km içeride.
Atakama Kıyı Yalıyarı (Şili): yaklaşık 1000 km boyunca 700 ile 1000 m'yi aşan tek bir dik basamak.
Doğu Karadeniz (Pontus Dağları): dar kıyı şeridi, deltalarda genişler; doğuda neredeyse kesintisiz bir duvar, Kaçkar 3937 m.
Kolhis Ovası: Kafkas sıraları arasında üçgen biçimli, çöken bir ön ülke ovası, ortalama 100 ile 150 m.
Korint Körfezi: yarık kenarlarında Gilbert tipi yelpaze deltalar; dağ dibindeki kıyıda bile ırmak ağızları düzlük üretir.
Deniz basamakları (marine terraces) basamak dizisi kalıcı yükselme ister; her dağlık kıyıda bulunmaz.
Norveç strandflat'ı: fiyort kıyılarının önünde 1 ile 50 km (yer yer 80 km) genişliğinde alçak aşınım düzlüğü.
Virginia Kıyı Ovası: yaklaşık 160 km genişlik; pasif kenar.

Kaynaklar: Wikipedia maddeleri "Cone Peak", "Santa Lucia Range", "Biokovo", "Chilean Coastal Cliff", "Pontic Mountains", "Colchis Lowland", "Strandflat", "Atlantic coastal plain"; makaleler yukarıda DOI ile verilmiştir.

**Yazından çıkan sonuçlar.** (1) Dağlık kıyıda bile denize bitişik ilk bir iki kilometre çoğunlukla alçaktır: deltalar, yelpazeler, cep kumsalları, strandflat. Dağ yüksekliği kıyıdan birkaç kilometre içeride başlar. (2) Asıl dağ duvarına uzaklık 2 ile 20 km arasında değişir; tek bir sabit eğim yoktur. (3) Irmak ağızları dağlık kıyıyı da keser ve ağızda düzlük yapar. (4) Pasif kenar kıyıları onlarca, yüzlerce kilometre alçak kalır.

## 2. Gerçek kıyıların ölçümü (kiyi_olcum.py)

Yöntem: AWS Terrain Tiles (terrarium, https://registry.opendata.aws/terrain-tiles/) z8 düzeyinde, yaklaşık 0,45 km/piksel. Her kıyı için kara maskesi, kıyıdan uzaklık (EDT), kıyı noktaları ve her kara pikselinin en yakın kıyı noktası (Voronoi hücresi) çıkarıldı. Kuşaklar: 0-1, 1-2, 2-5, 5-10, 10-20, 20-40, 40-80 km. Kenar etkisini önlemek için kıyı noktaları kutu kenarından 15 km içeride, hücreler en az 20 km içeri uzanan noktalar seçildi. "Sahil oranı": ilk 2 km ortancası 20 m altında olan kıyı noktalarının payı. Tüm sayılar `notlar/kiyi_olcum.json` içindedir.

**Kuşak ortanca / 90. yüzdelik (m)**

| Kıyı | 0-1 | 1-2 | 2-5 | 5-10 | 10-20 | 20-40 | 40-80 |
|---|---|---|---|---|---|---|---|
| Big Sur | 24/189 | 118/469 | 208/822 | 428/946 | 450/934 | 354/708 | 482/868 |
| Dalmaçya | 14/98 | 103/338 | 217/555 | 316/679 | 368/683 | 566/1007 | 1092/1507 |
| Doğu Karadeniz | 20/75 | 104/256 | 240/440 | 451/834 | 846/1461 | 1761/2600 | 1890/2664 |
| Soçi | 12/75 | 79/228 | 143/404 | 255/767 | 481/1435 | 800/1832 | 1060/2342 |
| Toroslar | 9/90 | 38/318 | 113/631 | 333/945 | 587/1406 | 1185/2018 | 1418/1934 |
| Ligurya | 18/154 | 118/350 | 219/522 | 386/810 | 605/1003 | 707/1464 | 394/958 |
| Atakama | 16/64 | 91/391 | 562/1065 | 971/1551 | 1097/1870 | 1392/2165 | 1271/2121 |
| Tayvan doğu | 10/128 | 65/422 | 198/737 | 311/1114 | 525/1597 | 1452/2585 | 1586/2691 |
| Yeni Zelanda batı | 8/50 | 29/200 | 57/320 | 137/598 | 385/1156 | 954/1820 | 1066/1769 |
| Norveç fiyort | 5/27 | 26/117 | 70/326 | 99/450 | 189/543 | 455/832 | 821/1336 |
| Lübnan | 7/29 | 38/147 | 154/397 | 312/744 | 690/1383 | 1026/2017 | 1089/1971 |
| Korsika | 11/76 | 56/232 | 141/486 | 312/766 | 727/1364 | 1004/1753 | |
| Girit | 21/114 | 111/361 | 264/668 | 424/1017 | 570/1421 | 574/1443 | |
| Çukurova (delta ve dağ) | 3/13 | 9/63 | 32/247 | 136/776 | 274/1135 | 159/1500 | 697/2320 |
| Kolhis (ova ve dağ) | 2/14 | 5/99 | 13/221 | 51/562 | 134/895 | 617/1829 | 1395/2379 |
| Kuzey Karolina (pasif) | 3/9 | 6/12 | 7/14 | 8/17 | 10/21 | 17/27 | 26/39 |
| Teksas (pasif) | 3/6 | 3/7 | 2/6 | 3/9 | 6/13 | 11/21 | 26/46 |
| Po deltası | 2/6 | 3/27 | 5/57 | 8/86 | 14/119 | 44/336 | 397/996 |
| Bretanya (ria, alçak) | 5/31 | 22/63 | 39/81 | 51/104 | 78/147 | 118/228 | 85/187 |

**Eşiğe ulaşma uzaklığı (ortanca, km) ve sahil oranı**

| Kıyı | 200 m | 500 m | 1000 m | sahil |
|---|---|---|---|---|
| Big Sur | 1,0 | 2,1 | 5,3 | 0,12 |
| Atakama | 1,8 | 2,8 | 5,7 | 0,06 |
| Doğu Karadeniz | 1,9 | 5,6 | 12,4 | 0,04 |
| Soçi | 2,4 | 7,8 | 16,5 | 0,15 |
| Ligurya | 2,4 | 5,7 | 14,0 | 0,14 |
| Dalmaçya | 1,8 | 4,2 | 26,2 | 0,17 |
| Tayvan doğu | 1,8 | 3,6 | 12,3 | 0,32 |
| Girit | 2,9 | 7,4 | 13,1 | |
| Lübnan | 3,3 | 10,5 | 15,5 | 0,41 |
| Korsika | 3,8 | 6,1 | 10,9 | 0,46 |
| Toroslar | 4,2 | 7,2 | 14,2 | 0,53 |
| Yeni Zelanda batı | 5,4 | 9,8 | 13,5 | 0,52 |
| Çukurova | 6,3 | 9,4 | 17,7 | 0,71 |
| Norveç fiyort | 8,6 | 13,8 | 35,6 | 0,65 |
| Kolhis | 11,5 | 14,5 | 21,7 | 0,67 |
| Po deltası | 18,4 | 32,3 | 54,5 | 1,00 |
| Bretanya | 19,9 | ulaşmaz | ulaşmaz | 0,61 |
| Kuzey Karolina | ulaşmaz | ulaşmaz | ulaşmaz | 0,87 |
| Teksas | ulaşmaz | ulaşmaz | ulaşmaz | 1,00 |

**Boyutsuz profil.** İç düzey I, 20-40 ve 40-80 km kuşak ortancalarının büyüğü alındı. Dağlık kıyıların ortanca profili ortanca/I olarak: 0-1 km ≈ 0,01; 1-2 ≈ 0,06; 2-5 ≈ 0,14; 5-10 ≈ 0,29; 10-20 ≈ 0,45; 20-40 ≈ 0,9. Tepe değerleri (p90/I): 1-2 ≈ 0,22; 2-5 ≈ 0,4; 5-10 ≈ 0,68; 10-20 ≈ 1,1. Yani dağ kıyısında ortanca yükseklik ilk 5 km'de iç düzeyin yalnızca %15'ine ulaşır, ama sırtlar (p90) iki üç kat daha yüksektir: kıyı dik yamaçlı sırtlar ve aralarındaki alçak vadilerden oluşur, düzgün bir rampa değildir.

## 3. Haritaya uygulama

**Taban (gercek_harita.py).** İlk taslağın gerçek dünya karşılıkları (benzer.py) sahibin güncel kara maskesiyle (hm_sirt) yeniden çalıştırıldı; yeni karalar en yakın karşılığın dokusunu aldı. Eski düzgün 45 km kıyı rampası kapatıldı. Kaynak Sırası'nın güney kolu, Kafkas kaynak noktaları yay uzunluğuna göre yeniden dağıtılarak güneybatıya kıvrılan bir hatla iç denize indirildi. Orta ada (6) için Ege dokusunun deniz düşen kısımları Balkan dokusuyla dolduruldu: ada ortancası 151 m'den 420 m'ye, p90 733 m'den 1234 m'ye çıktı, en yüksek nokta 2752 m.

**Kıyı biçimlendirme (kiyi_gercek.py).** Her kara pikselinin iç düzeyi I, 30 ile 70 km halkasından ölçüldü. İki kalıp tanımlandı (uzaklık km, I'ya oran): dağ kalıbı 0,5 km'de 0,012, 1,5 km'de 0,06, 3,5 km'de 0,15, 7,5 km'de 0,32, 15 km'de 0,5, 30 km'de 0,9, 60 km'de 1,0. Alçak kalıp kıyıda biraz daha yüksek başlar ve daha yavaş yükselir. I 200 ile 800 m arasında iki kalıp karıştırılır. Dokunun kendisi korunur: her kuşaktaki yükseklik, kuşak ortalamasına bölünüp bir üsle (kıyıda 1,8, içeride 1,0) keskinleştirilir ve hedef ortancaya ölçeklenir. Böylece sırtlar sırt, vadiler vadi kalır; yalnızca kuşak düzeyi ölçüme oturur. Ölçüm kıyılarının çeşitliliğini taklit etmek için kıyı boyunca ±%40 aralığında yumuşak bir değişkenlik eklendi. Dar karalarda (yarımada, ada) kalıp sıkıştırılır.

**Vadiler ve deltalar.** Akış alanı 150 km²'yi aşan kanallar kıyıya 45 km içinde alçaltıldı (taban eğimi alanla azalır); 2500 km²'yi aşan 448 ırmak ağzında, yarıçapı alanla büyüyen (en çok 60 km) delta ve kıyı ovası dolgusu yapıldı. Bu, Çukurova ve Kolhis ölçümlerindeki dağ önü ovalarına karşılık gelir.

**Yağmur seti (gercek_merak.py).** sirt_ekle.py'deki iki bölge (koy kuzeyi ve yarımada) aynı formül ve aynı ağırlıkla gerçek dokulu araziye uygulandı. Koy kuzeyi ortanca/p90 900/1156 m'den 2345/2825 m'ye, yarımada 1062/1258 m'den 1853/2285 m'ye çıktı.

**Merak 16k.** Kara pikselleri yeni yüksekliği aldı; deniz pikselleri ve batimetri sahibin hm_sirt dosyasındaki haliyle aynı kaldı. Kara maskesi farkı 0, deniz farkı 0 piksel.

## 4. Doğrulama (kiyi_dogrula.py)

Haritanın kıyıları gerçek ölçümle aynı yöntemle ölçüldü. Sınıflar iç kabartıya göre: dağ (40-80 km p90 ≥ 1500 m), orta (500 ile 1500), alçak (< 500). Sayılar `notlar/kiyi_dogrulama.json` içindedir.

| Harita | Sınıf | Nokta | Sahil | 200/500/1000 m (km) | Kuşak ortanca/I: 0-2 / 2-4 / 4-10 / 10-20 / 20-40 |
|---|---|---|---|---|---|
| Eski taslak (45 km rampa) | dağ | 156 | 0,00 | 2,1 / 7,6 / 20,8 | 0,27 / 0,28 / 0,34 / 0,49 / 0,81 |
| Ham taban (rampasız) | dağ | 212 | 0,00 | 2,1 / 2,1 / 2,1 | 0,87 / 0,86 / 0,83 / 0,87 / 0,97 |
| Son harita | dağ | 238 | 0,27 | 4,2 / 8,4 / 18,9 | 0,04 / 0,15 / 0,29 / 0,49 / 0,84 |
| Eski taslak | orta | 1499 | 0,03 | 6,3 / 23,8 / 37,8 | 0,31 / 0,32 / 0,35 / 0,50 / 0,83 |
| Son harita | orta | 1229 | 0,46 | 8,9 / 21,0 / 34,2 | 0,04 / 0,13 / 0,27 / 0,52 / 0,86 |
| Eski taslak | alçak | 2217 | 0,17 | 29 / 63 / 46 | 0,25 / 0,26 / 0,29 / 0,39 / 0,68 |
| Son harita | alçak | 1782 | 0,81 | 22 / 68 / 78 | 0,05 / 0,12 / 0,23 / 0,46 / 0,75 |

Gerçek dağ kıyılarının ortanca profili 0,01 / 0,06 / 0,14 / 0,29 / 0,45 / 0,9 idi; sahil oranları 0,04 ile 0,53 arasında. Eski taslakta dağ kıyıları kıyı çizgisinde iç düzeyin dörtte biriyle başlıyor, hiç sahil yoktu; ham taban (rampasız) doğrudan denize dikilen duvarlardı. Son haritanın dağ kıyıları ölçülen aralığın içindedir. Alçak kıyılarda sahil oranı 0,81, Kuzey Karolina (0,87) ve Teksas (1,0) ile uyumludur.

## 5. Sınırlar

Fiyort kıyısı ve ria gibi biçimler kıyı çizgisinin kendisini değiştirmeyi gerektirir; kara maskesi sahibe ait olduğu için değiştirilmedi. Deniz ve batimetri sahibin dosyasından aynen alındı, kıyı önü eğimi (Athanasiou ve ark.) bu yüzden uygulanmadı. Ölçüm z8 çözünürlüğündedir (yaklaşık 0,45 km); harita 2,1 km/piksel olduğundan 1 km altındaki ayrıntı (kumsal, cep koy) temsil edilemez. Yüksek platoların kıyısında (iç denizin kuzeyi) vadi kesikleri benzer aralıklarla dizildiği için kıyı yer yer düzenli tarak görünümündedir. Kıta 2'nin kuzeydoğusunda iki karşılık dokusunun birleştiği bir çapraz dikiş görülebilir; bu çalışmada ele alınmadı.

## 6. İkinci tur düzeltmeler (11 Aralık)

**Kaynakta veri olmayan yerler.** Her karşılık için hedef karanın kaynakta denize ya da kaynak kutusunun dışına düşen payı ölçüldü (yansıtma dolgusu payı). En yüksek paylar Baja (yaklaşık %90), Sumatra (%50), Ege (%35, Balkan dokusuyla kapatıldı) ve Sibirya (%28) idi. Sahibin işaretlediği bozulmaların kaynağı:
2'nin doğu kıyısındaki düz çapraz çizgi, Sibirya kutusunun 44°K güney sınırında dolgunun başladığı çizgiydi.
Kutu 36°K'ye genişletildiğinde bu bölge Gobi ve Tengger kum tepelerine düştü ve çizgili göründü. Bu yüzden bölgeye ayrı bir karşılık verildi: Sihote-Alin, Primorye ve kuzeydoğu Kore kıyısı. Eşlemede kıyı noktaları yay uzunluğuyla eşlendi; kaynakta dolgu payı %0,3.
Mor'un doğu ucundaki dikey çizgiler eşlemenin son iki denetim noktasından geliyordu. Bu noktalar dokuyu kuzey güney yönünde 5 ile 20 kat esnetiyordu; çıkarıldıklarında esneme oranı 1,1'e indi. Ucun yanındaki kıyı hiçbir karşılığa girmediği için bulanık bir karışımla doluyordu; artık doğu kıyı karşılığının içinde.
2'nin kuzey kıyısındaki (Boz Kalkan'ın batısı) sürtülmüş doku iki nedenden geliyordu. Bir kısmı hiçbir karşılığın bölgesine girmiyordu, kalanı Tarım karşılığının 2,2 kat büyütülmüş Cungarya yelpazeleriydi. Bu kıyıya Orta Sibirya platosu dokusu (Taymır, Anabar, Putorana) verildi.

**Kaynak Sırası'nın ucu.** Güney kolun genişliği hattın ilk %30'unda tamdır, uca doğru %30'a iner. Kafkas dokusu kesilmez, yana doğru sıkıştırılır; eksendeki doruk yüksekliği korunur.

**İç denizin kuzey kıyısı.** Plato 2000 ile 2400 m; şablonla biçimlenen yamaç tek tip bir rampa gibi duruyordu. Kaynak Sırası'nın ucu ile yağmur seti yarımadası arasındaki kıyıya gerçek bir karşılık konuldu: Asir ve Yemen'in Kızıldeniz kıyısı. Bu kıyıda 30 ile 60 km genişliğinde Tihame ovası, vadilerle parçalanmış bir basamak ve 2000 ile 3000 m'lik bir plato vardır. Eşlemede kıyı noktaları yay uzunluğuyla eşlendi, içerideki noktalar kıyıya dik iç yöne konuldu. Kaynakta dolgu payı %11. Bu bölgede şablon uygulanmaz.

**Vadiler.** Plato kıyılarında sık ve eşit aralıklı kesikler tarak dişi gibi görünüyordu. Bunun için vadi eşiği 150 km²'den 600 km²'ye çıkarıldı, yamaç sınırı 380 m/pikselden 230 m/piksele indirildi. Böylece vadiler daha seyrek ve daha geniş.

**Orta ada (6).** Kıyı çizgisi ilk taslağın kıyısına (maske.png) döndü (ada_kiyi.py). Güncel haritada batı kol ve güneydoğu lob parçalanmıştı. Ada bölgesinde artık 12 parça var: ana ada ve eski uydu adaları.

**Doğrulama (son harita).** Dağ kıyıları: sahil oranı 0,15; 200/500/1000 m'ye ulaşma uzaklığı 4,2 / 8,4 / 17,8 km; kuşak ortanca/I 0,05 / 0,16 / 0,32 / 0,57 / 0,99. Orta kıyılar: sahil oranı 0,36. Alçak kıyılar: sahil oranı 0,78. Değerler ölçülen gerçek aralıkların içindedir.

**Kalan sınırlar.** Baja (7) ve Sumatra (3'ün doğusu) karşılıklarının kaynakta dolgu payı hâlâ yüksek. Bu bölgeler işaretlenmediği için değiştirilmedi. Yağmur seti yarımadası ile koyun kıyısı hâlâ şablonla biçimleniyor.

**Basamak eteğinin biçimi (üçüncü tur).** Kızıldeniz kıyısı ile Yemen basamağı neredeyse düz çizgilerdir. Bu yüzden ova ile basamak arasındaki sınır haritada da düz bir çizgi gibi duruyordu. Kıyı kuşağı (yaklaşık 80 km) kıyı boyunca değişen bir çarpanla dikine esnetildi: hedef km başına kaynak km 0,4 ile 2,2 arasında. Ova genişliği yaklaşık 25 ile 80 km arasında değişir; geniş ova girintileri ile denize yaklaşan dağ çıkıntıları sırayla gelir. Esneme kıyıda sıfırdan başlar, böylece kıyı eşlemesi bozulmaz ve doku hiçbir yerde katlanmaz. Batı ucunda basamak kıyıya doğru çekildi, Kaynak Sırası'nın yüksekliği korunarak eteğine bağlandı. Kaynakta dolgu payı %9.

**Kaynak Sırası'nın ucu (dördüncü tur).** Güney kol denize ulaşmıyor; doğusundaki platonun kenarını biraz güneye geçtikten sonra biter (2000 px çerçevesinde yaklaşık 846, 497). Hattın son %28'inde sıra yalnızca daralmakla kalmaz, tabana karışarak söner. Basamağın batı ucunu kıyıya çeken ayar kaldırıldı; sıra ile kıyı arasında alçak kıyı kuşağı kalır.
Sıra kısaldıktan sonra eski ucu koruyan dikdörtgen alan ile Yemen dokusunun batı ucu, sıranın batısındaki kıyıda dikdörtgen bir blok bırakmıştı. Koruma alanı kaldırıldı, Yemen bölgesi sıranın ucunun doğusundan (x yaklaşık 850) başlar. Batıdaki kıyı, taban dokusuyla ve genel kıyı biçimlendirmesiyle kalır.

**Kaynak ucu ile plato arasındaki boğaz (beşinci tur).** Sıra sahibin çizdiği noktaya (836, 504) kadar uzar ve incelerek biter. Sıranın ucu ile doğudaki plato arasında 500 ile 900 m'lik bir boğaz kalıyordu; yağmur buradan havzaya geçebilirdi. Boğaz yeni bir sıra eklenmeden, plato kenarı düzeyine (yaklaşık 1500 m) dolduruldu. Yerin ince dokusu korundu, zaten yüksek olan yer kaldırılmadı. Hat üstünde p10/50/90 değerleri 504/1201/2024 m'den 1238/1489/2115 m'ye çıktı. Denenen ayrı bağlantı sırtı (BAGLANTI) sahip istemediği için kapalıdır.

**Güneydoğu yarımada batı kıyısı ve halka ada (altıncı tur).** Sahip, yarımadanın batı kıyısındaki düz yeşil kuşağı ve keskin çizgileri işaretledi. Bu kıyının dokusu Arabistan'ın Kızıldeniz kenarından (`benzer.YARIMADA`), geçişte ise Hindistan'dan gelir. Her iki eşlemede de hedef kıyı gerçek kıyının açığına düşüyordu: Arabistan'da 50 ile 250 km, Hindistan'da 120 ile 230 km. Aradaki deniz ayna dolgusuyla dolmuş, gerçek kıyının düz çizgisi de karanın içinde keskin bir sınır olarak kalmıştı. Düzeltmede hedef kıyı noktaları gerçek kıyıya bağlandı. Kıyı, en az 8 px kesintisiz kara başlayan yer olarak alındı, böylece Ferasan gibi kıyı adaları sayılmadı. Kayma kıyıdan 240 px (Arabistan) ve 180 px (Hindistan) içeride söner, bu da dokuyu en çok 1,35 kat gerer. Arabistan kaynağı z=7'den okunur; z=6'da Tihama vadileri bulanık şeritlere dönüşüyordu. Kıyı kuşağında dolgu payı Arabistan'da 0,14'ten 0,05'e, Hindistan'da 0,29'dan 0,06'ya indi.

Halka ada, sahibin Merak çiziminde lagünlü bir çember olarak duruyordu ve Baja karşılığında neredeyse tamamen dolguyla örnekleniyordu. Lagün `lagun_doldur.py` ile karaya çevrildi (564 piksel, 16k). Ada artık Sokotra dokusu alıyor: ölçüsü 211 × 73 km, oranı 2,9, ölçek 2,0, dolgu payı 0,02, en yüksek nokta 1400 m. Bileşikteki ±40 km'lik ağırlık kıvrımı bu küçük adada ağırlığı komşu karaya kaydırdığı için Sokotra bileşikten sonra yalnız adaya uygulanır.

**3'ün doğu kolu (Baja, yedinci tur).** Kol, parça 7'nin doğu ucudur: yaklaşık 540 km uzunluğunda, 290 km'den 30 km'ye daralır. Baja karşılığı yalnız dört noktayla eşleniyordu ve bileşiğin ±40 km'lik kıvrımları da işin içine giriyordu; bu yüzden örnekleme çoğunlukla denize düşüyor (dolgu payı 0,8 ile 0,96), kol düz kalıyordu. Düzeltmede kolun orta hattı Baja'nın omurgasına (27,5°K'den Cabo'ya) yay uzunluğuyla bağlandı. Omurga DEM'den alındı: her enlemde yarımadanın kara kesitinin ortası. Kanala bakan kuzey kıyı Körfez kıyısına, açık okyanusa bakan güney kıyı Pasifik kıyısına düşer. Her kesitte hedef genişlik kaynak genişliğe eşlenir; enine sıkıştırma 0,5 ile 1,1 arasında tutulur. Dolgu payı 0,05'e indi; kolda %90 dilimi 308 m'den 539 m'ye çıktı, en yüksek nokta 1875 m oldu. Eşleme bileşikten sonra yalnız kola uygulanır. Kökte geçiş x 1940 ile 2010 arasındadır; daha batıda eşleme Vizcaíno körfezinin kıyısını karanın içine taşıyordu. Parça 7'nin geniş kökü (yaklaşık 450 × 550 km) değişmedi.

**Delikler ve Apenin sırtı (sekizinci tur).** Sahibin Merak çiziminde karaya gömülü 453 küçük su deliği vardı. Çoğu 1 ile 4 piksel, en büyükleri 50 piksel kadardı; fırça boşluklarıydı. Etiketli haritada koyu çerçeveli noktalar olarak görünüyor, kıyı işlemi de çevrelerinde çukur açıyordu. `delik_doldur.py` bunları karaya çevirir. Her delik, çevresindeki kara halkasının ortanca değerini alır. 104 ve 200 piksellik iki kapalı su göl olarak kaldı.

Sarı'nın doğusundaki Uzun Yarımada'nın (parça 7) sırtı, sahibin isteğiyle Apeninler oldu ve orta hat boyunca uzanır. Orta hat parça 7'nin dikey kesitlerinin ortasından alınır. Omurga Apenin doruk hattıdır: Ligurya'nın Po yanından Aspromonte'ye. Hedefte kanala bakan kuzey yan Adriyatik'e düşer. Boy oranı 1,17, enine oran 0,75 ile 1,15 arasındadır. Böylece geniş tabanda Apeninler doğal genişliğinde ortada kalır; iki yanında eski arazi ova olarak sürer. Eski sırt (kuzey kıyı tepeleri ve Baja kolu) 200 m üstünde 0,3 katına bastırıldı. Kaynak 44,75°K'de kesilir: kuzeydeki Po ovası göl gibi düz bir leke bırakıyordu, Alpler de dışarıda kalmalıydı. Kökte geçiş x 1685 ile 1820 arasındadır. Baja kol eşlemesi devre dışı. En yüksek nokta 2660 m; yarımadada %90 dilimi 573 m'den 954 m'ye çıktı.

## 9. tur: Alpler–Apeninler gibi bağlantılı çarpışma sırası (11 Aralık)

Sahibin kaba çizimi: Sarı önülkesinin doğu kenarından (x≈1590) güneye inen, y≈2295 dolayında doğuya dönüp Apeninlere bağlanan
kesintisiz bir yükselim. `CARPISMA` hattı bu çizime oturtuldu ve Apenin ekseninin içine (1795, 2286) kadar uzatıldı; kaynak omurgası
Batı Alpler yayından Ligurya Apeninlerine (9.30 E, 44.55 N) kadar gider. Kaynakta Ligurya sırtı dar ve kıyıya yakın olduğundan
birleşme kesimi sönük kalıyordu; hattın son yarısına eksene yakın 650 m'lik yumuşak bir taban (`bel`) eklendi, doku kaynaktan gelir.
Yükseklik çarpanı yay boyunca 0.6'dan Apenin köküne doğru 1.1'e çıkar. Apenin rampası (`kok_x` 1735–1775) ile eski sırtın
bastırılması (`bastir_x` 1680–1740) ayrıldı; böylece iki sıra üst üste biner, arada boşluk kalmaz. Çarpışma kuşağında dolgu payı
0.116, p90 682 → 1675 m, en yüksek 2701 m. Kara maskesi değişmedi.

## 10. tur: Apenin öncesine dönüş (11 Aralık)

Sahibin isteği: Apeninler ve çarpışma kuşağı denemeleri geri alındı; `gercek_harita.py` 8. turdaki haline (Baja kolu etkin,
APENIN ve CARPISMA yok) döndürüldü. Küçük su deliklerinin doldurulması (`delik_doldur.py`, `hm_ada3.png`) korunur; o adım
girdiyi değiştirir, sırtlarla ilgisi yoktur. Baja kolu sayıları 8. turla aynı: dolgu payı 0.053, p90 308 → 539 m, en yüksek 1875 m.
Apenin ve çarpışma kodları git geçmişinde durur (c131b34, 27c03de).

## 11. tur: yalnız omurga olarak Apeninler (11 Aralık)

Sahibin isteği: Apeninler yalnız omurga olarak eklenir, arkasında eski arazinin etkisi görünür. `apenin_omurga` 8. turdaki
arazinin (Baja kolu ve kuzey kıyı tepeleri yerinde) üstüne orta hat boyunca Gauss kuşağı (yarı genişlik 45 km) olarak çalışır;
eski sırt bastırılmaz, yalnız yükseltir, yükseklik katı 0.9. Dolgu payı 0.001, p90 579 → 1111 m, en yüksek 2395 m.

## 12. tur: sahibin yeni Merak dışa aktarımı, Köprü Kıstağı ve kıyı biçimlendirmesi (12 Aralık)

Girdi: sahibin yeni Merak dışa aktarımı (Drive, Custom-World-debeneen1-heightmap-16bit, 16000 × 7719). Kıstaklı 16k'nın kopyası
kayıp (Drive'daki kopru_eklenmis_16k.zip bölünmüş arşivin yalnız son parçası). Kıstak, gerçek dokulu sürümden önce atlasa giden
son paketin (a7b991a) heightmap'inden bilinen kayıtla geri alındı (`merak_kiyi.py`): 3134 piksel (önceki ekleme 3202),
yükseklik p10/p50/p90 35/132/272 m (önceki 11/120/286). Atlas pikseli yaklaşık 3 piksel 16k olduğundan kıyısı yumuşatılıp
gürültüyle kıvrıldı.
Kıyı biçimlendirmesi (`kiyi_gercek.bicimle`, piksel 2,46 km) sahibin arazisine kıta kutusunda uygulandı; yalnız karada, kıyıdan en
çok yaklaşık 48 km içeriye, yükseltme yapmaz. Sahibin kıyıları zaten alçaktı (0 ile 3 km ortanca 1 m); değişen asıl kıyıya inen
yüksek kesimler: 90. yüzdelik 3 ile 6 km 129 → 116 m, 6 ile 12 km 293 → 240 m, 12 ile 25 km 507 → 449 m; 99. yüzdelik 6 ile 12 km
1092 → 691 m. 619 ırmak ağzında delta ovası. Kara maskesi ve deniz farkı yalnız kıstak (3134 piksel); deniz pikselleri aynen.

## 13. tur: v11, delikler, orta ada, burun, adacıklar, atlas (12 Aralık)

Zincir (sahibin yeni dışa aktarımından): `delik_doldur.py` (922 delik, 2397 piksel; iki göl kalır) → `ada_kiyi.py` (orta ada yine
bölünmüştü: 13 617 piksel karaya, 837 denize; sahibin bu sürümde eklediği kara korunur; onarılan kıyı şeridi düz kalmasın diye
eski kıyıdan yeni kıyıya inen yüzey ve aynalanmış kara dokusu alır) → `burun.py` (adanın güneybatı köşesindeki yumru, adanın
kolları gibi güney güneybatıya incelen burun ve ucunda adacık; doku adanın iç kesiminden) → `adacik.py` (kabartısız 60 küçük ada,
30 ile 70 m doruk) → `merak_kiyi.py` (kıstak ve kıyı biçimlendirmesi; 531 delta).
Atlas: `atlas_ana.py` atlas deposunun yeni yerleşimine (girdi/) uyar; 16k'da 15 ile 5000 piksellik adacıklar tuvale ayrıca işlenir
(24 adacık, 2226 tuval pikseli). `atlas_tektonik.py` kayıp parça etiketi dosyası yerine önceki levha kimliği çıktısını kullanır.
Atlas özeti: IoU 0.9896, en yüksek 5450 m, kara %10/%50/%90 70/571/1627 m.

## 14. tur: v12, köşe ve sıranın boğazla kesilen devamı (12 Aralık)

Sahibin işaretleri üzerine `burun.py` birkaç kez yeniden kuruldu. Sırasıyla:
1. Uzun burun "çok sivri" bulundu.
2. Merak görüntüsüyle "aradaki denizi kapatıp geçiş boğazları oluşturacak bir ada" istendi.
3. Köşenin adanın şekline uyması istendi.
4. Adanın "şu sıranın devamı gibi" olması istendi.
5. "Bu onun devamı gibi gözükmüyor" dendi.

Ayrı çizilen ada, ne kadar hizalansa da ayrı bir tümsek gibi duruyordu. Son biçim şöyle kuruldu. Köşedeki sıranın güneybatı ucundan
güney güneybatıya tek bir sırt çizildi; önceki dışa aktarımdaki (3 Aralık) dar dil bu sırtın içinde kaldı. Yükseklik, sıranın
kendi sırt çizgisinden (50 piksel kuzey, 20 piksel doğu) kaydırılarak alındı; böylece aynı doku ve aynı genişlik sürer. Sırt sonra
y ≈ 3077'de kıvrık, hafif verev bir boğazla kesildi (2 ile 4 piksel, yaklaşık 5 ile 9 km). Sırt boğaza doğru eğer gibi alçalır ve
öbür yanda yeniden yükselir. Güney parça (ada, 353 piksel) ile güneydeki çıkıntı arasında da en az 3,5 piksellik boğaz kalır.
Sahibin bu sürümde eklediği çengel ve küçük adacık kaldırıldı (388 piksel).

## 15. tur: boğaz, delikler, maske karşılaştırması, Yunanistan dokusu (12 Aralık)

`bogaz_delik.py`: sahibin işaretlediği boğaz (güneybatı lob ile doğusundaki kol arası) yeniden açıldı (1376 piksel, bağlı).
Sahibin dışa aktarımında ve maske.png'de bu boğaz var; maskenin 16k kaydı burada yaklaşık 8 piksel kaydığı için ada_kiyi.py
boğazı karaya çevirmişti. ada_kiyi.py'den kalan 120 kapalı delik (636 piksel) ve bir iki piksellik yarıklar (420 piksel) doldu.

maske.png kıyısının bütün dünyaya uygulanması (8k'da ölçüldü): IoU 0,967. Maske, şimdiki kıyının ortalama 1,5 piksel (8k,
yaklaşık 7 km) dışına taşar; şimdiki kara maskenin 0,46 piksel dışına taşar. Ortak kalıp: Merak dışa aktarımı kıyıyı her yerde bir
iki piksel geri çeker. En büyük fark Köprü Kıstağı (maskede var, dışa aktarımda yok). Orta adada kayıt kaydığı için maske
uygulanırsa sahibin boğazı kapanır, adacıklar yer değiştirir.

`yunan_ada.py`: orta adanın ve adacıklarının yüksekliği Yunanistan'dan sıfırdan kuruldu (kıyı değişmedi). Ayrıntı betik başında.
Kaynakta deniz payı %29,5 (çoğu körfez ve iç deniz şeritleri); kara %10/%50/%90/%99 44/215/833/1453 m, en yüksek 2404 m.
Zincir: ada_kiyi → bogaz_delik → burun → yunan_ada → adacik → merak_kiyi.

## 16. tur: v13, köşe boğazı ve kıyı inişi (12 Aralık, "hâlâ bıçakla kesilmiş gibi")

İki neden ölçüldü. Birincisi geometri: `burun.py` sırtı tam genişlikte dik bir kanalla kesiyordu; lobun ucu ile adanın kuzey ucu
yaklaşık 14 piksel genişlikte, birbirine paralel iki düz kıyıydı. Şimdi iki yan boğaza doğru incelir (lob 11 px, ada 14 px boyunca,
uçta genişliğin %28'i kalır), boğaz verev (0,2) ve yarı genişliği 2,3 px. İkincisi yükseklik: `yunan_ada.py` kıyıda kaynak
yüksekliğin %30'unu bırakıyordu (rampa 30 km); Mora dağları kıyıda kesiliyordu. Şimdi kıyıda %6 kalır, rampa 25 ile 55 km
gürültülü genişlikte, dar dillerde ve küçük adalarda yerel iç genişliğin 0,9 katına daralır. İç genişliği 25 km'den az olan
adaların tepesi 40 m + 45 m/km iç genişlik (en çok 750 m) hedefine getirilir (20 pikselden küçükler hariç); önceki sürümde burun
adası düz ve özelliksizdi. Yerel genişlik 13 piksellik pencerede ölçülür; 25 piksellik pencerede lobun ucu 2 ile 100 m'lik düz bir
dil olarak kalıyordu, 13 pikselle 100 ile 450 m kabartıyla boğaza iner. Bantlarda kıyı önü ortancaları v12'ye yakın kaldı; fark
bantlarda değil, kıyıda kesilen tepelerin ve boğazın iki düz yakasının kalkmasında. Burundaki benek temizliği 25 piksele genişletildi
(sahibin eklediği karadan kalan 3 piksellik benek kalıyordu).

Ada 6 ve adacıkları, kıyıdan uzaklık bantlarında yükseklik ortancası / %90 / %99 (m):

| Bant | Sahibin üslubu (s2d) | v12 | v13 |
|---|---|---|---|
| 0 ile 3 km | 3 / 23 / 138 | 18 / 68 / 134 | 16 / 61 / 137 |
| 3 ile 6 km | 4 / 43 / 281 | 44 / 171 / 338 | 47 / 163 / 326 |
| 6 ile 12 km | 6 / 87 / 445 | 85 / 315 / 582 | 93 / 315 / 589 |
| 12 ile 25 km | 20 / 192 / 536 | 163 / 553 / 1022 | 166 / 520 / 963 |
| 25 ile 50 km | 98 / 268 / 635 | 300 / 887 / 1462 | 294 / 865 / 1407 |

## 17. tur: v14, Kaynak Sırası'nın güney eteği (12 Aralık)

Sahip: "şu dağların güneyini, kırmızı alanı kabaca, daha uygun bir yüksekliğe çıkaralım, şu an çok düşük, kıyı ovası kimliğini
bozmadan"; ardından "kıyıya doğru seamless bir geçiş lazım", "çok engebeli olmamalı" ve sıranın güneybatı ucunu işaretleyerek "dağlar
da yumuşak geçişli olsun aynı şekilde". İşaret etiketli haritanın 900 × 2000 kırpıntısındaydı; etiketli haritaya FFT korelasyonuyla
oturtuldu (ölçek 0,61, eşleşme 0,91), çokgen 16k'ya `gercek_merak.kayit` ile taşındı (7715 ile 8069 sütun, 2477 ile 2627 satır).
Önce şerit ortancası 61 m'ydi; kıyıdan 25 ile 50 km içeride 82 m.

`kiyi_kabart.py` (zincirde `merak_kiyi.py`'den sonra, s4 → s5) kara üstüne yalnız artı yönde iki adlı kabartı ekler; kıyı ve deniz
değişmez (kara maskesi farkı 0, değişen deniz pikseli 0).

Kıyı kabartısı tam değerde 260 m'dir. Kıyıda eğimsiz sıfırdan başlar ve 55 ile 80 km arasında gürültülü bir genişlikte tam değere
çıkar. Ayrı bir düz ova bandı yoktur, çünkü ilk denemedeki 5 km'lik bant bir çizgi bırakıyordu. Kabartı dağlıkta 350 ile 1100 m
arasında söner. Doku kuzey güney uzanımlı, hafif sırtlı bir gürültüdür ve vadilerde kabartının %75'i kalır; ilk denemedeki %35
sahibe göre fazla engebeliydi.

Dağ eteği şöyle kurulur: her nokta, dağın 1200 m'ye kadarki kesiminden 30 m/km ile alçalan bir koninin altında kalmaz (en çok
70 km). Koni yüzeyi 6 piksel düzleştirilir, eklenen yükseklik 500 m'ye yumuşakça yaklaşır ve kıyıya doğru 45 km içinde söner.
İlk denemede koni doruklardan (4000 m'yi aşan) başlıyordu ve eteği 3700 m kaldırdı; düzleştirmesiz sürüm etek boyunca yuvarlak dilimler
bıraktı. Eteğe eklenen en çok 388 m, toplam kabartı en çok 617 m.

| Kıyıdan uzaklık | Önce (ortanca, m) | Sonra (ortanca, m) |
|---|---|---|
| 0 ile 3 km | 3 | 6 |
| 3 ile 6 km | 10 | 18 |
| 6 ile 12 km | 33 | 47 |
| 12 ile 25 km | 55 | 111 |
| 25 ile 50 km | 82 | 304 |
| 50 ile 100 km (etek) | 280 | 666 |

## 18. tur: v15, Kaynak Sırası'nın güneybatı ucu uzatıldı (12 Aralık)

Sahip: "sırayı böyle biraz daha uzat, uca doğru kalınlığı incelsin, ve denize ulaşmadan bitsin"; "kabaca çizdim ben". İşaret
benim önizleme çerçevemdeydi (960 × 1168); kırmızı piksellerden ve eksen dönüşümünden ölçüldü: (7830, 2501) → (7790, 2528).
Sıra orada zaten 2700 m'ye kadar yüksekti; uzantı payı yaklaşık 12 ile 20 pikseldi.

Denenen ve bırakılanlar: eksen boyunca çizilen sırt (sıranın dokusu kaydırılarak), sivri kesitle ince bir çizik gibi göründü. Geniş
tepeli kesitte uzantı kıyı sönümü yüzünden düz, yatay bir alt kenarla kesildi. Kabartının dağlıkta sönmesi uzantıdan sonraki
yükseklikten hesaplanınca uzantının çevresinde mavi bir kama kaldı; bu düzeltildi, sönüm artık uzatmadan önceki yükseklikten.

v15'te kullanılan yöntem ucun kaydırılmış kopyasıydı. Sahip: "sıra bölünmeden devam etsin, sen kesmişsin". Ucun kendi kuzey güney
vadisi kopyayla yinelenmişti ve uzantı ana sıradan ayrı bir blok gibi kalmıştı. Ayrıca bir yazım hatası vardı: çıktıya yalnız
kabartının değdiği pikseller yazılıyordu. Dağlıkta kabartı sıfır olduğundan uzantının dağ içindeki kısmı hiç yazılmıyor, orijinal
alçak pikseller bir yarık olarak kalıyordu. Bu düzeltildi: uzatmanın değiştirdiği pikseller de yazılır.

## 19. tur: v16, sıra ucu bükmeyle uzatıldı (12 Aralık)

`kiyi_kabart.sira_uzat` artık sürekli bir bükme (sıvılaştırma) yapar. Her nokta, ucun çevresindeki bir çanla (σ 12 px)
ağırlıklandırılarak (9, −15) px geriden örneklenir; en büyük gradyan 0,88 olduğu için katlanma olmaz. Sıra kendi ucunun biçimi ve
dokusuyla uzar, hiçbir parça yinelenmez. Bükme yalnız yükseltir ve kıyıdan 4 ile 20 km arasında söner. Ucun küçük vadisi bükmeyle
uzayıp ince bir yarık oluşturduğu için, bükülen alanda kapamanın 600 m'den derin bulduğu dar çukurlar (yarı genişlik 3 px) doldurulur;
daha sığ yamaç dokusu kalır. Kopya, gri kapama (r 6; uzantıyı şişirdi) ve eksen sırtı denemeleri bırakıldı. 1444 piksel 50 m'den fazla
yükseldi; kıyı ve deniz değişmedi.

## 20. tur: v17, sıra ucu gerçek karşılıkla (12 Aralık)

Sahip: "ucu biraz daha uzat, daha ince bitsin", "mızrak gibi uzamasın, doğal gözükmeli", "hâlâ doğal değil" (uç bölgesini
daireyle işaretledi). Denenip bırakılanlar şunlar:
- Ardışık, enine dar bükmeler: uç tek ve sivri bir dil gibi uzadı ("mızrak").
- Eksen boyunca yükseklik incelmesi: uç düz, sarı bir kamaya döndü.
- Gürültülü bükme: S biçimli, yapay bir uç bıraktı.
- Alçalan tepe kümesi.
Geometrik yamalar burada tutmadı. Kural (CLAUDE.md 3.3) yeniden uygulandı: gerçek bir yerin yükseklik modeli.

`kiyi_kabart.sira_uzat` artık uç bölgesine gerçek bir sıra ucu yerleştirir.
- İlk aday Büyük Kafkasların kuzeybatı ucuydu (Novorossiysk, Anapa). Yüksek kesim eksenin ilk %15'inde bittiği için uç bölgesi
  1000 m'nin altına düştü, bırakıldı.
- Kalan karşılık Yüksek Atlas'ın batı ucudur. Sırt 8,9°B'ye kadar 2500 m'nin üstünde sürer, sonra daralıp tepelere dağılarak alçalır
  ve Ghir Burnu'nda Atlantik'e varır. Güneyinde Sus ovası vardır; bizde bunun karşılığı kıyı şerididir. Uca doğru yürürken kıyı her
  ikisinde de soldadır, bu yüzden ayna gerekmez.
- Eşleme iki noktayla yapılan bir benzerlik dönüşümüdür: (2501, 7830) ↔ 30,93°K 8,45°B ve (2531, 7766) ↔ 30,70°K 9,45°B (kıyıdan
  yaklaşık 40 km içeride). Ölçek kaynak/hedef 0,57, dönme −10°, yükseklik çarpanı 1,15.
- Kaynaktaki deniz aynalanmış karayla doldurulur.
- Ağırlık eksen boyunca %5 ile %35 arasında 0'dan 1'e çıkar ve işaretli dairenin (2520, 7795; yarıçap 34 px, gürültülü) dışında söner.
- Kıyıdan içeri 12 km'lik rampa vardır.

Sonuç: 2672 piksel 50 m'den fazla değişti, uç bölgesinde en yüksek 3594 m; kıyı ve deniz değişmedi.

Ayrıca: çıktıya artık uç adımının alçalttığı pikseller de yazılır (önceden yalnız yükselenler yazılıyordu).

## 21. tur: v18, maske.png kıyıları bütün dünyaya (12 Aralık, "Maske.png kıyılarını uygula", "Köprü hariç")

Yeni adım `maske_kiyi.py`, zincirin başında (delik_doldur → **maske_kiyi** → ada_kiyi → bogaz_delik → burun → yunan_ada → adacik →
merak_kiyi → kiyi_kabart). Maske 16k'ya `gercek_merak.kayit` ile taşınır (bir maske pikseli yaklaşık 0,81 piksel 16k), kara ve deniz
maskeden alınır. Böylece sonraki bütün kıyı adımları (kıyı biçimlendirmesi, deltalar, kabartı, rampalar) yeni kıyıya göre çalışır.

Ölçülen fark (v17 ile maske, 16k): IoU 0,970; maskede kara olup haritada deniz olan 92 340 piksel, tersi 36 341 piksel. Farkın çoğu
kıyı boyunca 2 ile 6 piksellik bir şerittir (Merak dışa aktarımı kıyıyı her yerde geri çekmişti). İki büyük fark köprüyle ilgilidir:
maskede Batı Körfezi'nin batı ağzı kara ile kapalıdır (8573 piksel), haritada açıktır; Köprü Kıstağı (3016 piksel) maskede yoktur.

Hariç tutulanlar: köprü (sahibin isteği; batı ağzı açık kalır, Köprü Kıstağı merak_kiyi'de yine eklenir) ve orta ada (6) çevresi
(ada_kiyi aynı maskeyi orada zaten uygular; sahibin istediği boğaz ve burun sonraki adımlarda korunur).

Sonuç: 82 547 piksel karaya, 29 893 piksel denize döndü. Maske ile IoU 0,970 → 0,996; kalan fark köprü ve orta ada bölgesidir.
Yeni kara şeridi kıyıdan içeri yükselen yüzey ve aynalanmış doku alır (ortanca 7 m, %90 55 m). Sahibin Merak'ta bıraktığı bir
piksellik kara benekleri (96 tane) maskede olmadığı için kalktı; 30 000 pikselden küçük ada sayısı 160'tan 28'e indi (22'si 20
piksel ve üstü). Kıyı biçimlendirmesi yeni kıyıda 567 delta üretti.

## 22. tur: v19, Doğu Havzası kuzey kıyısı yumuşatıldı (12 Aralık, "kıyı çok keskin, biraz yumuşat")

`maske_kiyi.py` içinde `YUMUSAT` çokgeni (sahibin etiketli haritada çizdiği işaret; kıyı boyunca yaklaşık 700 km): maske kıyısı bu çokgende
Gauss ile (σ 6 piksel 16k) yumuşatılır, kenarda 15 piksellik geçiş. Sivri diller kısalır, girintiler dolar; 656 piksel değişti (yaklaşık 2,5 piksel
kayma), kıyının genel şekli aynı. Zincir baştan çalıştı. En yüksek 5500 m, atlas kara %10/%50/%90 67/567/1622 m. Yarımada (parça 7) Apenin
dokusu isteği bu turda yapılmadı.

## 23. tur: v20, Uzun Yarımada Apenin dokusu ve ada boğazı (12 Aralık)

`apenin_yarimada.py` (yunan_ada'dan sonra, adacık'tan önce). Yarımada (parça 7) iki bölge, benzerlik dönüşümüyle İtalya'dan kurulur:
kök ve gövde Abruzzo, Molise, Kampanya Apenini (ölçek 2,3, −44°), kuyruk Kalabriya, Pollino, Sila (ölçek 2,1, −88°); bölgeler 80 piksellik
gürültülü geçişle birleşir. Kaynakta deniz payı %37 (Tiren ve Adriya, ayna dolgusu); bu yerlerde eski araziye %60 dönülür, iç kesimde eski
arazinin %15'i korunur, kıtaya bağlanan kenarda 120 piksellik geçiş (ortama uyum). Ada ağırlık merkezi çevresinde 28° döndürüldü ve
diğer karadan en az 7 piksel (yaklaşık 17 km) uzağa çekilerek boğaz açıldı (2177 → 1739 piksel); yüksekliği Sicilya'nın kuzeydoğusundan
(Peloritani, Nebrodi). Yarımada ortancası 419 → 354 m, %90 775 → 732 m, en yüksek 2413 → 1833 m; ada en yüksek 1311 m. Önceki denemeler:
tek bölge ve ölçek 1,17 kaynakta %53 deniz verdi, eski arazinin payı olmadan ortadan kopuk görünüyordu.

## 24. tur: v21, Sarı Sıradağları'nın doğusundaki ova ve plato (12 Aralık, "çok yapmacık")

`plato_dokusu.py` (apenin_yarimada'dan sonra, adacık'tan önce). Ölçülen sorun: bölge düz bir tabaka (plato ortancası 635 m, çevre 379 m, yerel
kabartma 7 m). Sahip: Sarı Sıradağları Zagros, ön ova Mezopotamya, doğu ucu Anadolu. Karşılık: ovanın çoğu Mezopotamya (Dicle, Fırat, Cezire;
doğu batı aynalı, ölçek 2), doğu ucu ve kuzey uç İç Anadolu (Konya, Kapadokya; kuzey için Eskişehir çevresi, ayrı eşleme noktasıyla kutu
içinde). Kaynak AWS Terrain Tiles z9 (yaklaşık 300 m), hedef piksele Gauss 2 ile ortalanır; yalnız ince doku (yüksek geçiren) alınır, taban
sahibin arazisinin çevre ortancasına çekilmiş hali. Etki alanı: yüksek (çevreden 60 m fazla) ve düz kesim; dağ duvarı ve yarımadanın Apenin
dokulu doğusu (sütun 7940 sonrası) dışarıda. Elenenler: Büyük Ovalar (Sand Hills çizgileri), z7 kaynak (nehir taraçası çizgileri), medyan ve
yapay gürültü (cansız ve yumuşak), kaynak kutusu dışına taşan kuzey (dolgu düz kaldı). Sonuç plato ortancası 635 → 389 m, %90 778 → 458 m, yerel
kabartma ortancası 7,4 → 9,0 m. Sahibin "diğer yerlere dokunma" notuyla çıktı, plato penceresi (y 3300–3900, x 7690–7990) dışında v20 ile
birebir aynıdır (pencere içinde 89 865 piksel değişti; kara farkı 0).


## 25. Yağmuru kesen kıyı sırası (v22, 13 Aralık)

İstek (atlas ekran görüntüsü, kırmızı çember): "şuradaki sırayı yükselt yağmuru kesecek kadar". Atlas `moisture.py` engellenmeyi adım başına
(25 km) tırmanışla ölçer: 300 m'ye kadar geçirgen, üstünde e-katlama 700 m (`dunyam.json` notu). Yani sırt kıyıdan yaklaşık 12 m/km'yi
aşan bir yamaçla yükselmeli. v21'de kıyı sırası 1000 ile 1500 m idi (25 km tırmanış 100 ile 240 m, eşik altı); ana sıra x≈7900'de
kuzeye dönüp kıyıdaki sırayı bırakıyordu.
Yöntem (`yagmur_sirasi.py`): kıyıyı izleyen (kıyıdan ~60 km içeride, gürültülü) sırt profili eklendi, gerçek dokusu Pontus Dağları DEM'inden
(z8, N-S çevrik, E-W aynalı, 40 km bükmeli). İlk denemeler elendi: yükseklik çarpanı (çıplak yumuşak balonlar), doğrudan Pontus
yerleştirme (bir blok gibi, kıyıdan kopuk, kuzeyde çizgi dokular), düz toplama (3600 m tavanlı yayvan kütle).
Sonuç: tepe 2000 ile 3500 m, batı ucu 90 px'te ana sıraya iniyor, doğu ucu 110 px'te incelerek bitiyor. 25 km tırmanış x 7920 ile 8060'ta
350 ile 790 m (v21: 100 ile 610). Zayıf kalan: x≈7980 (346 m), x≈8080 (118, deniz girintisi), x≥8100 (280 ile 400). Atlas yağış sonucu
BİLİNMİYOR; atlas oturumu ölçecek. Kıyı ve deniz değişmedi; 23 929 piksel değişti, hepsi pencere içinde.

v22b: sahibin işareti, sıra ile ana sıra eteği arasında (x 7840 ile 7940) boşluk kaldığını gösterdi. `yagmur_sirasi_bati.py` mevcut kıyı sırtı çizgisini (y≈2530 ile 2550, kıyıdan ~55 px içeride) izleyerek aynı Pontus dokulu sırtı batıya uzattı; önce kıyıya (d0=9) koyulan sürüm kıyıyı uçurum yaptı, elendi. v22 ile piksel bazında maksimum alındı; kara farkı 0, 8 397 piksel değişti. Başka yere dokunulmadı.

## 26. Dinar tipi kuşak (v23, 13 Aralık)

Sahip v22b'yi "çok yapay" buldu; hikâye için `MIKRO_LEVHA_ONERISI.md` yazıldı ve onaylandı ("Dinar tipi kuşağı kur"). `dinar_kusagi.py`, v21 girdisinden (v22 ve v22b
sıraları atıldı) gerçek Dinar Dağları DEM'ini (AWS z8, Dubrovnik kıyısı hizası, +23,5° döndürme, yükseklik 500 m üstünde 2,2 kat) 16k x 7830 ile 8100'e
yerleştirir; kıyıdan 6 ile 55 px içeride ağırlık açılır, doğuda 70 px'te söner. Elenenler: coğrafi eşleme bütün kıyı için (Dinar kıyısı
GD'ya uzanıyor, bizimki D'ya; spiral çizgiler), kıyı uzaklığına göre kaynak kaydırma (körfez çevresinde kıvrım ve yarık dokusu), kuzeyi alçaltan
(%80 tabanlı) karışım. Kuşak 25 km tırmanışı x 7860 ile 8020 arası 405 ile 1074 m. 27 537 piksel değişti, kara farkı 0. Yağış sonucu bilinmiyor.

v24: sahip sıraların ayrı ve paralel olmasını istedi. v23'te kaynak dokusu z8'de eşit yönlü süzülmüştü (σ 2,5 px ≈ 6 km); Dinar sıraları 5 ile 10 km genişliğinde, 15 ile 30 km aralıklı, yani bizim 2,46 km pikselde 2 ile 4 piksel; eşit yönlü süzgeç onları öbeklere çevirdi, 8 px'lik bükme ve döndürme de eksenleri dağıttı. Çözüm: ince süzgeç (σ 1) ve kıyı doğrultusunda yönlü Gauss (boyuna 3,5, enine 0,6 px, %35 süzülmemiş doku karışımı). Boyuna 7 px denendi: fırça darbesi gibi pürüzsüz, elendi. Doğu ucu (x 8000 ile 8040) kaynağın sıra doğrultusu kıyıdan saptığı için hâlâ öbekli.

v25: doğu uç (x 8000 ile 8040) öbekliydi. Yerel kıyı doğrultusuna göre değişen yönlü süzgeç (açı kutuları) tek başına yetmedi; doğuda boyuna σ 8 px ve ince doku payı %10 ile süzgeç uzatıldı (x 7975 ile 8005 arası geçiş). Bedel: doğu ucun tepeleri biraz alçaldı (x 8000'de 25 km tırmanış 883'ten 776 m'ye).

## 27. Sarı Ön Havzası yükseltisi (v26, 13 Aralık)

Atlas isteği: bölgede en soğuk ay 19,5 °C (Köppen eşiği 18), Aw yerine Cwa için +300 ile +600 m. Sahip kutu + modüleli + kıyıdan 400 km'lik rampalı ilk sürümü yapay buldu: "bütün bölgeyi olduğu gibi sadece eşit şekilde yükseltmeyi dene", sonra "sadece o bölge değil, Sarı Dağların doğusunun tamamı, yarımadaya kadar". `sari_ova_yukselt.py`: eşit +600 m toplamsal, kıyı rampası 100 km, yarımada kenarında 90 px. Ortalama +413 m, tepe +600 m. İklim sonucu bilinmiyor.

## 28. Eski çarpışma sırası, Uzun Yarımada ile Sarı Ön Havzası arası (v27, 13 Aralık)

Sahibin isteği: yarımadanın eski bir zamanda karaya çarpmasıyla oluşmuş, aşınmış, boyutlara uygun, platonun doğu ucunda kuzey güney uzanan bir sıra dokusu. Hikâye uyarısı: `HIKAYE.md` bu çarpışmayı 6 MYÖ'ye koyuyor ("Uzun Yarımada sırtı yükselir"); sahip "eski zaman" diyor, `olaylar.py`'de tarih eskiye çekilmeli (seçimim: 40 ile 30 MYÖ, çarpmadan sonra uzun aşınma).
Karşılık: Urallar (eski çarpışma kuşağı, 300 My, kuzey güney, aşınmış uzun sırtlar). Appalaşlar da denendi (`eski_sira.py apalas`), benzer sonuç; Uralı seçtim. `eski_sira.py`: kaynak sırtı satır satır eksene oturtulur (düzleştirme), kuzey güney yansıtmayla uzatılır, kuzey güney yönlü süzgeç (boyuna 7, enine 1,2 px), batı yamaç daha dar (yarımada doğudan batıya bastırdı). Elenenler: doğrudan coğrafi eşleme (yalnız küçük bir kısım dolu), düz kuzey güney eksen (sahip "bu olmamış, platonun dış şekline uygun olsun"), 7'nin batı kenarını izleme (güneyde doğuya kıvrıldı), 420 ve 230 m rölyef (sahip "çok yüksek, aşınmış olmalı"). Son: eksen platonun yumuşatılmış yükseklik eşiğinden (700 m), rölyef tanh ile 260 m'de sınırlı.

## 29. 6 numaralı ada horst-graben ve boğaz adası (v28, 13 Aralık)
Ada 6: ada_horst.py; parmak eksenleri kara maskesinden, horst parmak genişliğiyle orantılı, graben (alçak havzalar) alçak kalır, ince doku korunur (notlar/ada_horst_raporu.json).
Boğaz adası: ada_bogaz.py; sahibin yeşil çokgenine (atlas ekran görüntüsü, ekranın 3,2 ile 3,4 katı 16k piksel) en iyi oturan döndürme ve ölçek (uyum 0,80), kıyı bilerek değişti (notlar/ada_bogaz_raporu.json).

## 30. Ada yayı volkanları (v29, 13 Aralık)
ada_yay.py; sahibin ekranda kırmızıyla işaretlediği üç yer (sol ada, adacık, büyük adanın kuzeydoğusu) 16k'ya eşlendi (ölçek 2,05 ekran pikseli / 16k pikseli; parça 13, 17, 18 merkezleriyle doğrulandı). Gerçek volkan DEM dokusu (Rainier, Adams, St. Helens), yalnız mevcut karada, yeni ada yok; ilk sentetik koni elendi (notlar/ada_yay_raporu.json).

## 31. Büyük adaya genel topografya (v30, 13 Aralık)
ada_yay.py GENEL adımı: sahip "Bu adaya biraz daha topografya eklenebilir" dedi; kıyıdan içeri yükselen +380 m kubbe ve Kuzey Kaskadlar'dan gerçek yüksek geçiren doku (yatay 0,55, dikey 0,55). Büyük volkan hedefi 1500 → 1250 m.
