# Araştırma günlüğü

## 2026-11-23
- Proje yapısı oluşturuldu.
- Sırada: Kaggle'da veri yapısını incelemek.
- Düşünme katmanlarına müdahale modülü eklendi (durma yönü, görsel dikkat güçlendirme, termal→RGB).

## 2026-12-02
- Başlık kesinleşti, sunum hazırlandı.
- Şekil betiği ve Kaggle defteri eklendi (ilk veriler).
- WeightWatcher ile katman analizi planlandı.

## 2026-12-13
- Taslak raporun giriş, arka plan ve yöntem bölümleri yazıldı.
- WeightWatcher betiği eklendi, literatüre ağırlık spektrumu kaynakları girildi.
- Sırada: Kaggle'da ilk deneme ve şekiller.

## 2026-12-14
- Kaggle'da veri seti incelendi: 318 video, yapı kodla uyumlu.
- Yeni transformers sürümü için düzeltme yapıldı, model ilk kez çalıştı.
- İlk deneme (4 termal görüntü) sonuçları `sonuclar.md`'ye yazıldı.
- WeightWatcher 28 dil katmanında çalıştı; 17–23. katmanlar yüksek α veriyor.

## 2026-12-21
- Düşünme düzeyinde iki deney için Kaggle defteri hazırlandı (`notebooks/02_mudahale.ipynb`):
  gözlük (düşünürken görüntüye dikkat ×2, ×4; 17–23. katlar) ve düşünme açıkken LoRA'nın tam testi (8–14, 17–23).
- Sırada: Kaggle'da koşturmak, sonuçları `sonuclar.md`'ye yazmak.
- Kaggle'da gözlük deneyi ve düşünme açıkken düzenlemesiz model testi koşuldu, sonuçlar `sonuclar.md`'de.
  Gözlük 7 örnekte kararsız etki verdi; model düşünse de drone'lu örneklerin 27/30'una "NO" diyor.
- LoRA betiğinde GPU hatası bulundu ve düzeltildi (etiket tensörü cihazı); LoRA yeniden koşuluyor.
- Ana mekanizma deneyleri için ikinci defter (`notebooks/03_mekanizma.ipynb`) Kaggle'da çalışıyor.
- LoRA Kaggle'da (torchao uyumsuzluğu giderildikten sonra) koşuldu. Düşünme açıkken LoRA 8–14: drone'lu 23/30 doğru (düzenlemesiz 3/30), drone'suz 28/30; düşünce okunabilir kaldı.

## 2026-12-22
- LoRA tohum tekrarı (3 tohum) tamamlandı: düşünce sonrası drone'lu doğru 8–14 için 23–26/30, 17–23 için 9–14/30. 17–23'ün düşünmeden kazancı düşünce eklenince kayboluyor.

## 2026-12-25
- Mekanizma koşusunun sonuçları indirildi ve çözümlendi. Düşünmek RGB'de işe yarıyor (0.32 → 0.81), termalde çok az (0.03 → 0.29).
- Yamalama: görüntü tokenlarının karara etkisi 10–16. katmanlar arasında bitiyor. Gözlük ve termal→RGB denemeleri bu yüzden geç katmandaydı.
- LoRA 17–23 yorumu düzeltildi: düşünmeyle kayıp 3 tohumun 2'sinde var.
- Erken durdurma analizinde katman seçimi hatası düzeltildi.
- Sırada: müdahaleleri 8–14. katmanlara taşıyan deney (`notebooks/04_dogru_katman.ipynb`).
- Aynı gün: deney tamamlandı (127 val kırpması). Termal→RGB 0.2, 10. katmanda drone'lu doğruyu 39/67'den 51/67'ye çıkardı; gözlük erken katmanda da işe yaramadı.
- Erken durdurma düzeltilmiş katman seçimiyle yeniden koşuldu, sonuç değişmedi (7 token, 0.95).
- Sırada: rastgele yön, ters yön ve doz kontrolleri (`notebooks/05_t2r_kontrol.ipynb`); ayar sabitlenince test bölmesinde bir kez koşu.
- Kontroller tamamlandı: ters yön 19/67, rastgele yönler 29 ve 41/67, geç katman 34/67 (müdahalesiz 39, termal→RGB 0.2 ile 51). Etki yöne ve katmana özgü.
- Ayar sabitlendi (10. katman, 0.2) ve test planı koşudan önce `sonuclar.md`'ye yazıldı. Sırada: test bölmesinde tek koşu (`notebooks/06_test_t2r.ipynb`).
- Test koşusu tamamlandı: termal→RGB 50/91, müdahalesiz 40/91 (p = 0.087), ölçüt sağlanmadı. Bir rastgele yön 52/91 verdi, yani etki yöne özgü değil. Val'deki yorum geri çekildi.
- Sırada: 16 rastgele yönle itmelere duyarlılık dağılımı (`notebooks/07_rastgele_dagilim.ipynb`).

