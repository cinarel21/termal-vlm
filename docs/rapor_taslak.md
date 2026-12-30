# Çalışma raporu (taslak)

> Çalışma metni. Köşeli parantezli `[...]` yerler deney sonuçlarıyla doldurulacak. Sonuç bölümüne yalnızca koşulan deneylerin sayıları girer.

**Başlık:** Termal Görüntülerde Görsel Dil Modellerinin Düşünme Sürecinin Mekanistik Analizi ve İyileştirilmesi: Drone Tespiti Uygulaması

**Hazırlayan:** Elif Beyza Çınar

---

## Özet (taslak)

Düşünen (reasoning) görsel dil modelleri (VLM) bir görüntü hakkında karar vermeden önce uzun bir ara akıl yürütme metni üretir. Bu süreç hesaplama maliyetini artırır ve literatürde düşünce uzadıkça modelin görsel kanıttan uzaklaştığı gösterilmiştir. Termal (kızılötesi) görüntülerde ise VLM'lerin başarımı renkli görüntülere göre belirgin şekilde düşüktür. Bu çalışmada açık ağırlıklı Qwen3-VL-2B-Thinking modelinin termal görüntülerde drone olup olmadığına karar verirken iç temsillerinde neler olduğu mekanistik yorumlanabilirlik araçlarıyla incelenmektedir: kararın düşüncenin hangi anında ve hangi katmanda oluştuğu (logit lens, doğrusal probe), düşünme boyunca dikkatin görüntüye ve drone bölgesine ne kadar yöneldiği (dikkat payı) ve kararın gerçekten termal kanıta dayanıp dayanmadığı (aktivasyon yamalama). 1. aşamada ölçüm altyapısı kurulmuş ve ilk iki soru için deneyler başlatılmıştır. 2. aşamada bu bulgular, modeli yeniden eğitmeden düşünme sürecine müdahale ederek daha kısa ve görsel kanıta daha bağlı akıl yürütme elde etmek için kullanılacaktır.

## 1. Giriş

### 1.1 Motivasyon
- Büyük dil modelleri ve VLM'ler, "düşünme" (chain-of-thought) ile karmaşık sorularda daha başarılı olur; ancak her düşünce tokenı ek süre ve işlem maliyeti demektir.
- Düşünme her zaman gerekli değildir: cevap çoğu zaman düşüncenin erken bir noktasında belirlenmiştir, model buna rağmen yazmaya devam eder (aşırı düşünme).
- Görsel modellerde ek bir sorun vardır: düşünce uzadıkça dikkat görüntüden üretilen metne kayar ve halüsinasyon artar [More Thinking, Less Seeing, 2025].
- Termal görüntü, gece, sis ve duman koşullarında tek güvenilir algı kaynağıdır; savunma ve arama-kurtarma için kritiktir. Buna karşın VLM'ler termalde zayıftır [ThermEval, 2026] ve doğru cevaplarının önemli bir kısmı termal kanıta dayanmaz [Right Answer, Wrong Heat, 2026].
- Drone termal görüntüde genellikle birkaç piksellik sıcak bir lekedir. Bu, modelin gerçekten görüntüye bakıp bakmadığını sınamak için zor ve anlamlı bir test sağlar.

### 1.2 Araştırma soruları
| | Soru | Dönem |
|---|---|---|
| AS1 | Drone kararı iç temsillerde ne zaman (hangi token, hangi katman) oluşuyor? | 1. aşama |
| AS2 | Düşünme boyunca dikkatin görüntüye ve drone bölgesine giden payı nasıl değişiyor? | 1. aşama |
| AS3 | Karar termal kanıttan mı, dil önyargısından mı geliyor? | 2. aşama |
| AS4 | Kararın erken oluştuğunu gösteren iç sinyal gereksiz düşünmeyi kesmek için kullanılabilir mi? | 2. aşama |
| AS5 | Eğitimsiz müdahalelerle (durma yönü, görsel dikkat güçlendirme, termal→RGB temsil kaydırma) daha kısa ve daha doğru düşünme elde edilebilir mi? | 2. aşama |

### 1.3 Katkı (bildiğimiz kadarıyla)
Mekanistik yorumlanabilirlik, düşünme verimliliği ve termal VLM başarımı literatürde ayrı ayrı çalışılmıştır. Bu üçünü birleştirip termal görüntüde düşünen bir VLM'in iç işleyişini inceleyen bir çalışma taramamızda bulunamamıştır (bkz. `literatur.md`, "Boşluk").

