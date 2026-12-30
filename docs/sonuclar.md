# Sonuçlar

Yalnızca koşulan deneylerin sayıları. Ortam: Kaggle, T4 GPU, `farhanzzzzz/anti-uav-rgbt` (Anti-UAV300 kopyası).

## 2026-12-14 · Veri seti özeti (`07_figures.py data`)

| Ölçü | Değer |
|---|---|
| Video (IR / RGB) | 318 / 318 |
| Bölme (train / val / test) | 160 / 67 / 91 |
| Etiketli IR drone kutusu | 292.907 |
| Drone boyutu √(w·h), ortanca | 37,1 px (IR kare 640×512) |
| Boyut sınıfları | medium 213.309 · small 77.917 · tiny 1.411 · large 270 |
| Drone görünen kare oranı (ortalama) | %98,6 |

Kopyanın yapısı resmi sürümle aynı: `train|val|test/<video>/{infrared,visible}.{json,mp4}`. Ek olarak `label_new/` klasörü var (incelenmedi).

## 2026-12-14 · İlk deneme (`00_smoke_test.py --n 4`)

Qwen3-VL-2B-Thinking, serbest istem, greedy, en fazla 128 düşünce tokenı. 4 IR pozitif kırpma (test bölmesi, `20190925_111757_1_{1,10,2,3}`, ilk drone'lu kare, hepsi medium). Değer = YES − NO logit farkı.

| Kırpma | B=0 | B=32 | B=64 | B=128 | Karar katmanı (B=0 → 128) | Görüntüye dikkat (ilk 16 / son 16 token) |
|---|---|---|---|---|---|---|
| 1_1 | −4,48 | −5,45 | −8,41 | −7,23 | 22 → 20 | 0,076 / 0,037 |
| 1_10 | −3,33 | −4,70 | −4,08 | −5,45 | 22 | 0,035 / 0,042 |
| 1_2 | −4,69 | −6,42 | −6,98 | −7,80 | 22 → 19 | 0,034 / 0,055 |
| 1_3 | −2,73 | −4,19 | −4,31 | −5,19 | 22 | 0,035 / 0,044 |
| Ortalama | −3,81 | −5,19 | −5,95 | −6,42 | | |

Gözlemler (n = 4, genelleme yok):
- 4/4 kırpmada model her bütçede "drone değil" dedi (hepsi yanlış).
- Düşünce uzadıkça YES−NO farkı daha negatif: yanlış karara güven artıyor.
- Karar katmanı 28 katmanın 19–22. katları.
- Düşüncede "bright spot / blurry shape in the center" ifadesi geçiyor: model nesneyi fark ediyor ama drone olarak adlandırmıyor.
- Görüntüye giden dikkat payı (ilk/son 16 token) %3,4–7,6. Adım adım bakınca (8 token kayan ortalama): 20–60. tokenlarda %10–13'e çıkıyor, 70. tokendan sonra %2–4'e iniyor ([şekil](figures/06_dikkat.png)).
- Düşünce 128 tokenda kesildi, hiçbirinde düşünme bitmedi.

Sınırlar ve sıradakiler: yalnız pozitif örnek olduğu için "her zaman HAYIR" önyargısı ayrılamıyor → negatif kırpmalar; termal ipuçlu istem; daha uzun düşünce (512); val bölmesinde daha çok örnek.

## 2026-12-14 · WeightWatcher (`08_weightwatcher.py`)

Qwen3-VL-2B-Thinking, yalnızca dil modelinin 28 katmanı (katman başına 7 matris: q, k, v, o, gate, up, down), fp32, CPU. Değer = katmandaki matrislerin ortalama α'sı.

| Katmanlar | Ortalama α | Not |
|---|---|---|
| 0–16 | 5,19 | hepsi 4,6–6,0 arası (iyi eğitilmiş bant 2–6) |
| 17–23 | 6,99 | 17: 7,99 · 18: 6,64 · 19: 6,91 · 20: 8,03 · 21: 5,30 · 22: 7,48 · 23: 6,55 |
| 24–27 | 5,54 | |

En yüksek tek matris α'ları: katman 17 (22,3) ve 20 (17,1). Tam tablo: Kaggle çıktısı `ww_alpha_per_layer.csv`.

Gözlem: bandın üstüne çıkan (WeightWatcher'a göre daha az eğitilmiş) katmanlar 17–23; ilk denemede karar katmanı 19–22. Örtüşme ilginç ama n = 4'e dayanıyor; α'nın büyük dil modellerinde yorumu da tartışmalı. 2. aşamada hedefli ince ayar için aday katmanlar.

## 2026-12-14 · Ağırlıkları doğrudan değiştirme (`10_agirlik_duzenleme.py`)

Ortam: bulut makinesi, CPU (4 çekirdek), bf16, model HuggingFace'ten. Veri: Anti-UAV300 kopyası
`CornBac0n/Anti-UAV-RGBT` (HF; yapı resmi sürümle aynı, 318 video), `02_build_crops.py --frames-per-video 2`.
Her videodan ilk seçilen kare: drone'lu kırpma + aynı kareden drone'suz kırpma (`--per-video 1`).
Karar B=0 (düşünmeden hemen "DECISION:" ile zorlanmış), Δ = logit YES − logit NO, istem `free`.
TPR = drone'lu kırpmada Δ>0, TNR = drone'suzda Δ≤0, denge = (TPR+TNR)/2, AUROC Δ'dan.
ΔAUROC için 1000 eşli bootstrap. Dil sağlığı: 6 sabit İngilizce cümlede token başına kayıp (düşük = iyi).
`@-9`: aynı matris türleri, aynı tutulan rank oranı, 8–14. katmanlarda (kontrol).

### Doğrulama taraması (val, 129 kırpma: 67 drone'lu + 62 drone'suz)

| Koşul | AUROC | ΔAUROC %95 | Denge | TPR | TNR | Dil kaybı |
|---|---|---|---|---|---|---|
| düzenlemesiz | 0,975 | | 0,619 | 0,24 | 1,00 | 2,83 |
| WW kuyruğu, α>6 (17–23, 26 matris) | 0,854 | [−0,181, −0,065] | 0,649 | 0,30 | 1,00 | 4,50 |
| aynısı 8–14 | 0,668 | [−0,415, −0,202] | 0,524 | 1,00 | 0,05 | 3,39 |
| %50 rank tut, 49 matris (17–23) | 0,897 | [−0,134, −0,024] | 0,649 | 0,30 | 1,00 | 4,59 |
| aynısı 8–14 | 0,782 | [−0,271, −0,124] | 0,604 | 0,22 | 0,98 | 3,30 |
| %10 rank tut, MLP (17–23, LASER tarzı) | 0,985 | [−0,001, +0,030] | 0,500 | 1,00 | 0,00 | 4,51 |
| aynısı 8–14 | 0,307 | [−0,758, −0,567] | 0,500 | 1,00 | 0,00 | 3,53 |
| WW kuyruğu, yalnız dikkat (17–23, 13 matris) | 0,785 | [−0,269, −0,123] | 0,619 | 0,24 | 1,00 | 3,47 |
| aynısı 8–14 | 0,846 | [−0,194, −0,060] | 0,798 | 0,81 | 0,79 | 2,94 |
| WW kuyruğu, tüm katmanlar (0–27) | 0,131 | [−0,917, −0,756] | 0,191 | 0,27 | 0,11 | 16,24 |

Gözlemler:
- Düzenlemesiz model drone'lu/drone'suz kırpmaları içeride çok iyi ayırıyor (AUROC 0,975) ama eşik 0'da
  drone'ların yalnız %24'üne EVET diyor. Doğrulamada en iyi eşik (Δ = −4,9) ile denge doğruluğu 0,947
  (örneklem içi): hatanın çoğu ayırt etmede değil, karar eşiğinde.
- Hiçbir veri gerektirmeyen düzenleme AUROC'u belirgin artırmadı; hepsi dil kaybını artırdı.
- Aynı düzenleme 17–23'te yapılınca 4 çiftin 3'ünde ayırt etme 8–14'tekinden daha iyi korundu.
  En büyük fark LASER tarzı MLP kırpmada: 17–23'te 0,985, 8–14'te 0,307. İstisna: yalnız dikkat
  matrislerinde kontrol (8–14) daha iyi çıktı ve eşiği kaydırdı (denge 0,798).
- WeightWatcher SVDSmoothing kuralını bütün modele uygulamak modeli çökertiyor (dil kaybı 16,2).
- 17–23'teki "zayıf" (α > 6) matrislerin küçük bileşenleri gürültü değil: atılınca dil bozuluyor.

### Test kümesi (178 kırpma: 91 drone'lu + 87 drone'suz; seçim kuralı teste bakmadan önce)

Seçim kuralı: doğrulamada AUROC'u en yüksek 17–23 düzenlemesi → `frac:17-23:0.1:mlp`. Testte bir kez ölçüldü.

| Koşul | AUROC | ΔAUROC %95 | Denge | TPR | TNR | Dil kaybı |
|---|---|---|---|---|---|---|
| düzenlemesiz | 0,949 | | 0,527 | 0,05 | 1,00 | 2,83 |
| %10 rank tut, MLP (17–23) | 0,964 | [+0,005, +0,026] | 0,500 | 1,00 | 0,00 | 4,51 |
| aynısı 8–14 | 0,381 | [−0,650, −0,490] | 0,500 | 1,00 | 0,00 | 3,53 |

- 17–23 kırpması testte AUROC'u küçük ama anlamlı artırdı (+0,015); 8–14'te ayırt etme çöktü.
- İkisi de eşik 0'da her şeye EVET diyor (Δ hep pozitif); karar için tek başına kullanılamaz.
- Düşünme açıkken (128 token, 8 drone'lu kırpma) düzenlemesiz modelin Δ'ları hep negatif (−21,4 … −1,25).
  %90 atılmış modeller (17–23 ve 8–14) düşüncede yalnız boşluk/yeni satır üretti: 0/8 okunur metin.

### Kıyas çizgisi: yalnız eşik ayarı, ağırlık değişikliği yok (`12_esik_kiyas.py`)

Düzenlemesiz modelin Δ'sı için eşik doğrulamada seçildi (denge doğruluğunu en yükselten orta nokta: Δ = −4,94),
testte bir kez uygulandı. %95 aralık: 2000 bootstrap (sınıf içinde yeniden örnekleme).

| | TPR | TNR | Denge |
|---|---|---|---|
| eşik 0 | 0,05 | 1,00 | 0,527 |
| eşik −4,94 (val'de seçildi) | 0,87 | 0,94 | **0,905** [0,861, 0,945] |

Sorunun büyük kısmı ayırt etmede değil, karar eşiğinde. Her ağırlık düzeltmesi bu kıyas çizgisiyle karşılaştırılmalı.

## 2026-12-14 · Hedefli LoRA (`11_lora_hedefli.py`)

Aynı bütçe: rank 8, 7 matris türü × 7 katman = 2.179.072 eğitilebilir parametre (modelin ~%0,1'i), 300 adım,
AdamW 1e-4, eğitim bölmesinden 609 kırpma (her videodan 2 kare; val/test videolarından ayrı). Kayıp: B=0'da
[NO, YES] logitleri üzerinde çapraz entropi, sırayla drone'lu/drone'suz. Ana ağırlıklar donuk. Tek tohum (0).

| Koşul (test, 178) | AUROC | Denge (eşik 0) | TPR | TNR | Dil kaybı | Denge (val'de seçilen eşik) |
|---|---|---|---|---|---|---|
| düzenlemesiz | 0,949 | 0,527 | 0,05 | 1,00 | 2,83 | 0,905 (eşik −4,94) |
| LoRA 17–23 | 0,963 | 0,769 | 0,55 | 0,99 | 2,84 | 0,927 (eşik −2,94) |
| LoRA 8–14 (kontrol) | 0,982 | **0,928** | 0,87 | 0,99 | 2,84 | 0,938 (eşik −2,19) |

Doğrulamada (129): LoRA 17–23 denge 0,873 (TPR 0,75), LoRA 8–14 denge 0,925 (TPR 0,85).

Eşli bootstrap (2000, sınıf içi), test:
- Eşik 0'da 8–14 − 17–23: +0,159 [+0,110, +0,209] → anlamlı.
- Eşik 0'da 8–14 − yalnız eşik ayarı (düzenlemesiz, −4,94): +0,023 [−0,016, +0,067] → fark yok.
- Val eşiğiyle LoRA − yalnız eşik ayarı: 17–23 +0,022 [−0,001, +0,049]; 8–14 +0,032 [−0,001, +0,071] → fark yok.

Gözlemler:
- İkisi de dili bozmadı (2,83 → 2,84); kırpmanın tersine (2,9–4,6).
- Beklentinin tersine kontrol katları (8–14) çok daha iyi çıktı. Olası açıklama: logit lense göre drone kanıtı
  8–17'de oluşuyor; ek parça orada sinyali güçlendirip üst katlara taşıyor olabilir. 17–23 kırpmada "kararın yeri"
  gibi davrandı (kırpılınca ayırt etme korundu), ama düzeltmenin en etkili olduğu yer orası değil.
- 8–14 LoRA modelin kendi cevabıyla (eşik 0) yalnız eşik ayarı kadar iyi; dışarıdan eşik gerektirmiyor.
- Sınırlar: tek tohum, tek bütçe (rank 8, 300 adım). Sırada: her 7'li blokta (0–6, 7–13, 14–20, 21–27) ve 3 tohumla
  katman taraması; düşünme açıkken (B>0) değerlendirme.

## 2026-12-14 · Doz–cevap: 17–23 MLP kırpması (`10_agirlik_duzenleme.py`)

Önceden yazılmış kural: doğrulamada eşik 0'daki denge doğruluğu en yüksek tutulan oran seçilir (eşitlikte büyük oran),
testte o oran + 8–14 kontrolü bir kez ölçülür.

Doğrulama (129), 17–23'te yalnız MLP matrisleri (21 matris), tutulan rank oranı ρ:

| Atılan pay (1−ρ) | AUROC | Denge | TPR | TNR | Δ+ | Δ− | Dil kaybı |
|---|---|---|---|---|---|---|---|
| 0 (düzenlemesiz) | 0,975 | 0,619 | 0,24 | 1,00 | −1,55 | −9,04 | 2,83 |
| %50 | 0,981 | 0,657 | 0,31 | 1,00 | −0,30 | −5,30 | 3,01 |
| %70 | 0,986 | 0,746 | 0,49 | 1,00 | +0,89 | −3,16 | 3,76 |
| **%80** | 0,987 | **0,953** | 0,97 | 0,94 | +2,34 | −0,72 | 4,18 |
| %90 | 0,985 | 0,500 | 1,00 | 0,00 | +2,93 | +0,92 | 4,51 |

Test (178), seçilen %80:

| Koşul | AUROC | Denge | TPR | TNR | Dil kaybı |
|---|---|---|---|---|---|
| düzenlemesiz | 0,949 | 0,527 | 0,05 | 1,00 | 2,83 |
| %80 kırpma, 17–23 MLP | 0,962 | **0,904** | 0,95 | 0,86 | 4,18 |
| aynısı 8–14 | 0,385 | 0,500 | 1,00 | 0,00 | 3,35 |

- Kırpma arttıkça iki sınıfın Δ'sı da yukarı kayıyor (terazi "evet"e); ayırt etme (AUROC) neredeyse sabit.
  "Hayır" itmesinin bir kısmı 17–23'ün MLP matrislerinin küçük tekil bileşenlerinde.
- Testte %80 kırpma yalnız eşik ayarı kadar iyi (0,904'e karşı 0,905); 8–14'te aynı işlem ayırt etmeyi yıkıyor.
- Bedeli: dil kaybı 2,83 → 4,18; düşünme açıkken (128 token, 8 drone'lu kırpma) 0/8 okunur metin, yalnız boş satır.
  Yani düzeltme yalnız düşünmeden zorlanan kararda geçerli.

## 2026-12-14 · Düşünme açıkken LoRA 8–14 (ön sonuç, koşu yarıda durduruldu)

`10_agirlik_duzenleme.py --adapter runs/lora_8_14/adapter --split test --per-video 1 --limit 16 --think-n 8 --think-neg --think-budget 128`, 128 token düşünme,
sonra zorlanmış "DECISION:" ile Δ = logit(YES) − logit(NO). Koşu 8 drone'lu + 4 boş kırpmadan sonra durduruldu;
sonuçlar JSON'a yazılmadı, yalnız günlükte (log) var.

| Model | Drone'lu kırpmada Δ > 0 | Boş kırpmada Δ < 0 |
|---|---|---|
| düzenlemesiz (aynı 8 + 8 kırpma) | 0/8 | 8/8 |
| LoRA 8–14 | 7/8 | 4/4 (Δ ≈ −19) |

- LoRA 8–14, drone'lu kırpmalarda Δ: +2,00, +10,00, +5,25, +8,75, +0,38, +8,50, +4,62, −6,75.
  Düşünme metninde açıkça "YES" yazılan kırpma 2/8; diğerlerinde karar zorlanmış adımda YES tarafında.
- Az örnek ve tek koşu: ön sonuç. Tam test (bütün test kümesi, 17–23 ile birlikte) sırada.


## 2026-12-21 · Gözlük: düşünürken görüntüye dikkati güçlendirme (`09_dusunce_mudahale.py`)

Kaggle T4, val bölmesi, 4 drone'lu + 3 drone'suz kırpma (aynı karelerden), en çok 256 düşünce tokenı.
Müdahale yalnız düşünce üretilirken, 17–23. katmanlarda görüntü tokenlarının dikkat skoruna log(α) eklenerek yapıldı;
karar düşünce bittikten sonra müdahalesiz okundu. Ham veri: `veri/gozluk/mudahale_results.json`.

| Koşul | Drone'lu doğru | Drone'suz doğru | Ort. Δ (drone'lu) | Ort. Δ (drone'suz) | Görüntüye dikkat (ort. / son 32) | Ort. uzunluk | Biten düşünce |
|---|---|---|---|---|---|---|---|
| base | 0/4 | 3/3 | −11.54 | −22.24 | 0.046 / 0.020 | 141 | 5/7 |
| α=2 | 1/4 | 3/3 | −10.48 | −22.33 | 0.045 / 0.021 | 141 | 5/7 |
| α=4 | 0/4 | 3/3 | −9.57 | −21.86 | 0.045 / 0.020 | 145 | 5/7 |

- Drone'lu örneklerde Δ ortalaması α ile birlikte YES yönüne kayıyor (−11.5 → −10.5 → −9.6), drone'suzlar değişmiyor.
- Ancak bu kayma esas olarak tek bir örnekten geliyor (`…46_1_5`: base −18.3, α=2'de +0.95 → doğru); diğerlerinde etki küçük ya da ters.
- Ölçülen dikkat payı neredeyse değişmedi; güçlendirme kalıcı bir "görüntüye bakma" alışkanlığına dönüşmüyor.
- Sonuç: 7 örnekle etki kararsız; gözlük tek başına termal drone kararını düzeltmiyor. Daha büyük örneklem `06_intervene.py` ile koşuluyor.

## 2026-12-21 · Düşünme açıkken düzenlemesiz model, tam test (`10_agirlik_duzenleme.py --think-n 30 --think-neg`)

Test bölmesi, 30 drone'lu + 30 drone'suz, 128 token düşünme sonrası zorlanan karar. Ham veri: `veri/think_base/`.

| | Drone'lu Δ>0 | Drone'suz Δ≤0 | Ort. Δ drone'lu | Ort. Δ drone'suz | Ort. düşünce |
|---|---|---|---|---|---|
| Düzenlemesiz | 3/30 | 29/30 | −9.26 | −19.92 | 121 token |

Düşünmeden (B=0) okunan aynı model (178 kırpma): TPR 0.05, TNR 1.00, AUROC 0.952, en iyi eşikte denge 0.927.
Model drone'lu ve drone'suzu iç temsilde ayırıyor (AUROC yüksek) ama düşünse de düşünmese de neredeyse hep "NO" diyor.

## 2026-12-21 · Düşünme açıkken LoRA, tam test (Kaggle T4, fp16)

LoRA'lar GPU'da yeniden eğitildi (aynı ayar: rank 8, 300 adım, 7 matris × 7 katman, tohum 0; ~1 dk eğitim).
Düşünmeden (B=0) test sonuçları 14 Aralık CPU koşusunu tekrarladı:

| Koşul (test, 178, B=0) | AUROC | Denge (eşik 0) | TPR | TNR | Dil kaybı |
|---|---|---|---|---|---|
| düzenlemesiz | 0.952 | 0.527 | 0.05 | 1.00 | 2.84 |
| LoRA 17–23 | 0.963 | 0.774 | 0.56 | 0.99 | 2.85 |
| LoRA 8–14 | 0.983 | **0.934** | 0.87 | 1.00 | 2.84 |

Asıl soru: model önce 128 token **düşündükten sonra** karar bozuluyor mu? (test, 30 drone'lu + 30 drone'suz, aynı kırpmalar)

| Koşul | Drone'lu doğru | Drone'suz doğru | Denge | Ort. Δ drone'lu | Ort. Δ drone'suz | Ort. düşünce |
|---|---|---|---|---|---|---|
| düzenlemesiz | 3/30 | 29/30 | 0.53 | −9.26 | −19.92 | 121 |
| LoRA 17–23 | 9/30 | 29/30 | 0.63 | −6.79 | −17.47 | 106 |
| LoRA 8–14 | **23/30** | 28/30 | **0.85** | +1.62 | −16.89 | 108 |

- LoRA 8–14'ün kazancı düşünce boyunca korunuyor: drone'lu doğru 3/30 → 23/30, drone'suzda kayıp yalnız 1 örnek.
- Düşünce metni okunabilir kalıyor ve dil kaybı değişmiyor (2.84); 17–23 MLP kırpmasında olduğu gibi düşünce bozulmuyor.
- Düşünce biraz kısalıyor (121 → 108 token).
- Karar katmanlarına (17–23) yapılan aynı bütçeli LoRA çok daha zayıf: karar orada "okunuyor" ama hata daha erken,
  görsel bilginin dile aktarıldığı orta katmanlarda (8–14) oluşuyor olabilir. Bu, yamalama deneyiyle sınanacak.
- Ham veri: `veri/gpu_lora_*`, `veri/think_lora_*`.

### Tohum tekrarı (tohum 0, 1, 2; diğer her şey aynı)

| Katmanlar | Tohum | B=0 AUROC | B=0 denge | B=0 TPR / TNR | Düşünce sonrası drone'lu | Düşünce sonrası drone'suz | Dil kaybı |
|---|---|---|---|---|---|---|---|
| 8–14 | 0 | 0.983 | 0.934 | 0.87 / 1.00 | 23/30 | 28/30 | 2.840 |
| 8–14 | 1 | 0.983 | 0.928 | 0.88 / 0.98 | 26/30 | 28/30 | 2.839 |
| 8–14 | 2 | 0.981 | 0.933 | 0.90 / 0.97 | 26/30 | 28/30 | 2.844 |
| 17–23 | 0 | 0.963 | 0.774 | 0.56 / 0.99 | 9/30 | 29/30 | 2.846 |
| 17–23 | 1 | 0.969 | 0.905 | 0.87 / 0.94 | 11/30 | 29/30 | 2.846 |
| 17–23 | 2 | 0.966 | 0.916 | 0.89 / 0.94 | 14/30 | 28/30 | 2.846 |
| düzenlemesiz | – | 0.952 | 0.527 | 0.05 / 1.00 | 3/30 | 29/30 | 2.840 |

Üç tohumun ortalaması, düşünce sonrası drone'lu doğru: **8–14: 25.0/30**, **17–23: 11.3/30**, düzenlemesiz 3/30.

- 8–14 sonucu tohumdan bağımsız: düşünmeden de düşünerek de kararlı.
- **Düzeltme (25 Aralık):** burada önce 178 kırpmalık B=0 sonucu ile 60 kırpmalık düşünme sonucu kıyaslanmıştı.
  Aynı 30 drone'lu kırpmada B=0 → düşünce sonrası doğru sayısı:

  | | Tohum 0 | Tohum 1 | Tohum 2 |
  |---|---|---|---|
  | LoRA 8–14 | 23 → 23 | 23 → 26 | 24 → 26 |
  | LoRA 17–23 | 7 → 9 | 22 → 11 | 24 → 14 |

  17–23'te düşünmeyle gelen kayıp üç tohumun ikisinde var; tohum 0 düşünmeden de zayıftı. 8–14 hiçbir tohumda kaybetmiyor.
- Olası açıklama: geç katmandaki düzeltme düşünce metni uzadıkça etkisini yitiriyor. Bu bir yorumdur, ayrıca sınanmadı.
- Sınır: 60 kırpma, 3 tohum, tek model, tek veri seti.

## 2026-12-25 · Mekanizma deneyleri (`03`, `04`, `05`, `06`; Kaggle T4, 21 Aralık koşusu)

Val bölmesi. Ana ölçüm: 60 termal + 60 RGB kırpma (31 drone'lu + 29 drone'suz, 16 video). Yamalama: her birinde 30 drone'lu
kırpma (15 video). Aynı videodan birden çok kare olduğu için örnekler tam bağımsız değil. Veri: `veri/mekanizma/`.

![Mekanizma özeti](figures/08_mekanizma.png)

### Ne zaman? Düşünme bütçesine göre karar

| Düşünülen token | 0 | 32 | 64 | 128 | 256 | 512 |
|---|---|---|---|---|---|---|
| Termal: bulunan drone (TPR) | 0.03 | 0.03 | 0.16 | 0.19 | 0.23 | 0.29 |
| Termal: TNR | 1.00 | 1.00 | 0.97 | 0.97 | 0.97 | 0.90 |
| Termal: AUROC | 0.961 | 0.961 | 0.922 | 0.895 | 0.893 | 0.892 |
| RGB: bulunan drone (TPR) | 0.32 | 0.48 | 0.58 | 0.71 | 0.77 | 0.81 |
| RGB: TNR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| RGB: AUROC | 0.994 | 0.999 | 0.997 | 0.989 | 0.989 | 0.989 |

- Düşünmek RGB'de drone bulmayı 0.32'den 0.81'e çıkarıyor; termalde yalnız 0.03'ten 0.29'a.
- Termalde düşündükçe ayırt etme gücü (AUROC) artmıyor, 0.96'dan 0.89'a iniyor.
- Termal drone'lu kırpmaların %71'inde kararlı doğru karara hiçbir bütçede ulaşılmıyor (B\* yok).
- Karar işareti ortalama 21. katmanda (B=0) ve 17. katmanda (B=512) sabitleniyor.

### Nereye bakıyor? Görüntüye giden dikkat payı (ilk 32 → son 32 token)

Termal 0.075 → 0.018, RGB'de drone'lu 0.079 → 0.022. Düşüş iki modalitede benzer; termaldeki başarısızlığı tek başına açıklamıyor.

### Neden? Aktivasyon yamalama (B=0)

Drone'u silinmiş görüntüde, bir katmandaki görüntü tokenları temiz görüntününkiyle değiştiriliyor. Tabloda YES−NO farkının ne kadarının
geri geldiği var: (yamalı − bozuk) / (temiz − bozuk), ortalamalar üzerinden.

| Katman | 4 | 8 | 10 | 12 | 14 | 16 | 18+ |
|---|---|---|---|---|---|---|---|
| Termal, tüm görüntü | 0.95 | 0.93 | 0.92 | 0.58 | 0.25 | 0.13 | 0.00 |
| Termal, yalnız drone bölgesi | 0.58 | 0.50 | 0.35 | 0.10 | 0.05 | 0.02 | 0.00 |
| RGB, tüm görüntü | 0.93 | 0.86 | 0.83 | 0.35 | 0.07 | 0.05 | 0.00 |
| RGB, yalnız drone bölgesi | 0.70 | 0.62 | 0.50 | 0.08 | 0.03 | 0.01 | 0.00 |

- Model termalde de drone'a tepki veriyor: drone silinince Δ −3.17'den −7.88'e iniyor (30 kırpmanın 29'unda). Sorun hiç görmemesi değil,
  gördüğünün YES demeye yetmemesi.
- Görüntü tokenlarının karara etkisi 10–16. katmanlar arasında bitiyor, 18'den sonra sıfır. Bilgi o noktada metin tokenlarına geçmiş oluyor.
- LoRA 8–14'ün düşünmeye dayanıklı, 17–23'ün zayıf olması bununla uyumlu. Yamalama düşünmeden okunan kararda yapıldı; LoRA etkisinin
  nedeni olduğunu tek başına kanıtlamaz.

### Eğitimsiz müdahaleler (40 kırpma: 21 drone'lu + 19 drone'suz, modelin kendi yazdığı karar)

| Koşul (katman) | Drone'lu doğru | Drone'suz doğru | Düzelen / bozulan | p (işaret testi) | Ort. düşünce |
|---|---|---|---|---|---|
| müdahalesiz | 8/21 | 16/19 | – | – | 207 |
| durma yönü 0.05 (20) | 6/21 | 16/19 | 1 / 3 | 0.62 | 207 |
| durma yönü 0.1 (20) | 8/21 | 17/19 | 3 / 2 | 1.00 | 214 |
| gözlük ×2 (17–23) | 9/21 | 17/19 | 3 / 1 | 0.62 | 205 |
| gözlük ×4 (17–23) | 9/21 | 17/19 | 4 / 2 | 0.69 | 234 |
| termal→RGB 0.05 (20) | 10/21 | 16/19 | 2 / 0 | 0.50 | 234 |

- Hiçbiri anlamlı bir iyileşme vermedi; durma yönü düşünceyi kısaltmadı. Karar yazmadan biten çıktılar yanlış sayıldı.
- Yamalamaya göre gözlük ve termal→RGB geç katmanlara uygulanmıştı: 18'den sonra görüntü tokenları karara etki etmiyor.
  Sıradaki deney aynı müdahaleleri 8–14'e taşıyor (`notebooks/04_dogru_katman.ipynb`).

### Erken durdurma (düzeltilmiş)

Probe katmanı artık yalnız train içinde, video gruplu çapraz doğrulamayla seçiliyor (27. katman; önceki koşuda değerlendirme kümesine
bakılarak seçilmişti). Düzeltmeden sonra da sonuç aynı: ortalama 7 tokende 0.95 doğruluk; 202 token düşünen model 0.58 (60 termal kırpma, 16 video).

- Drone bilgisi iç temsillerde neredeyse en baştan okunabiliyor; model bunu yazdığı karara taşıyamıyor.
- Probe etiketle eğitiliyor, model eğitilmiyor. Yani bu "daha az düşünmek daha iyi" kanıtı ya da aynı modelin adil kıyası değil.

## 25 Aralık: müdahaleleri doğru katmana taşıma

Kaggle T4 ×2, val'in 67 videosundan birer kare: 127 termal kırpma (67 drone'lu, 60 drone'suz). Model serbestçe düşünüp kararını kendisi yazıyor (en çok 512 token).
Ham kararlar ve özet: `docs/veri/dogru_katman/`; hesap: `scripts/14_mudahale_kiyas.py`. p: aynı kırpmalarda iki yönlü işaret testi, drone'lular;
"çekim p" aynı çekimin videolarını tek sayar (26 çekim).

| Koşul (katman) | Drone'lu doğru | Düzelen / bozulan | p | çekim p | Drone'suz doğru |
|---|---|---|---|---|---|
| müdahalesiz | 39/67 | – | – | – | 55/60 |
| gözlük ×2 (8–14) | 34/67 | 4 / 9 | 0.27 | 0.29 | 56/60 |
| gözlük ×4 (8–14) | 35/67 | 5 / 9 | 0.42 | 0.39 | 54/60 |
| termal→RGB 0.05 (10) | 44/67 | 10 / 5 | 0.30 | 0.45 | 54/60 |
| termal→RGB 0.1 (10) | 44/67 | 10 / 5 | 0.30 | 0.23 | 54/60 |
| **termal→RGB 0.2 (10)** | **51/67** | 16 / 4 | 0.012 | 0.039 | 54/60 |
| geç kontrol: gözlük ×4 (17–23) | 37/67 | 8 / 10 | 0.82 | 0.75 | 58/60 |
| geç kontrol: termal→RGB 0.1 (20) | 34/67 | 3 / 8 | 0.23 | 0.34 | 55/60 |

- **Umut verici, henüz kanıt değil:** termal→RGB 0.2, eğitim olmadan bulunan drone oranını 0.58'den 0.76'ya çıkardı, yanlış alarm artmadan.
  Ancak yedi koşuldan en iyisi; çoklu deneme düzeltmesiyle (Bonferroni) p ≈ 0.08. Drone'lu ve drone'suz birlikte p = 0.052.
- Aynı doz (0.1) 10. katmanda 44, 20. katmanda 34 doğru: yön yamalamanın öngördüğü gibi. Geç katmanda 0.2 henüz denenmedi.
- **Gözlük erken katmanda da işe yaramadı.** Yerin yanlış olması gözlüğün başarısızlığını açıklamıyor.
- Müdahalesiz oran (0.58) yukarıdaki bütçe tablosundan (0.29) farklı: burada kırpmalar farklı ve karar zorla okunmuyor, modelin yazdığı karar sayılıyor.
- Eksik kontroller `notebooks/05_t2r_kontrol.ipynb` içinde koşuluyor: rastgele yön, ters yön, geç katmanda 0.2, daha yüksek doz.

### Kontroller (val)

> **Güncelleme:** Buradaki "yön önemli" yorumu test koşusunda doğrulanmadı; aşağıdaki test sonucuna bakın.

Aynı 127 kırpma, aynı düzen (`docs/veri/t2r_kontrol/`). p: müdahalesize karşı, drone'lular.

| Koşul (katman) | Drone'lu doğru | Düzelen / bozulan | p | Drone'suz doğru | Karar yazılmayan | Ort. token |
|---|---|---|---|---|---|---|
| müdahalesiz | 39/67 | – | – | 55/60 | 17 | 202 |
| **termal→RGB 0.2 (10)**, önceki koşu | **51/67** | 16 / 4 | 0.012 | 54/60 | 13 | 195 |
| termal→RGB 0.3 (10) | 46/67 | 16 / 9 | 0.23 | 57/60 | 10 | 175 |
| termal→RGB 0.4 (10) | 22/67 | 8 / 25 | 0.005 | 54/60 | 33 | 228 |
| ters yön −0.2 (10) | 19/67 | 2 / 22 | < 0.001 | 58/60 | 22 | 213 |
| rastgele yön A, 0.2 (10) | 29/67 | 2 / 12 | 0.013 | 58/60 | 17 | 199 |
| rastgele yön B, 0.2 (10) | 41/67 | 10 / 8 | 0.82 | 55/60 | 14 | 195 |
| geç katman 0.2 (20) | 34/67 | 5 / 10 | 0.30 | 56/60 | 22 | 208 |

- **Yön önemli:** ters yön drone bulmayı yarıya indiriyor, iki rastgele yön iyileştirmiyor. Termal→RGB 0.2, aynı kırpmalarda her iki rastgele yönden de iyi
  (24'e 2 ve 14'e 4; p < 0.001 ve p = 0.031).
- **Katman önemli:** aynı doz 20. katmanda işe yaramıyor (19'a 2, p < 0.001). Yamalamanın gösterdiği aralıkla uyumlu.
- **Doz dar:** 0.2–0.3 iyi, 0.4 modeli bozuyor (karar yazamama 17'den 33'e).
- Sınır: yalnız iki rastgele yön denendi ve 0.2 dozu yine bu val kırpmalarında seçildi. Bağımsız doğrulama test bölmesinde yapılacak.

### Test planı (koşudan önce yazıldı, 25 Aralık)

- **Ayar sabit:** termal→RGB, 10. katman, 0.2; yön yine 40 train karesinden. Test sonucuna bakılarak hiçbir ayar değiştirilmeyecek.
- **Veri:** test'in 91 videosundan birer kare (91 drone'lu, 84 drone'suz termal kırpma). Termal→RGB test'te hiç koşulmadı, dozu ve katmanı val'de seçildi. Bölme bütünüyle el değmemiş değil: LoRA, ağırlık düzenleme ve düzenlemesiz model daha önce test kırpmalarında ölçüldü.
- **Ana ölçüt:** drone'lularda doğru sayısı, müdahalesize karşı iki yönlü işaret testi, α = 0.05. Tek ana karşılaştırma. Çekim düzeyindeki test de verilecek.
- **İkincil:** drone'suz doğruluk; yeni üç rastgele yönle karşılaştırma (tohum 2, 3, 4).
- Sonuç ne çıkarsa çıksın buraya yazılacak. Defter: `notebooks/06_test_t2r.ipynb`.

### Test sonucu: doğrulanmadı

175 test kırpması, 91 video, yalnız 10 çekim. Ayar ve ölçüt yukarıdaki plandaki gibi, değişiklik yok. Ham veri: `docs/veri/test_t2r/`. p'ler müdahalesize karşı, drone'lular.

| Koşul (10. katman) | Drone'lu doğru | Düzelen / bozulan | p | çekim p | Drone'suz doğru | Karar yazılmayan |
|---|---|---|---|---|---|---|
| müdahalesiz | 40/91 | – | – | – | 80/84 | 23 |
| **termal→RGB 0.2** (ana karşılaştırma) | **50/91** | 19 / 9 | **0.087** | 0.73 | 77/84 | 25 |
| rastgele yön C (tohum 2) | 23/91 | 3 / 20 | < 0.001 | 0.07 | 84/84 | 12 |
| rastgele yön D (tohum 3) | 52/91 | 21 / 9 | 0.043 | 0.45 | 76/84 | 34 |
| rastgele yön E (tohum 4) | 24/91 | 6 / 22 | 0.004 | 0.02 | 83/84 | 35 |

- **Ana ölçüt sağlanmadı** (p = 0.087 > 0.05). Artış val'deki 18 puandan 11 puana indi, drone'suz doğru 80'den 77'ye düştü.
- **Yöne özgü değil:** rastgele yön D termal→RGB kadar iyi (termal→RGB'ye karşı 11'e 13, p = 0.84). Val'de yalnız iki rastgele yön denenmişti; bu, yöne özgü demek için azmış.
- Ortaya çıkan: 10. katmanda görüntü tokenlarına 0.2 büyüklüğünde herhangi bir itme kararı çok oynatıyor (rastgele yönlerde 23–52/91).
  Bu kararsızlık içinde termal→RGB'nin katkısı ayırt edilemiyor.
- Ayar test'e bakılarak değiştirilmeyecek. Eğitimsiz müdahalelerin hiçbirinin termali güvenilir biçimde iyileştirdiği gösterilemedi; LoRA 8–14 sonucu bundan etkilenmiyor.
- **Keşif amaçlı ek koşu** (`notebooks/07_rastgele_dagilim.ipynb`): 16 rastgele yön daha (tohum 5–20). Amaç termal→RGB'nin rastgele yönler arasındaki sırasını görmek; yukarıdaki test kararını değiştirmez.

## 26 Aralık: rastgele yönlerin dağılımı (keşif)

Test kırpmalarında, 10. katman ve 0.2 dozda toplam 19 rastgele yön (tohum 2–20). Veri: `docs/veri/rastgele_yon/`, `docs/veri/test_t2r/`; hesap: `scripts/15_rastgele_dagilim.py`.

![Rastgele yönler](figures/09_rastgele_yonler.png)

- Bulunan drone 23 ile 57/91 arasında; ortalama 37.2, ortanca 35 (müdahalesiz 40, termal→RGB 50).
- 19 yönün 2'si en az termal→RGB kadar iyi: sıra p = (2+1)/(19+1) = 0.15. Ortalama bir rastgele yönden iyi görünüyor, ama şanstan ayırt edilemiyor.
- En iyi rastgele yön (tohum 20, 57/91) 19 denemenin en iyisi olduğu ve test'te seçildiği için bir yöntem olarak sunulmaz.
- Yöntem dersi: yönlendirme deneylerinde bir iki rastgele kontrol yetmiyor.

## 26 Aralık: LoRA sonucunun sınırı ve tam test planı

Düşünme açıkken verilen LoRA sayıları (8–14: 23–26/30) 128 token sonra **zorla okunan** karardı. Aynı koşularda modelin **kendi yazdığı** karar, 30 drone'lu kırpmada:

| | EVET | HAYIR | 128 tokende karar yazmadı |
|---|---|---|---|
| düzenlemesiz | 0 | 6 | 24 |
| LoRA 8–14 (tohum 0 / 1 / 2) | 6 / 17 / 17 | 3 / 3 / 3 | 21 / 10 / 10 |
| LoRA 17–23 (tohum 0 / 1 / 2) | 1 / 0 / 1 | 7 / 8 / 8 | 22 / 22 / 21 |

Yön aynı, ama çoğu çıktı yarım kalmış. Ayrıca bu 60 kırpma yalnız 4 çekimden geliyor. Bu yüzden tam test koşuluyor.

**Plan (koşudan önce yazıldı):**
- Test'in bütün videoları (video başına bir drone'lu, varsa bir drone'suz kırpma), 512 token, 3 tohum, LoRA 8–14 ve 17–23. Eğitim ayarları aynı (rank 8, 300 adım, 1e-4).
- **Ana ölçüt:** modelin kendi yazdığı karar; yazılmayan karar yanlış sayılır. LoRA 8–14, düzenlemesiz modele karşı drone'lularda iki yönlü işaret testi.
  Üç tohumun üçünde de p < 0.05 ise doğrulanmış sayılır.
- **İkincil:** drone'suz doğruluk, 8–14'e karşı 17–23, çekim düzeyinde test, zorla okunan karar.
- **Eşik kontrolü:** düzenlemesiz modelin düşünme sonrası Δ'sı için eşik val'de seçilir, test'e uygulanır. LoRA'nın denge doğruluğu bununla da kıyaslanır.
- Defter: `notebooks/08_lora_tam_test.ipynb`. Sonuç ne olursa olsun yazılacak.

## 26 Aralık: Tam LoRA testinin sonucu

178 termal kırpma (91 drone'lu, 87 drone'suz, 10 çekim), 512 token, modelin kendi yazdığı karar. Hesap: `scripts/16_lora_tam_test.py`. Veri ve düşünce metinleri: `docs/veri/lora_tam_test/`.

![Tam LoRA testi](figures/10_lora_tam_test.png)

| | Drone'lu doğru | Drone'suz doğru | Denge | Karar yok | Ort. token | Düşünmeden drone'lu / drone'suz |
|---|---|---|---|---|---|---|
| düzenlemesiz | 40/91 | 83/87 | 0.697 | 21 | 202 | 5 / 87 |
| LoRA 17–23 (tohum 0 / 1 / 2) | 47 / 53 / 53 | 81 / 81 / 84 | 0.724 / 0.757 / 0.774 | 21 / 14 / 11 | 192 / 169 / 176 | 51, 79, 81 / 86, 82, 82 |
| **LoRA 8–14** (tohum 0 / 1 / 2) | **83 / 86 / 85** | 76 / 75 / 76 | **0.893 / 0.904 / 0.904** | 8 / 3 / 4 | 148 / 121 / 119 | 79, 80, 82 / 87, 85, 84 |
| yalnız eşik, düşünerek (−14.29) | 67 | 78 | 0.816 | | | |
| yalnız eşik, düşünmeden (−5.08) | 80 | 82 | 0.911 | | | |

- **Ana ölçüt sağlandı.** LoRA 8–14 üç tohumda 43, 46 ve 45 drone'lu kırpmayı düzeltti, hiçbirini bozmadı (p < 10⁻¹²). Çekim düzeyinde 10 çekimin 9'u iyileşti, kötüleşen yok (p = 0.004).
- **Bedeli var:** drone'suz doğruluk 83'ten 75–76'ya indi (p = 0.039 / 0.008 / 0.016; çekim düzeyinde p = 0.031). Yanlış alarmlarda model bulanık şekli drone'a yoruyor.
- **Yer önemli:** 8–14, aynı tohumdaki 17–23'ten 0.13–0.17 daha iyi denge verdi; çekim bootstrap aralıkları üç tohumda da sıfırın üstünde.
- **17–23'ün kazancı düşünmeye dayanmıyor:** tohum 1 ve 2'de düşünmeden 79 ve 81 drone buluyor, düşününce 53'e düşüyor. Tohum 0 düşünmeden de zayıf (51 → 47). 8–14'te böyle bir kayıp yok (79–82 → 83–86).
- **Daha kısa düşünüyor:** ortalama 202 tokendan 119–148'e.
- **Eşik kontrolü (planlanan, düşünerek):** LoRA 8–14 0.08–0.09 önde; %95 aralığı iki tohumda sıfırın hemen üstünde, birinde sıfırı içeriyor. Fark olası, kesin değil.
- **Eşik kontrolü (ek, plan dışı; düşünmeden):** 0.911 ile LoRA 8–14 + düşünme kadar iyi, daha az yanlış alarmla. LoRA 8–14'ün kendisi de düşünmeden biraz daha iyi (0.928–0.934). Yani LoRA düşünen modeli onarıyor, ama bu görevde düşünmenin kendisi bir kazanç getirmiyor.
- Eşik kuralı `12_esik_kiyas.py` ile aynı (orta noktalar). İlk hesapta gözlenen değerler aday alınmıştı; düşünmeden 0.905, düşünerek aynı 0.816 çıkmıştı, sonuç değişmiyor.
- Sınır: test bölmesi LoRA için daha önce de (düşünmeden ve 60 kırpmada düşünerek) ölçülmüştü; tek veri seti, 10 çekim.

## 27 Aralık: İki yeni deneyin planı (koşudan önce yazıldı)

**A. Yalnız görsel modeller** (`scripts/17_gorsel_model.py`, `notebooks/09_gorsel_model.ipynb`). Soru: termaldeki hata görmede mi, dil/düşünme kısmında mı?
- Modeller: parlaklık istatistikleri (görev ne kadar kolay kontrolü), donuk DINOv2, donuk CLIP, CLIP sıfır atış, Qwen3-VL'in kendi görsel kodlayıcısı, ince ayarlı ResNet-18 (3 tohum).
- LoRA ile aynı train kırpmaları (video başına 2 kare); düzenlileştirme ve devir val'de seçilir; test'te aynı 178 kırpma, eşik sabit.
- Yorum kuralı: Qwen'in görsel kodlayıcısı üzerindeki doğrusal sınıflandırıcı termalde ≥ 0.90 denge verirse "bilgi gözden dil modeline giriyor, hata sonrasında" denir; < 0.80 ise "görme de zayıf"; arası belirsiz.
- Etiketle eğitilen görsel modeller ile düzenlemesiz VLM eşit koşulda değildir; adil kıyas LoRA'lı VLM'dir. Ek olarak renklide eğitip termalde sınama raporlanır.

**B. LoRA 8–14'ün yanlış alarmını azaltma** (`notebooks/10_lora_iyilestirme.ipynb`). Yalnız val (67 drone'lu, 62 drone'suz), modelin kendi yazdığı karar, 512 token, 3 tohum.
- Adaylar: LoRA çarpanı 0.25 / 0.5 / 0.75 / 1.0 ve drone'suz örneklere 3 kat kayıp ağırlığı.
- Seçim kuralı: 3 tohumun ortalama denge doğruluğu en yüksek aday; eşitlikte yanlış alarmı az olan. Seçilen aday 1.0 değilse test'te bir kez koşulur. Başarı ölçütü: denge doğruluğu, aynı tohumdaki 1.0'dan üç tohumun üçünde de yüksek.
- Katman taraması: 0–6, 12–18, 17–23, 21–27 (2 tohum), 8–14 ile kıyas. Betimseldir, seçimde kullanılmaz.
- Yan etki: termalde eğitilen LoRA 8–14 renkli kırpmalarda modeli bozuyor mu?

## 27 Aralık: Yalnız görsel modellerin sonucu

Aynı 178 termal test kırpması. Betikler: `17_gorsel_model.py`, `18_gorsel_kiyas.py`; veri: `docs/veri/gorsel_model/`.

![Görsel modeller](figures/11_gorsel_model.png)

| | Drone'lu (91) | Drone'suz (87) | Denge | AUROC |
|---|---|---|---|---|
| Qwen3-VL, düşünerek (düzenlemesiz) | 40 | 83 | 0.697 | |
| Qwen3-VL + LoRA 8–14, düşünerek (3 tohum) | 83 / 86 / 85 | 76 / 75 / 76 | 0.893–0.904 | |
| **Qwen3-VL'in görsel kodlayıcısı + doğrusal sınıflandırıcı** | **87** | **84** | **0.961** | 0.988 |
| CLIP + doğrusal sınıflandırıcı | 86 | 84 | 0.955 | 0.991 |
| ResNet-18, ince ayar (3 tohum) | 81 / 79 / 76 | 84 / 85 / 85 | 0.906–0.928 | 0.982–0.986 |
| DINOv2 + doğrusal sınıflandırıcı | 79 | 80 | 0.894 | 0.969 |
| CLIP, eğitimsiz (sıfır atış) | 87 | 58 | 0.811 | 0.949 |
| yalnız parlaklık | 71 | 59 | 0.729 | 0.804 |

- **Önceden yazılan kurala göre (≥ 0.90): drone bilgisi gözden dil modeline giriyor; hata sonrasında.** Aynı ağırlıklı göz 0.961 ayırırken modelin düşünerek yazdığı cevap 0.697'de kalıyor.
- **LoRA açığın çoğunu kapatıyor, hepsini değil.** Gözün üstünlüğü LoRA 8–14'e karşı 0.057–0.068; çekim bootstrap %95 aralıkları üç tohumda da sıfırın üstünde.
- **Yalnız parlaklık yetmiyor** (0.729): görev sıcak leke aramaktan ibaret değil.
- **Renklide eğitip termalde sınama:** Qwen gözü 0.933, CLIP 0.938, DINOv2 0.882, ResNet-18 0.789–0.906. Donuk göz temsilleri termale iyi taşınıyor.
- Renkli test kırpmalarında (180) renklide eğitilen sınıflandırıcılar 0.90–0.94.
- **Sınırlar:** Görsel sınıflandırıcılar etiketle eğitildi, düzenlemesiz VLM eğitilmedi; 0.961 ile 0.697 farkının bir kısmı eşik/karar kaymasıdır (yalnız eşik ayarı düşünmeden 0.911 vermişti). Qwen gözünde seçilen C=1.0 denenen aralığın ucundaydı. Tek veri seti, 10 çekim.
- Uygulama açısından: yalnız drone var/yok sorusu için küçük bir görsel model yeterli ve daha ucuz. VLM'in burada incelenme nedeni düşünme sürecini anlamak.

## 27 Aralık: Üç yeni yöntemin planı (koşudan önce yazıldı)

**C. Yeni yöntemler** (`scripts/19_yeni_yontemler.py`, `scripts/20_aday_sec.py`, `notebooks/11_yeni_yontemler.ipynb`). Şimdiki LoRA yalnız karar tokenı üzerinden eğitiliyor. Üç başka yol sınanıyor:

| Aday | Ne değişiyor | Tohum |
|---|---|---|
| `dusunce` | LoRA 8–14, modelin kendi ürettiği **doğru düşüncelerin metniyle** eğitilir (STaR benzeri). Düzenlemesiz model her train kırpmasında örneklemeyle 4 kez düşünür; doğru biten düşüncelerden kırpma başına en çok 2'si kullanılır | 3 |
| `yon10`, `yon20` | Ağırlıklar donuk; 10. ya da 20. katmanın çıkışına eklenen tek bir vektör (2.048 sayı) öğrenilir | 3'er |
| `clahe`, `auto` | Eğitim yok; görüntünün kontrastı artırılır | – |

- Ölçüm: val (67 drone'lu, 62 drone'suz), 512 token, modelin kendi yazdığı karar; yazılmayan karar yanlış.
- **Seçim kuralı:** tohumların ortalama denge doğruluğu en yüksek aday; eşitlikte yanlış alarmı az olan. Seçimi betik otomatik yapar, yalnız seçilen aday test'te (178 kırpma) bir kez koşulur.
- **Başarı ölçütü:** (1) düzenlemesiz modele karşı drone'lularda iki yönlü işaret testi, bütün tohumlarda p < 0.05; (2) karar kaybıyla eğitilen LoRA 8–14'ten iyi denmesi için test denge doğruluğu aynı tohumda üç kez de yüksek olmalı.
- Beklenti: `yon10` LoRA'ya yaklaşırsa hata büyük ölçüde tek yönlü bir kaymadır; yaklaşamazsa düzeltme tek vektöre sığmıyordur.
- Test bölmesi LoRA için daha önce ölçüldüğünden bu karşılaştırma tamamen taze bir test değildir.

## 27 Aralık: LoRA iyileştirme, val sonucu (B)

Val: 67 drone'lu, 62 drone'suz. Düzenlemesiz model aynı bölmede 36 / 58 (denge 0.736). Veri: `docs/veri/lora_iyilestirme/`.

| Aday (LoRA 8–14, tohum 0 / 1 / 2) | Drone'lu doğru | Drone'suz doğru | Yanlış alarm | Ort. denge |
|---|---|---|---|---|
| çarpan 1.0 (şimdiki) | 62 / 63 / 64 | 52 / 55 / 55 | 4 / 3 / 4 | 0.906 |
| çarpan 0.75 | 60 / 62 / 59 | 55 / 57 / 58 | 1 / 2 / 2 | 0.907 |
| çarpan 0.5 | 59 / 59 / 60 | 58 / 60 / 58 | 1 / 2 / 3 | 0.916 |
| çarpan 0.25 | 55 / 55 / 55 | 60 / 60 / 60 | 1 / 0 / 1 | 0.894 |
| **drone'suz ağırlığı 3** | 61 / 59 / 63 | 57 / 61 / 56 | 1 / 0 / 3 | **0.923** |

- **Kurala göre seçilen: drone'suz ağırlığı 3.** Fark küçük (0.923'e 0.906) ve beş aday arasından seçildi; iyileşme sayılması için test gerekiyor.
- Drone'suz hataların çoğu "drone var" demek değil, 512 tokende karar yazamamak.
- Çarpan bir ayar düğmesi gibi: küçüldükçe daha az drone bulunuyor, drone'suz doğruluk artıyor.

**Katman taraması (2 tohum, betimsel):**

| Katmanlar | Drone'lu doğru | Drone'suz doğru | Ort. denge |
|---|---|---|---|
| 0–6 | 57 / 65 | 54 / 55 | 0.895 |
| 8–14 (3 tohum) | 62 / 63 / 64 | 52 / 55 / 55 | 0.906 |
| 12–18 | 63 / 60 | 55 / 56 | 0.907 |
| 17–23 | 42 / 50 | 60 / 60 | 0.827 |
| 21–27 | 39 / 37 | 59 / 60 | 0.763 |

- 18. katmana kadar olan üç aralık birbirine yakın; geç katmanlarda kazanç düşüyor. 8–14 tek özel aralık değil. Sonuç, düzeltmenin **görüntü bilgisinin aktarımı bitmeden (10–16)** yapılması gerektiği fikriyle uyumlu; 2 tohumla kesin kanıt değil. 21–27 düzenlemesize (0.736) yakın.

**Renkli görüntü (val, 67 / 63):** düzenlemesiz 39 / 63; termalde eğitilen LoRA ile 50 / 53 / 55 ve 60 / 62 / 62. Termal eğitim renklide genel başarıyı düşürmedi: denge 0.791'den ortalama 0.880'e çıktı, drone'suz doğruluk 1–3 kırpma azaldı.

**Test planı (koşudan önce):** `notebooks/12_neg3_test.ipynb`, drone'suz ağırlığı 3, 3 tohum, 178 kırpma, bir kez. Kıyas 26 Aralık'taki aynı tohumlu LoRA 8–14; yeniden eğitimde kayıp eğrileri birebir aynı çıktığı için o sonuçlar geçerli. Ölçüt değişmedi: üç tohumun üçünde de daha yüksek denge.

## 28 Aralık: Drone'suz ağırlığı 3, test sonucu (B): ölçüt sağlanmadı

178 test kırpması, bir kez koşuldu. Ham kararlar: `docs/veri/lora_iyilestirme/kararlar_test_neg3.csv`.

| Tohum | | Drone'lu (91) | Drone'suz (87) | Yanlış alarm | Denge |
|---|---|---|---|---|---|
| 0 | LoRA 8–14 | 83 | 76 | 7 | **0.893** |
| 0 | + drone'suz ağırlığı 3 | 75 | 77 | 7 | 0.855 |
| 1 | LoRA 8–14 | 86 | 75 | 10 | 0.904 |
| 1 | + drone'suz ağırlığı 3 | 83 | 79 | 4 | **0.910** |
| 2 | LoRA 8–14 | 85 | 76 | 9 | 0.904 |
| 2 | + drone'suz ağırlığı 3 | 85 | 76 | 9 | 0.904 |

- **Üç tohumun yalnız birinde daha iyi; ölçüt üçünü de istiyordu. İyileşme doğrulanmadı.** Val'deki küçük üstünlük (0.923'e 0.906) test'e taşınmadı.
- Tohum 0'da 8 drone kayboldu, hiç kazanılmadı (p = 0.008).
- Düzenlemesiz modele göre kazanç sürüyor: 35 / 43 / 45 drone'lu kırpma düzeldi, hiçbiri bozulmadı.
- **Karar:** ana yöntem ilk haliyle kalıyor (LoRA 8–14, ağırlık 1, çarpan 1.0). Test sonucuna bakıp başka çarpan seçilmeyecek.

## 28 Aralık: Üç yeni yöntemin sonucu (C): tek vektör LoRA'ya çok yaklaşıyor

Veri: `docs/veri/yeni_yontemler/` (bütün kararlar, seçim, öğrenilen vektörler).

**Val (67 drone'lu, 62 drone'suz):**

| Aday (tohum 0 / 1 / 2) | Drone'lu doğru | Drone'suz doğru | Ort. denge |
|---|---|---|---|
| **tek vektör, 10. katman** | 63 / 64 / 65 | 48 / 52 / 52 | **0.886** |
| tek vektör, 20. katman | 44 / 51 / 45 | 60 / 60 / 61 | 0.835 |
| kendi doğru düşünceleriyle eğitilen LoRA 8–14 | 49 / 41 / 40 | 59 / 61 / 60 | 0.807 |
| kontrast, CLAHE (eğitimsiz) | 37 | 61 | 0.768 |
| kontrast, germe (eğitimsiz) | 35 | 59 | 0.737 |
| düzenlemesiz (kıyas) | 36 | 58 | 0.736 |

**Test (178 kırpma), kurala göre yalnız seçilen aday, bir kez:**

| | Drone'lu (91) | Drone'suz (87) | Denge | Öğrenilen sayı |
|---|---|---|---|---|
| düzenlemesiz | 40 | 83 | 0.697 | 0 |
| **tek vektör, 10. katman** (3 tohum) | **84 / 84 / 84** | 72 / 73 / 73 | 0.875 / 0.881 / 0.881 | 2.048 |
| LoRA 8–14 (3 tohum) | 83 / 86 / 85 | 76 / 75 / 76 | 0.893 / 0.904 / 0.904 | 2.179.072 |

- **Ölçüt 1 sağlandı:** üç tohumda da 44 drone'lu kırpma düzeldi, hiçbiri bozulmadı (p < 10⁻¹²; çekim düzeyinde 9 iyileşen, 0 kötüleşen, p = 0.004).
- **Ölçüt 2 sağlanmadı:** tek vektör LoRA'dan iyi değil; denge üç tohumda da 0.018–0.023 daha düşük.
- **Yorum:** LoRA'nın kazancının büyük kısmı, bütün tokenlara eklenen sabit tek bir yöne sığıyor. Termal hatası büyük ölçüde tek yönlü bir kayma gibi davranıyor.
- **Yalnız eşik kayması mı? (plan dışı)** Tam olarak değil: düşünmeden AUROC 0.952'den 0.976–0.979'a çıkıyor (LoRA 0.981–0.983); yani sıralama da biraz düzeliyor. Yine de etkinin çoğu "var" yönüne itme. Düşünen modele yalnız eşik ayarı 0.816 veriyordu.
- Üç tohumun vektörleri birbirine benziyor (kosinüs 0.70–0.80). 26 Aralık'taki rastgele yönler ortalama 37/91, en iyisi 57/91 vermişti; itme büyüklükleri farklı olduğundan doğrudan kıyas değildir.
- **Yer yine önemli:** aynı vektör yöntemi 20. katmanda val'de 0.835, 10. katmanda 0.886.
- **Bedel:** drone'suz doğruluk 83'ten 72–73'e indi (p = 0.002–0.003).
- **Doğru düşüncelerle eğitim** val'de az kazandırdı (0.807); bu ayarlarda yalnız kararla eğitim daha iyi. Kontrast artırma belirgin bir kazanç vermedi.
- Sınır: tek veri seti, 10 çekim; test bölmesi daha önce LoRA için ölçülmüştü.

**Düzeltme (LoRA 8–14, tam test):** drone'suz kırpmalarda 7–8 fazladan hatanın hepsi yanlış alarm değil. Yanlış "var" sayısı 3'ten 7 / 10 / 9'a çıktı (4–7 fazla); kalanı yazılmamış karar.

## 28 Aralık: Tek vektörün kontrol planı (D, koşudan önce yazıldı)

`scripts/21_vektor_kontrol.py`, `notebooks/13_vektor_kontrol.ipynb`. Soru: 10. katmana eklenen vektörün etkisi yöne özgü mü, yoksa aynı büyüklükte herhangi bir itme de aynı işi yapar mı?

- Val (67 drone'lu, 62 drone'suz), 512 token, modelin kendi yazdığı karar. Öğrenilen vektörün val sonucu belli: drone'lu 63 / 64 / 65, drone'suz 48 / 52 / 52, denge 0.857 / 0.897 / 0.904.
- Koşullar: öğrenilen vektörlerle aynı ortalama uzunlukta 19 rastgele yön; üç vektörün tersi; üç vektörün yarı gücü.
- **Ölçüt:** öğrenilen vektörün ortalama dengesi (0.886) 19 rastgele yönün hepsinden yüksekse etki yöne özgü sayılır (sıra p = 1/20 = 0.05). Biri bile yetişirse iddia edilmez.
- Ters yön ve yarım güç betimseldir. Beklenti: ters yön bulunan drone sayısını düzenlemesizin (36/67) altına indirir.
- Sınır: 10. katman vektörü val'de seçildiği için val kıyası öğrenilen vektörün biraz lehinedir.

## 28 Aralık: Tek vektör kontrolünün sonucu (D): ölçüt sağlandı

Val, 67 drone'lu ve 62 drone'suz. Veri: `docs/veri/vektor_kontrol/`.

| Koşul | Drone'lu doğru | Ort. denge | Aralık |
|---|---|---|---|
| düzenlemesiz | 36 | 0.736 | |
| **öğrenilen vektör (3 tohum)** | 63 / 64 / 65 | **0.886** | 0.857–0.904 |
| yarı gücü | 55 / 56 / 58 | 0.875 | |
| 19 rastgele yön, aynı uzunluk | 28–50 | 0.756 | 0.685–0.865 |
| ters yönü | 9 / 7 / 11 | 0.564 | |

- **Ölçüt sağlandı:** öğrenilen vektörün ortalaması 19 rastgele yönün hepsinden yüksek (sıra p = 0.05). Etki yöne özgü.
- **Ters yön hatayı büyütüyor:** bulunan drone 36'dan 7–11'e iniyor.
- Sınır: en iyi rastgele yön (0.865), öğrenilen üç vektörün en zayıfından (tohum 0, 0.857) biraz yüksek. Üstünlük ortalamada; kıyas vektörün seçildiği val bölmesinde.

## 30 Aralık: Başka görsel dil modellerinde sınama, plan (E, koşudan önce yazıldı)

Soru: termaldeki "yok"a kayma ve düzeltmesi yalnız Qwen3-VL-2B'ye mi özgü? Defterler: `14_internvl.ipynb`, `15_qwen4b.ipynb`.

| Model | Neden | LoRA katmanları | Vektör katmanı |
|---|---|---|---|
| InternVL3.5-2B | başka görsel kodlayıcı ve başka eğitim; dil kısmı Qwen3 tabanlı, 28 katman | 8–14 (aynı) | 10 (aynı) |
| Qwen3-VL-4B-Thinking | aynı ailenin büyüğü, 36 katman | 10–18 (aynı göreli derinlik) | 13 (aynı göreli derinlik) |

- Aynı kareler, aynı soru, aynı eğitim (300 adım, rank 8, lr 1e-4; vektör 300 adım), 3 tohum. Bu modeller için hiçbir ayar seçilmez; val yalnız çalıştığını görmek için kullanılır. InternVL'de düşünme, model kartındaki sistem istemiyle açılır.
- Test: 178 kırpma, 512 token, modelin kendi yazdığı karar, bir kez. Koşullar: düzenlemesiz, LoRA × 3, vektör × 3.
- **Aynı hata var mı?** Düzenlemesiz model drone'luların %70'inden azını buluyor ve boş karelerin en az %85'ine doğru "yok" diyorsa "aynı yönde hata var" denir.
- **Düzeltme taşınıyor mu?** Üç tohumun üçünde de drone'lularda eşli işaret testi p < 0.05 (artış yönünde) ve denge düzenlemesizden yüksek olmalı. LoRA ve vektör ayrı değerlendirilir.
- Sınır: InternVL'in dil kısmı da Qwen3'ten geldiği için tamamen bağımsız bir aile değildir.

## 31 Aralık: Başka görsel dil modellerinin sonucu (E): iki ölçüt de sağlandı

Veri: `docs/veri/diger_modeller/` (kararlar, özet, düşünce metinleri, öğrenilen vektörler). Özet: `scripts/22_diger_modeller.py`.

**Test, 178 kırpma, 512 token, modelin kendi yazdığı karar (tohum 0 / 1 / 2):**

| | Drone'lu (91) | Drone'suz (87) | Denge | Drone'lu düzelen / bozulan | Çekim iyi / kötü |
|---|---|---|---|---|---|
| Qwen3-VL-4B, düzenlemesiz | 20 | 86 | 0.604 | | |
| Qwen3-VL-4B, LoRA 10–18 | 48 / 77 / 81 | 86 / 85 / 84 | 0.758 / 0.912 / 0.928 | 28/0, 57/0, 61/0 | 9/0, 10/0, 10/0 |
| Qwen3-VL-4B, vektör 13 | 71 / 63 / 60 | 83 / 85 / 84 | 0.867 / 0.835 / 0.812 | 51/0, 43/0, 40/0 | 10/0, 10/0, 10/0 |
| InternVL3.5-2B, düzenlemesiz | 36 | 79 | 0.652 | | |
| InternVL3.5-2B, LoRA 8–14 | 56 / 47 / 65 | 82 / 85 / 82 | 0.779 / 0.747 / 0.828 | 23/3, 14/3, 31/2 | 8/0, 6/0, 8/0 |
| InternVL3.5-2B, vektör 10 | 55 / 59 / 55 | 78 / 80 / 78 | 0.750 / 0.784 / 0.750 | 24/5, 25/2, 26/7 | 8/0, 8/0, 7/1 |

- **Aynı yönde hata var:** iki model de drone'luların %70'inden azını buluyor (%22 ve %40), boş karelerin en az %85'ine doğru "yok" diyor (%99 ve %91).
- **Düzeltme taşınıyor:** LoRA ve vektörde üç tohumun üçünde de p < 0.05 (en zayıfı InternVL LoRA tohum 1, p = 0.013) ve denge daha yüksek.
- **Büyüklük değişiyor:** 4B'de etki güçlü ama tohumlar arası fark büyük (48–81). InternVL'de kazanç daha küçük ve birkaç drone'lu kırpma bozuluyor. InternVL vektör tohum 2, çekim düzeyinde tek başına anlamlı değil (p = 0.07).
- **Büyük model kendiliğinden daha iyi değil:** 4B düzenlemesiz halde 2B'den az drone buluyor (20'ye karşı 40).
- **Boş karelerde** anlamlı bir kötüleşme yok; 2B'deki bedel bu iki modelde görülmedi.
- **Karar yazılmayan** kırpmaların hepsinde 512 token sınırına ulaşıldı (InternVL'de 9–23). Daha uzun bütçe sınanmadı.
- **Düşünmeden** (betimsel, eşik 0): 4B 0.654 → LoRA 0.841 / 0.961 / 0.967; InternVL 0.676 → LoRA 0.885 / 0.879 / 0.934. Düşünmek burada da kazanç getirmiyor.
- Sınır: üç modelin dil kısmı da Qwen3 tabanlı; aynı veri seti ve aynı 10 çekim. Katman taraması ve rastgele vektör kontrolü bu modellerde yapılmadı.
