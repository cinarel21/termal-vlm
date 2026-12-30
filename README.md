# Termal Görüntülerde Görsel Dil Modellerinin Düşünme Sürecinin Mekanistik Analizi ve İyileştirilmesi

**Drone tespiti uygulaması**

Görsel dil modelleri (VLM) bir görüntüye bakıp adım adım düşünerek karar verebiliyor. Bu proje, termal (kızılötesi) görüntülerde bu düşünme sürecinin **içeride nasıl işlediğini** inceliyor ve bu bilgiyi düşünmeyi daha kısa ve görsel kanıta daha bağlı hale getirmek için kullanıyor.

- **Birinci sunum:** [Sunum_1.pdf](Sunum_1.pdf) (problem, literatür, ilk bulgular)
- **İkinci sunum:** [Sunum_2.pdf](Sunum_2.pdf) (test sonuçları ve kontroller)
- **Makale:** [Makale.pdf](Makale.pdf) (tablolar ve şekiller ham veriden üretilir: `makale/makale.py`)
- Çalışma raporu (taslak): [docs/rapor_taslak.md](docs/rapor_taslak.md)
- Literatür taraması: [docs/literatur.md](docs/literatur.md)
- Çalışma günlüğü: [docs/gunluk.md](docs/gunluk.md)

## Şu ana kadarki bulgular

![Mekanizma özeti](docs/figures/08_mekanizma.png)