## 2. Kuramsal arka plan

### 2.1 Görsel dil modelleri
- Görüntü kodlayıcı (ViT) görüntüyü yamalara böler; her yama bir vektöre dönüşür. Qwen3-VL'de komşu yamalar birleştirilir; bir görüntü tokenı yaklaşık 32×32 piksele karşılık gelir.
- Bu görsel tokenlar metin tokenlarıyla birlikte dil modeline (transformer kod çözücü) verilir. Dil modeli katman katman bir "artık akış" (residual stream) üzerinde çalışır; her katman bu akışa dikkat ve MLP çıktısını ekler.
- Model bir sonraki tokenı son katmandaki temsilden, çıkış (unembedding) matrisiyle kelime olasılıklarına çevirerek seçer.

### 2.2 Düşünen modeller ve bütçe
- "Thinking" modelleri cevaptan önce `<think> ... </think>` arasında akıl yürütme üretir.
- **Bütçe zorlama:** Düşünce belirli bir token sayısında kesilir ve model `DECISION:` ile karara zorlanır. Böylece aynı örnek için farklı düşünme uzunluklarındaki karar karşılaştırılabilir.
- **Kararlı yeterli bütçe (B\*):** Kararın doğru olduğu ve daha büyük hiçbir bütçede bozulmadığı en küçük bütçe. B\* dağılımı, düşüncenin ne kadarının gerçekten gerekli olduğunu gösterir.

### 2.3 Mekanistik yorumlanabilirlik araçları
- **Logit lens:** Ara katmanlardaki temsil doğrudan çıkış matrisine uygulanır; böylece "model bu katmanda olsaydı ne derdi?" okunur. Biz YES ile NO tokenlarının logit farkını katman katman izliyoruz.
- **Doğrusal probe:** Belirli bir katman ve düşünce anındaki temsilden nihai kararı tahmin eden basit bir lojistik regresyon. Yüksek başarı, bilginin o noktada temsilde doğrusal olarak bulunduğunu gösterir.
- **Dikkat payı:** Üretilen her düşünce tokenının dikkatinin ne kadarının görüntü tokenlarına, ne kadarının drone kutusuna karşılık gelen tokenlara gittiği.
- **Aktivasyon yamalama:** Drone'u silinmiş (inpaint) görüntüyle çalıştırılan modelin belirli katmanlarına temiz görüntünün aktivasyonları yerleştirilir; kararın geri gelmesi o katmanın nedensel rolünü gösterir.
- **Ağırlık spektrumu (WeightWatcher):** Her katmanın ağırlık matrisi W için WᵀW'nin özdeğer dağılımına güç yasası uydurulur; üs α, rastgele matris teorisine göre katmanın ne kadar iyi eğitildiğinin veri gerektirmeyen bir göstergesidir (α≈2–6 iyi, büyük α az eğitilmiş) [Martin & Mahoney, 2021]. 2. aşamada karar katmanlarıyla karşılaştırılacak.