## 2026-12-26
- 19 rastgele yönün dağılımı çıkarıldı: 23–57/91, ortalama 37. Termal→RGB (50) şanstan ayırt edilemiyor (sıra p = 0.15).
- LoRA'nın düşünme testinde kararın zorla okunduğu ve 60 kırpmanın 4 çekimden geldiği belgelere yazıldı.
- Tam LoRA testi planlandı (`notebooks/08_lora_tam_test.ipynb`): tüm test videoları, 512 token, modelin kendi kararı.
- Tam LoRA testi tamamlandı, ölçüt sağlandı: LoRA 8–14 ile bulunan drone 40/91 → 83–86/91 (3 tohum). Drone'suz doğruluk 83/87 → 75–76/87. 17–23'te 47–53/91.
- Düşünmeden yalnız eşik ayarı da benzer denge doğruluğu veriyor (0.911); bu görevde düşünmenin kazancı gösterilemedi. Raporun bulgu ve tartışma bölümleri yazıldı.

## 2026-12-27
- Yalnız görsel modellerle kıyas eklendi (`scripts/17_gorsel_model.py`): hata görmede mi, dil kısmında mı?
- LoRA'nın yanlış alarmını azaltma denemesi planlandı: çarpan, drone'suz ağırlığı, katman taraması, renkli görüntü kontrolü. Planlar koşudan önce `sonuclar.md`'de.
- Görsel model kıyası tamamlandı: Qwen'in görsel kodlayıcısı + doğrusal sınıflandırıcı termalde 0.961, düşünen model 0.697, LoRA 8–14 ile 0.89–0.90. Bilgi gözden giriyor, hata sonrasında.
- Üç yeni yöntem planlandı ve başlatıldı (`scripts/19_yeni_yontemler.py`): modelin kendi doğru düşünceleriyle eğitim, tek öğrenilmiş yön, eğitimsiz kontrast artırma.
- LoRA iyileştirme koşusunun val sonucu: kurala göre drone'suz ağırlığı 3 seçildi (denge 0.923, şimdiki 0.906). 18. katmana kadar olan aralıklar benzer, geç katmanlar zayıf. Seçilen aday test'e gönderildi (`notebooks/12_neg3_test.ipynb`).

## 2026-12-28
- Drone'suz ağırlığı 3 test'te doğrulanmadı: denge 0.855 / 0.910 / 0.904, şimdiki LoRA 0.893 / 0.904 / 0.904. Ana yöntem değişmedi.
- Üç yeni yöntem tamamlandı. 10. katmana eklenen tek vektör (2.048 sayı) test'te drone'lu doğruyu 40'tan 84/91'e çıkardı (3 tohum); LoRA'ya çok yakın ama ondan iyi değil. Düşünceyle eğitim ve kontrast zayıf kaldı.
- Sunum yeni sonuçlarla güncellendi.
- Tek vektörün kontrolü planlandı: 19 rastgele yön, ters yön, yarım güç (`notebooks/13_vektor_kontrol.ipynb`).
- Vektör kontrolü tamamlandı, ölçüt sağlandı: öğrenilen vektör 0.886, 19 rastgele yönün en iyisi 0.865, ters yön 0.564.

## 2026-12-30
- İkinci sunum test sonuçları üzerine yeniden hazırlandı; iki sunum depo ana dizinine kondu (`Sunum_1.pdf`, `Sunum_2.pdf`).
- Başka görsel dil modellerinde sınama planlandı ve başlatıldı: InternVL3.5-2B ve Qwen3-VL-4B-Thinking.

## 2026-12-31
- Başka modellerde sınama tamamlandı, iki ölçüt de sağlandı. Bulunan drone: Qwen3-VL-4B 20 → LoRA 48/77/81, vektör 71/63/60; InternVL3.5-2B 36 → LoRA 56/47/65, vektör 55/59/55 (91'de).
- İkinci sunuma bu sonuçlar eklendi.
- Makalenin ilk tam sürümü yazıldı (`Makale.pdf`, 6 sayfa); kaynak künyeleri arXiv kayıtlarından doğrulandı.