- **Düşünmek termalde az işe yarıyor.** 512 token düşününce bulunan drone oranı renkli görüntüde %32'den %81'e, termalde %3'ten %29'a çıkıyor.
- **Görsel bilgi 10–16. katmanlar arasında aktarılıyor.** Sonrasında görüntü tokenlarını değiştirmek kararı etkilemiyor.
- **Müdahalenin yeri önemli.** Düşünerek karar veren modelde 8–14. katmanlara küçük bir LoRA, bulunan drone sayısını 40/91'den 83–86/91'e çıkarıyor (3 tohum, ölçüt koşudan önce yazıldı); 17–23. katmanlarda 47–53/91. Bedeli yanlış alarm: drone'suz doğruluk 83/87'den 75–76/87'ye iniyor.
- **Tek bir vektör LoRA'ya çok yaklaşıyor.** 10. katmana eklenen 2.048 sayılık öğrenilmiş vektör, bulunan drone sayısını üç tohumda da 40/91'den 84/91'e çıkarıyor (denge 0.88; LoRA 0.89–0.90, yaklaşık bin kat fazla parametreyle). Aynı uzunlukta 19 rastgele vektörün hiçbiri ortalamasına yetişmiyor; ters yönü drone bulmayı neredeyse bitiriyor. Hata büyük ölçüde tek yönlü bir kayma gibi davranıyor.
- **Göz görüyor, düşünen kısım kaybediyor.** Modelin kendi görsel kodlayıcısına eklenen basit bir sınıflandırıcı aynı termal görüntülerde 0.96 denge doğruluğu veriyor; modelin düşünerek yazdığı cevap 0.70, LoRA 8–14 ile 0.89–0.90. ([şekil](docs/figures/11_gorsel_model.png))
- **Başka modellerde de aynı.** Qwen3-VL-4B ve InternVL3.5-2B de termalde "yok"a kayıyor (20 ve 36/91 drone); aynı LoRA ile 48–81 ve 47–65/91 buluyorlar. InternVL'de kazanç daha küçük.
- **Düşünmek yine de şart değil.** Hiç düşünmeden yalnız karar eşiğini ayarlamak da benzer denge doğruluğu veriyor (0.91'e karşı 0.89–0.90).

![Tam LoRA testi](docs/figures/10_lora_tam_test.png)

- **Eğitimsiz müdahale doğrulanmadı.** 10. katmanda termal→RGB kaydırma val'de umut verdi (39 → 51/67), ama önceden sabitlenen test koşusunda ölçütü geçemedi (40 → 50/91, p = 0.087) ve denenen 19 rastgele yönün 2'si en az onun kadar iyi çıktı.

Örneklemler küçük; ayrıntılar, sınırlar ve ham veri: [docs/sonuclar.md](docs/sonuclar.md).

## Araştırma soruları

| | Soru | Yöntem |
|---|---|---|
| **AS1 — Ne zaman?** | Drone kararı modelin iç temsillerinde ne zaman oluşuyor? Düşünmenin kaçıncı tokenında, kaçıncı katmanında? | Logit lens, doğrusal probe |
| **AS2 — Nereye bakıyor?** | Düşünme ilerledikçe dikkatin görüntüye ve drone bölgesine giden payı nasıl değişiyor? | Dikkat payı analizi |
| **AS3 — Neden?** | Karar gerçekten termal kanıttan mı, yoksa dil önyargısından mı geliyor? | Aktivasyon yamalama |
| **AS4 — Kullanım** | Kararın erken oluştuğunu gösteren iç sinyal gereksiz düşünmeyi kesmek için kullanılabilir mi? | Probe tabanlı erken durdurma |
| **AS5 — Müdahale** | Eğitimsiz müdahale ile model daha kısa düşünüp termali daha iyi kullanabilir mi? | Durma yönü, görsel dikkat güçlendirme, termal→RGB kaydırma |

## Klasör yapısı

```
src/tvlm/
  budget.py         kararlı minimum yeterli bütçe (B*), kararsızlık oranı
  geometry.py       kutu/kırpma hesapları, drone kutusunu token ızgarasına eşleme
  data_antiuav.py   Anti-UAV300 okuyucu, pozitif/negatif/silinmiş kırpma üretimi
  vlm.py            model yükleme, bütçe zorlama, logit lens, dikkat payı, aktivasyon yamalama
  probe.py          doğrusal probe ve iç sinyalle erken durdurma
  steer.py          düşünmeye müdahale: durma yönü, görsel dikkat güçlendirme, termal->RGB
scripts/
  00_smoke_test.py         birkaç görüntüyle hızlı deneme
  01_inspect_dataset.py    veri setinin gerçek yapısını göster
  02_build_crops.py        kırpmaları üret (video düzeyinde bölme korunur)
  03_reason_and_measure.py ana deney: muhakeme + bütçe + logit lens + dikkat + probe özellikleri
  04_patching.py           nedensellik deneyi (aktivasyon yamalama)
  05_analyze.py            özet rapor: B*, karar katmanı, dikkat, probe, erken durdurma
  06_intervene.py          müdahale deneyleri: doğruluk, token, süre karşılaştırması
  07_figures.py            şekiller (veri örnekleri, bütçe, logit lens, dikkat)
  08_weightwatcher.py      ağırlık spektrumu analizi: katman başına α (GPU gerekmez)
  09_dusunce_mudahale.py   gözlük: düşünürken görüntüye dikkati güçlendirme
  10_agirlik_duzenleme.py  ağırlıkları doğrudan değiştirme, düşünme açıkken test
  11_lora_hedefli.py       seçilen katmanlara LoRA
  12_esik_kiyas.py         kıyas çizgisi: yalnız eşik ayarı
  13_mekanizma_ozet.py     mekanizma koşusunun özet verisi ve şekli
  14_mudahale_kiyas.py     müdahaleleri aynı kırpmalarda karşılaştırma (işaret testi)
  15_rastgele_dagilim.py   rastgele yönlerin dağılımı ve şekli
  16_lora_tam_test.py      tam LoRA testinin kıyasları ve şekli
  17_gorsel_model.py       yalnız görsel modeller: DINOv2, CLIP, ResNet, Qwen'in gözü
  18_gorsel_kiyas.py       görsel modeller ile düşünen modelin kıyası ve şekli
  22_diger_modeller.py     başka görsel dil modellerinin test özeti
notebooks/
  01_ilk_veriler.ipynb     Kaggle: veri incelemesi + ilk deneme + şekiller
  02_mudahale.ipynb        gözlük + düşünme açıkken LoRA
  03_mekanizma.ipynb       ölçüm, yamalama, analiz, müdahale
  04_dogru_katman.ipynb    müdahaleleri 8–14. katmanlara taşıma
  05_t2r_kontrol.ipynb     termal→RGB kontrolleri: rastgele yön, ters yön, doz
  06_test_t2r.ipynb        sabit ayarla test bölmesinde tek koşu
  07_rastgele_dagilim.ipynb  rastgele itmelere duyarlılık dağılımı
  08_lora_tam_test.ipynb   LoRA: bütün test videoları, modelin kendi kararı
  09_gorsel_model.ipynb    dil modeli olmayan görsel modeller
  10_lora_iyilestirme.ipynb  LoRA dozu, katman taraması, renkli görüntü kontrolü
  11_yeni_yontemler.ipynb düşünce eğitimi, tek vektör, kontrast
  12_neg3_test.ipynb      seçilen LoRA ayarının test koşusu
  13_vektor_kontrol.ipynb tek vektörün rastgele, ters ve yarım güç kontrolleri
  14_internvl.ipynb       aynı deney InternVL3.5-2B ile
  15_qwen4b.ipynb         aynı deney Qwen3-VL-4B-Thinking ile
tests/                     modelden bağımsız birim testleri (CPU)
docs/                      sunum, rapor taslağı, literatür, Kaggle rehberi, günlük
```

## Hızlı başlangıç

```bash
pip install -r requirements.txt
pytest -q tests
```

GPU deneyleri Kaggle Notebook'ta çalışır: [docs/kaggle_calistirma.md](docs/kaggle_calistirma.md).

## Protokol özeti

- **Veri:** Anti-UAV300 (RGB + IR). Hazır video düzeyindeki train/val/test bölmesi korunur.
- **Örnekler:** Drone'lu bağlamlı kırpma (pozitif), aynı kareden drone'suz kırpma (negatif), drone'u silinmiş kırpma (yamalama için).
- **Model:** Qwen3-VL-2B-Thinking (ana), Qwen3-VL-2B-Instruct (karşılaştırma). Apache-2.0.
- **Bütçeler:** 0, 32, 64, 128, 256, 512 token; her bütçede `DECISION:` ile karara zorlanır.
- **B\*:** Kararın doğru olduğu ve sonraki hiçbir bütçede bozulmadığı en küçük bütçe.
- **Kayıt kuralı:** Sonuç tablolarına yalnızca koşulan deneylerin sayıları girer.

## Etik

Yalnızca savunma amaçlı tespit ve doğrulama. Kişisel veri işlenmez. Anti-UAV veri seti MIT lisanslıdır.