## 3. İlgili çalışmalar
Ayrıntılı ve kaynaklı liste: `docs/literatur.md`. Rapor için özet gruplar:
1. **VLM'lerde mekanistik yorumlama:** görsel bilginin hangi katmanlarda işlendiği [Neo vd., ICLR 2025], güvenilirliğin iç devreleri [Where Reliability Lives, 2026].
2. **Düşünme ve görsel temellendirme:** uzun düşüncenin görsel dikkati azaltması [More Thinking, Less Seeing, 2025; Qwen Look Again, 2025].
3. **İç sinyal ve verimlilik:** gizli durumlardan doğruluğun okunabilmesi [Reasoning Models Know When They're Right, 2025], erken çıkış [DEER, FlashThink], yönlendirme ile kısa düşünme [Efficiency Steering, 2025; Halt Vector, 2026].
4. **Termal VLM'ler:** başarısızlık ölçümleri [ThermEval, 2026; RGB-Th-Bench, 2025], doğru cevap–yanlış kanıt sorunu [Right Answer, Wrong Heat, 2026].
5. **Küçük nesne algısı:** modelin nereye bakacağını bilip göremediği bulgusu [ViCrop, ICLR 2025].

## 4. Yöntem

### 4.1 Veri
- **Anti-UAV300** [Jiang vd., 2021]: eşlenmiş RGB ve IR videolar, kare başına `exist` ve `gt_rect` etiketleri, hazır video düzeyinde train/val/test bölmesi. MIT lisansı.
- Bölme korunur: probe'lar train'de eğitilir, eşikler ve müdahale ayarları val'de seçilir. Test; LoRA, ağırlık düzenleme ve sabitlenmiş termal→RGB ayarının ölçümünde kullanılır, ayar seçiminde kullanılmaz.
- Veri özeti: 318 IR/RGB video çifti (train 160, val 67, test 91), drone boyutu medyanı 37,1 piksel; boyut sınıfları: tiny (<16) 1.411, small (<32) 77.917, medium (<96) 213.309, large 270 kutu.

### 4.2 Örnek üretimi
- **Pozitif:** drone kutusunun 4 katı bağlamla kare kırpma (en az 112 px), 448×448'e ölçeklenir.
- **Negatif:** aynı kareden, drone ile örtüşmeyen (IoU = 0) aynı boyutta kırpma.
- **Bozuk (yamalama için):** pozitif kırpmada drone bölgesi OpenCV TELEA inpaint ile silinir.

### 4.3 Model ve istem
- Qwen3-VL-2B-Thinking (Apache-2.0), fp16, greedy çözümleme. Karşılaştırma: Qwen3-VL-2B-Instruct.
- İki istem: serbest ("Bu görüntüde drone var mı?") ve termal ipuçlu (sıcak, kompakt, simetrik leke tarifi). İkisi de `DECISION: YES/NO` ile biter.

### 4.4 Ölçümler
1. Bütçeler {0, 32, 64, 128, 256, 512}: her birinde YES−NO logit farkı ve karar; B\* ve kararsızlık oranı.
2. Logit lens: her bütçede, işaretin bir daha değişmediği ilk katman ("karar katmanı").
3. Probe: düşünce noktaları {0, 16, 32, 64, 128, 256, 512} × katmanlar; doğruluk ve AUROC.
4. Dikkat payı: her düşünce adımında görüntü tokenlarına ve drone bölgesi tokenlarına giden dikkat; ilk 32 ve son 32 token karşılaştırması.

### 4.5 Yazılım
Tüm kod `github.com/cinarel21/termal-vlm` adresindedir. Model gerektirmeyen bileşenler birim testleriyle doğrulanmıştır. GPU deneyleri Kaggle (T4, 16 GB) üzerinde koşulur.

## 5. Bulgular
Ayrıntılı tablolar: `docs/sonuclar.md`.

- 5.1 Veri seti özeti ve örnek görüntüler: `[Şekil: 01_veri_ozeti, 02_termal_rgb_ornekler, 03_kirpmalar]`

### 5.2 AS1: Karar ne zaman oluşuyor?
Val bölmesinden 60 termal ve 60 RGB kırpmada (31 drone'lu, 29 drone'suz) düşünme bütçesi 0'dan 512 tokena çıkınca bulunan drone oranı RGB'de 0.32'den 0.81'e, termalde yalnız 0.03'ten 0.29'a yükseldi. Termalde AUROC 0.96'dan 0.89'a indi. Drone'lu termal kırpmaların %71'inde kararlı doğru karara hiçbir bütçede ulaşılmadı. Karar işareti ortalama 17–21. katmanlarda sabitlendi. `[Şekil: 08_mekanizma, sol]`

### 5.3 AS2: Düşünürken nereye bakıyor?
Görüntüye giden dikkat payı düşüncenin başında 0.075, sonunda 0.018. RGB'de düşüş benzer olduğundan bu tek başına termaldeki başarısızlığı açıklamıyor.

### 5.4 AS3: Karar termal kanıttan mı geliyor?
Drone silinince YES−NO farkı 30 kırpmanın 29'unda düştü (ortalama −3.17 → −7.88): model termal kanıta tepki veriyor, ama bu tepki YES demeye yetmiyor. Görüntü tokenlarının nedensel etkisi 10. katmanda 0.92, 14'te 0.25, 18'den sonra 0. `[Şekil: 08_mekanizma, sağ]`

### 5.5 AS4: İç sinyalle erken durdurma
Katmanı yalnız train içinde seçilen doğrusal probe, ortalama 7 düşünme tokenında 0.95 doğruluk verdi; 202 token düşünen model 0.58 (60 termal kırpma). Drone bilgisi iç temsillerde erkenden var, fakat yazılan karara taşınmıyor. Probe etiketle eğitildiğinden bu, modelin kendisiyle adil bir kıyas değildir.

### 5.6 AS5: Müdahale
17–23. katmanlara uygulanan eğitimsiz müdahalelerin (durma yönü, gözlük, termal→RGB) hiçbiri 40 kırpmada anlamlı iyileşme vermedi. 127 kırpmalık ikinci deneyde müdahaleler erken katmanlara taşındı: termal→RGB kaydırma (10. katman, 0.2) bulunan drone sayısını 39/67'den 51/67'ye çıkardı (düzelen 16, bozulan 4; p = 0.012), drone'suz doğruluk 55/60'tan 54/60'a indi. Bu, yedi koşuldan en iyisidir ve çoklu deneme düzeltmesiyle p ≈ 0.08 olur. Val kontrollerinde ters yön 19/67, iki rastgele yön 29/67 ve 41/67, 20. katmanda aynı doz 34/67. Doz 0.4'e çıkınca model bozuluyor (22/67). Ayar (10. katman, 0.2) ve ölçüt önceden sabitlenip test bölmesinde bir kez koşuldu: bulunan drone 40/91'den 50/91'e çıktı, fakat fark ölçütü sağlamadı (düzelen 19, bozulan 9; p = 0.087). Üç rastgele yön 23, 52 ve 24/91 verdi; biri termal→RGB kadar iyi olduğundan etki yöne özgü sayılamaz. Toplam 19 rastgele yönde sonuç 23–57/91 arasında değişti (ortalama 37); termal→RGB bu dağılımda üçüncü sırada kaldı (p = 0.15). `[Şekil: 09_rastgele_yonler]` Sonuç: termal→RGB kaydırma doğrulanmadı; model 10. katmandaki itmelere çok duyarlı. Gözlük erken katmanlarda da işe yaramadı.

Hedefli LoRA (rank 8, 300 adım, 3 tohum) test bölmesindeki 178 kırpmada, 512 token düşünme ve modelin kendi yazdığı kararla ölçüldü; ölçüt koşudan önce kaydedildi. 8–14. katmanlara uygulandığında bulunan drone 40/91'den 83, 86 ve 85/91'e çıktı; hiçbir drone'lu kırpma bozulmadı (p < 10⁻¹²; çekim düzeyinde 9/10 iyileşme, p = 0.004). Drone'suz doğruluk ise 83/87'den 75–76/87'ye indi (çekim düzeyinde p = 0.031). 17–23. katmanlarda sonuç 47–53/91'de kaldı. Ortalama düşünce uzunluğu 202 tokendan 8–14'te 119–148'e indi. `[Şekil: 10_lora_tam_test]`

LoRA dışında üç yol daha sınandı: modelin kendi doğru düşünceleriyle eğitim, tek bir öğrenilmiş vektör ve eğitimsiz kontrast artırma. Val'de seçilen aday, 10. katmanın çıkışına eklenen 2.048 sayılık vektördü. Test'te üç tohumda da 84/91 drone buldu (düzenlemesiz 40; düzelen 44, bozulan 0; p < 10⁻¹²), drone'suz doğruluk 72–73/87'ye indi. Denge doğruluğu 0.875–0.881; LoRA 8–14'ün (0.893–0.904) biraz altında. LoRA yaklaşık bin kat fazla parametre kullandığından, kazancın büyük kısmının tek bir yöne sığdığı söylenebilir. Val'de aynı uzunlukta 19 rastgele yön 0.685–0.865 denge verdi (ortalama 0.756; öğrenilen vektör 0.886, sıra p = 0.05); vektörün tersi bulunan drone sayısını 36/67'den 7–11/67'ye indirdi.

### 5.7 Yalnız görsel modellerle kıyas
Hatanın görmede mi yoksa dil kısmında mı olduğunu ayırmak için aynı kırpmalar dil modeli olmayan modellerle sınandı. Qwen3-VL'in kendi görsel kodlayıcısının çıktısına eklenen doğrusal sınıflandırıcı 0.961 denge doğruluğu verdi (87/91 drone'lu, 84/87 drone'suz). CLIP 0.955, ince ayarlı ResNet-18 0.906–0.928, DINOv2 0.894, yalnız parlaklık istatistikleri 0.729 verdi. Aynı modelin düşünerek yazdığı cevap 0.697, LoRA 8–14 ile 0.893–0.904'tür. `[Şekil: 11_gorsel_model]` Drone bilgisi dil modeline giriyor, fakat yazılan karara tam taşınmıyor; LoRA 8–14 açığın çoğunu kapatıyor. Sınıflandırıcılar etiketle eğitildiğinden düzenlemesiz modelle kıyas eşit koşulda değildir ve farkın bir kısmı karar eşiğindeki kaymadır.

### 5.7b Başka görsel dil modelleri
Aynı deney, ölçütleri önceden yazılarak Qwen3-VL-4B-Thinking ve InternVL3.5-2B ile yinelendi. Düzenlemesiz modeller 20 ve 36/91 drone buldu. LoRA ile 48 / 77 / 81 ve 56 / 47 / 65; tek vektörle 71 / 63 / 60 ve 55 / 59 / 55 oldu. İki ölçüt de iki modelde sağlandı. Ayrıntı: `docs/sonuclar.md` (E), `docs/veri/diger_modeller/`.

### 5.8 Tartışma
**Neden 8–14?** Yamalama deneyinde görüntü tokenlarının etkisi 10–16. katmanlar arasında sönüyor. 17–23'e uygulanan LoRA, düşünmeden verilen kararı iki tohumda düzeltiyor (79 ve 81/91), fakat model düşününce kazancın çoğu kayboluyor (53/91). 8–14'teki düzeltme düşünceye dayanıyor (79–82 → 83–86/91). Bu, hatanın kararın okunduğu yerde değil, görsel bilginin aktarıldığı yerde olduğu yorumuyla uyumludur; doğrudan kanıtı değildir.

**Düşünmek gerekli mi?** Bu görevde kazanç gösterilemedi. Düzenlemesiz modelde düşünmeden yalnız eşik ayarı 0.911 denge doğruluğu verdi; LoRA 8–14 düşünerek 0.893–0.904, düşünmeden 0.928–0.934. Düşünen model için seçilen eşik ise 0.816'da kaldı. LoRA'nın katkısı, düşünme açık kalacaksa kararı onarması ve düşünceyi kısaltmasıdır.

**Duyarlılık ve yanlış alarm.** LoRA modeli YES yönüne de itiyor: drone'suz bulanık kırpmaların bir kısmında model şekli drone'a yoruyor. Kazanç (43–46 kırpma) kayıptan (7–8 kırpma; bunun 4–7'si yanlış "var", kalanı yazılmamış karar) büyüktür, ama yanlış alarmın pahalı olduğu bir uygulamada bu bedel önemlidir. Bedeli azaltmak için LoRA çarpanı ve drone'suz örneklerin kayıp ağırlığı değiştirildi. Val'de seçilen ayar (ağırlık 3, denge 0.923'e karşı 0.906) test'te doğrulanmadı: 0.855 / 0.910 / 0.904, ağırlıksız LoRA'da 0.893 / 0.904 / 0.904.

**Eğitimsiz müdahaleler.** Hiçbiri doğrulanmadı. 19 rastgele yönün geniş dağılımı, tek bir rastgele kontrolle yapılan yönlendirme iddialarının yanıltıcı olabileceğini gösteriyor.

### 5.9 Sınırlar
Küçük örneklem, aynı videodan birden çok kare ve tek veri seti. Üç modelin dil kısmı da Qwen3 tabanlı; mekanizma ölçümleri yalnız 2B modelinde yapıldı. Görev tam kare tespit değil, kırpma üzerinde var/yok sorusudur. Test bölmesi 10 çekimden oluşur ve LoRA için daha önce de ölçülmüştür.

## 6. 2. aşama planı
- AS5: LoRA 8–14'ün yanlış alarmını azaltmak (ilk deneme doğrulanmadı); başka bir termal veri setinde sınamak.
- Termal ile RGB karşılaştırması; büyük ölçekli deneyler İTÜ UHeM'de; makale.

## 7. Takvim
| Tarih | İş |
|---|---|
| Aralık 2026 | Kaggle'da veri incelemesi, ilk deneme, şekiller |
| Aralık 2026 – Ocak 2027 | IR val üzerinde AS1/AS2 (≈200 kırpma) |
| Ocak 2027 | 1. aşama raporu |

## Kaynaklar (taslak)
BibTeX kayıtları arXiv sayfalarından alınacak; yazar adları elle yazılmayacak. Liste: `docs/literatur.md`.
