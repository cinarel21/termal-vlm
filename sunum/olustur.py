"""Sunumu HTML olarak üretir ve Chrome/Edge ile PDF'e çevirir.

  python sunum/olustur.py            # sunum/sunum.html + sunum/Termal_VLM_Sunum.pdf
LoRA iyileştirme ve yeni yöntem sonuçları docs/veri altındaki özetlerden okunur; dosya yoksa slaytta "koşu sürüyor" yazar.
"""
import json
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
M, T, P, G, N = "#2F5BD8", "#FF6B35", "#8B3BB8", "#8B90A0", "#1B2440"
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Rubik:wght@500;600;700&family=Nunito+Sans:wght@400;600;700;800&display=swap');
@page{size:1440px 810px;margin:0}*{box-sizing:border-box;margin:0}
body{font-family:'Nunito Sans',sans-serif;color:#1B2440;-webkit-print-color-adjust:exact}
section{width:1440px;height:810px;background:#F5EDE0;padding:60px 90px 0;position:relative;overflow:hidden;page-break-after:always}
section:before{content:'';position:absolute;left:0;top:0;right:0;height:7px;background:linear-gradient(90deg,#2F5BD8,#8B3BB8,#FF6B35,#FFC83D)}
section.k{background:#1B2440;color:#F5EDE0}
.ust{font:700 17px 'Nunito Sans';letter-spacing:1.6px;color:#C2410C;margin-bottom:12px}.k .ust{color:#FF6B35}
h1{font:600 46px/1.16 Rubik}h2{font:600 30px/1.25 Rubik;margin-bottom:8px}
p,li,td,th{font-size:25px;line-height:1.42}.kc{font-size:20px;color:#5B6072}.k .kc{color:#B9BFD0}
.g{display:grid;gap:24px;margin-top:30px}.c{background:#E9DDC9;border-radius:16px;padding:28px}.k .c{background:#26315A}
.b{font:700 56px/1.1 Rubik}.o{color:#C2410C}.k .o{color:#FF6B35}.m{color:#2F5BD8}
.son{position:absolute;left:90px;right:90px;bottom:66px;border-left:5px solid #FF6B35;padding:6px 0 6px 16px;font:700 25px/1.3 'Nunito Sans';color:#B23A0A}.k .son{color:#FFC83D}
.alt{position:absolute;left:90px;right:90px;bottom:24px;display:flex;justify-content:space-between;font-size:15px;color:#7A7F8F}
img{display:block;border-radius:14px;width:100%}table{border-collapse:collapse;width:100%}td,th{padding:12px 12px;text-align:left;border-bottom:1px solid #D6C8AF}
th{font-size:20px;color:#5B6072}td.s,th.s{text-align:right}tr.v td{font-weight:800;background:#E9DDC9}
q{quotes:none;font-style:italic;display:block;border-left:4px solid #FF6B35;padding-left:16px;font-size:24px;line-height:1.45}
svg text{font-family:'Nunito Sans';fill:#1B2440}
"""


def bar(veri, w=620, h=400, birim="%", mx=100, not_=None):
    """veri: [(etiket, değer, renk)]"""
    a, t, n = 62, 40, len(veri)
    bw = min(96, (w - 20) / n * .7)
    s = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
    for i, (e, v, r) in enumerate(veri):
        x = 10 + (w - 20) * (i + .5) / n
        y = t + (h - a - t) * (1 - v / mx)
        s += f'<path d="M{x-bw/2} {h-a}V{y+4}q0-4 4-4H{x+bw/2-4}q4 0 4 4V{h-a}z" fill="{r}"/>'
        s += f'<text x="{x}" y="{y-10}" text-anchor="middle" font-size="24" font-weight="800">{birim}{v:g}</text>'
        for j, l in enumerate(e.split("|")):
            s += f'<text x="{x}" y="{h-a+24+j*20}" text-anchor="middle" font-size="17">{l}</text>'
    return s + f'<line x1="4" x2="{w-4}" y1="{h-a}" y2="{h-a}" stroke="#1B2440" stroke-width="1.5"/></svg>'


def cizgi(xs, seriler, w=760, h=430, xad="", yad=""):
    """seriler: [(ad, değerler %, renk)]"""
    L, Rr, Tt, Bb = 62, 150, 30, 66
    X = lambda i: L + (w - L - Rr) * i / (len(xs) - 1)
    Y = lambda v: Tt + (h - Tt - Bb) * (1 - v / 100)
    s = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
    for g in (0, 25, 50, 75, 100):
        s += f'<line x1="{L}" x2="{w-Rr}" y1="{Y(g)}" y2="{Y(g)}" stroke="#DCCFB8"/><text x="{L-10}" y="{Y(g)+6}" text-anchor="end" font-size="16">%{g}</text>'
    for i, x in enumerate(xs):
        s += f'<text x="{X(i)}" y="{h-Bb+26}" text-anchor="middle" font-size="17">{x}</text>'
    s += f'<text x="{(L+w-Rr)/2}" y="{h-8}" text-anchor="middle" font-size="17" style="fill:#5B6072">{xad}</text><text x="{L-50}" y="16" font-size="16" style="fill:#5B6072">{yad}</text>'
    for ad, v, r in seriler:
        s += f'<polyline fill="none" stroke="{r}" stroke-width="3" points="{" ".join(f"{X(i)},{Y(q)}" for i, q in enumerate(v))}"/>'
        s += "".join(f'<circle cx="{X(i)}" cy="{Y(q)}" r="6" fill="{r}" stroke="#F5EDE0" stroke-width="2"/>' for i, q in enumerate(v))
        s += f'<text x="{X(len(xs)-1)+14}" y="{Y(v[-1])+1}" font-size="19" font-weight="800">{ad}</text><text x="{X(len(xs)-1)+14}" y="{Y(v[-1])+22}" font-size="17">%{v[-1]:g}</text>'
    return s + "</svg>"


def oku(yol):
    p = KOK / yol
    return json.load(open(p, encoding="utf-8")) if p.exists() else None


ort = lambda v, k: sum(x[k] for x in v) / len(v)
ADLAR = {"doz1.0": "LoRA tam güç (şimdiki)", "doz0.75": "LoRA gücü ×0,75", "doz0.5": "LoRA gücü ×0,5", "doz0.25": "LoRA gücü ×0,25",
         "neg3": "“drone yok” ağırlığı ×3", "dusunce": "Kendi doğru düşünceleriyle eğitim", "yon10": "Tek vektör, katman 10",
         "yon20": "Tek vektör, katman 20", "clahe": "Kontrast (CLAHE), eğitimsiz", "auto": "Kontrast (germe), eğitimsiz"}
SIMDI = '<div class="c" style="margin-top:30px"><h2>Koşu sürüyor</h2><p>Sonuç gelince bu slayt gerçek sayılarla doldurulacak.</p></div>'


def tablo(d):
    s = '<table style="margin-top:22px"><tr><th>Yöntem (val: 67 drone’lu, 62 boş)</th><th class="s">Bulunan drone</th><th class="s">Boşa “yok”</th><th class="s">Denge</th><th class="s">Düşünce (token)</th></tr>'
    for k, v in sorted(d["tablo"].items(), key=lambda q: -ort(q[1], "denge")):
        s += (f'<tr class="{"v" if k == d["secilen"] else ""}"><td>{ADLAR.get(k, k)}</td><td class="s">{ort(v,"drone"):.1f}/67</td><td class="s">{ort(v,"bos"):.1f}/62</td>'
              f'<td class="s">%{100*ort(v,"denge"):.1f}</td><td class="s">{ort(v,"token"):.0f}</td></tr>').replace(".", ",")
    return s + "</table>"


B, C = oku("docs/veri/lora_iyilestirme/secim.json"), oku("docs/veri/yeni_yontemler/secim.json")
NOT = oku("sunum/sonuc_notlari.json") or {}
S = []


def sl(ust, bas, ic, son="", sinif=""):
    S.append((ust, bas, ic, son, sinif))


sl("", "", """<div style="display:grid;grid-template-columns:1fr 430px;gap:60px;align-items:center;height:640px"><div><div class="ust">● SUNUM · ARALIK 2026</div>
<h1>Termal Görüntülerde Görsel Dil Modellerinin Düşünme Sürecinin Mekanistik Analizi ve İyileştirilmesi: <span class="o">Drone Tespiti Uygulaması</span></h1>
<h2 style="margin-top:40px">Elif Beyza Çınar</h2><p>İTÜ Fizik Mühendisliği</p><p class="kc">Danışman: Prof. Dr. Emre Onur Kahya</p></div><img src="img/kapak.png"></div>""", "", "k")
sl("GEÇEN SUNUMDAN BU YANA", "Ne değişti?", """<table style="margin-top:26px"><tr><th></th><th>Geçen sunum</th><th>Bugün</th></tr>
<tr><td><b>Düşünürken test</b></td><td>8 drone’lu kare, yarıda kaldı</td><td><b>178 test karesi</b>, 512 token’a kadar düşünme</td></tr>
<tr><td><b>LoRA tekrarı</b></td><td>1 seed</td><td><b>3 seed</b>, üçünde de aynı sonuç</td></tr>
<tr><td><b>Bilgi nerede kayboluyor?</b></td><td>4 kareyle logit lens</td><td>30 karede <b>activation patching</b> (neden–sonuç)</td></tr>
<tr><td><b>Termal mi, model mi?</b></td><td>bakılmadı</td><td>aynı ölçüm <b>RGB</b> karelerde</td></tr>
<tr><td><b>Görsel modeller</b></td><td>yoktu</td><td>CLIP, DINOv2, ResNet-18 ve <b>Qwen’in kendi gözü</b></td></tr>
<tr><td><b>Eğitimsiz müdahale</b></td><td>plandı</td><td>denendi, test’te <b>doğrulanmadı</b></td></tr></table>""", "→ Ölçütleri deneylerden önce yazıp GitHub’a koydum")
sl("MOTİVASYON", "Neden termal kamera?", '<div class="g" style="grid-template-columns:repeat(4,1fr)">' + "".join(
    f'<div><img src="img/ornek{i}.png" style="height:270px;object-fit:cover"><p style="text-align:center;margin-top:8px"><b>{t}</b></p></div>' for i, t in enumerate(("drone var", "drone var · şehir", "drone var · ağaç", "drone yok"), 1))
   + '</div><div class="g" style="grid-template-columns:repeat(3,1fr)"><div class="c"><p><b>Gece ve siste görür</b></p><p class="kc">ışığı değil ısıyı ölçer</p></div><div class="c"><p><b>Drone küçük bir ısı lekesi</b></p><p class="kc">model gerçekten bakmazsa bulamaz</p></div><div class="c"><p><b>Modeller renkli fotoğrafla eğitilmiş</b></p><p class="kc">termal onlar için yabancı</p></div></div>')
sl("DENEY DÜZENİ", "Nasıl ölçüyorum?", """<div class="g" style="grid-template-columns:repeat(3,1fr)"><div class="c"><h2>Model</h2><p>Qwen3-VL-2B-Thinking<br>28 katman · cevaptan önce düşünür</p></div>
<div class="c"><h2>Veri</h2><p>Anti-UAV termal videoları<br>eğitim 160 · validation 67 · test 91 video</p></div><div class="c"><h2>Soru</h2><p>“Bu görüntüde drone var mı?”<br>Model düşünür, kararı <b>kendisi yazar</b></p></div></div>
<div class="g" style="grid-template-columns:repeat(3,1fr)"><div class="c"><h2 class="m">Bulunan drone</h2><p>91 drone’lu karenin kaçına “var” dedi?</p></div><div class="c"><h2 class="o">Boşa “yok”</h2><p>87 boş karenin kaçına “yok” dedi?</p></div>
<div class="c"><h2>Denge doğruluğu</h2><p>İkisinin ortalaması.<br>%50 = yazı tura, %100 = kusursuz</p></div></div>""", "→ Ayar validation’da seçilir, sonuç test’te ölçülür · yazılmayan karar yanlış sayılır")
sl("PROBLEM", "Model lekeyi görüyor, ama “drone” demiyor", """<div style="display:grid;grid-template-columns:480px 1fr;gap:60px;margin-top:70px"><div><p class="kc">bulunan drone (test)</p><div class="b" style="font-size:96px">40 / 91</div><div class="b o">%44</div>
<p style="margin-top:22px">Boş karelerde ise 87’nin 83’üne doğru “yok” diyor.</p></div><div><p class="kc" style="margin-bottom:12px">Drone olan bir karede modelin düşüncesi:</p>
<q>“…the bright spot is in the center. A drone would have a more defined structure. Since the image is blurry, we can't confirm. So DECISION: NO.”</q><p style="margin-top:22px">Yani: “Ortada parlak bir şey var ama bulanık, emin olamam; <b>yok</b>.”</p></div></div>""", "→ Soru: bu bilgi modelin içinde nerede kayboluyor?", "k")
sl("BULGU 1 · 60 TERMAL + 60 RGB KARE (VALIDATION)", "Düşünmek renklide çok, termalde az işe yarıyor", '<div style="display:grid;grid-template-columns:800px 1fr;gap:40px;margin-top:22px">' + cizgi(
    [0, 32, 64, 128, 256, 512], [("RGB", [32, 48, 58, 71, 77, 81], M), ("Termal", [3, 3, 16, 19, 23, 29], T)], 800, 460, "modele verilen düşünme payı (token)", "bulunan drone")
   + '<div><div class="c"><h2 class="m">RGB</h2><p>%32 → %81</p></div><div class="c" style="margin-top:20px"><h2 class="o">Termal</h2><p>%3 → %29</p></div><p class="kc" style="margin-top:20px">Aynı videolar, aynı model. Düşünürken görüntüye giden dikkat ikisinde de benzer azalıyor; yani sorunu tek başına bu açıklamıyor.</p></div></div>', "→ “Daha çok düşünsün” termalde çözüm değil")
sl("BULGU 2 · GÖRSEL MODELLERLE KIYAS (178 TEST KARESİ)", "Modelin gözü drone’u ayırıyor", '<div style="display:grid;grid-template-columns:870px 1fr;gap:40px;margin-top:20px">' + bar(
    [("sadece|parlaklık", 73, G), ("DINOv2", 89, G), ("ResNet-18|(3 seed ort.)", 92, G), ("CLIP", 96, G), ("Qwen’in|gözü", 96, M), ("Qwen|düşünerek", 70, T)], 870, 460)
   + '<div><p class="kc">Denge doğruluğu</p><p style="margin-top:14px">Qwen’in görsel kodlayıcısını ayırıp ucuna <b>basit bir sınıflandırıcı</b> koydum: <b>%96</b>.</p><p style="margin-top:14px">Aynı model düşünüp cevap yazınca: <b>%70</b>.</p><p class="kc" style="margin-top:18px">Dikkat: sınıflandırıcılar etiketle eğitildi, Qwen eğitilmedi. Farkın bir kısmı karar eşiğinin kaymasından geliyor.</p></div></div>', "→ Hata görmede değil: bilgi gözden giriyor, cevaba tam taşınmıyor")
sl("BULGU 3 · ACTIVATION PATCHING (30 DRONE’LU KARE)", "Görsel bilgi 10–16. katmanlarda aktarılıyor", '<div style="display:grid;grid-template-columns:830px 1fr;gap:40px;margin-top:20px">' + cizgi(
    [4, 8, 10, 12, 14, 16, 18], [("Termal", [95, 93, 92, 58, 25, 13, 0], T)], 830, 460, "katman", "kararın geri gelen kısmı")
   + '<div><h2>Nasıl yaptım?</h2><p>1. Drone’u resimden sildim, karar “yok”a kaydı.</p><p>2. Tek bir katmana <b>orijinal</b> görüntü bilgisini geri koydum.</p><p>3. Karar ne kadar geri geldi?</p><p style="margin-top:18px">10. katmana kadar neredeyse tamamı; 18’den sonra hiç.</p></div></div>', "→ 18. katmandan sonra görüntüye müdahale etmek için çok geç")
sl("DENEY 1 · EĞİTİMSİZ MÜDAHALE (TEST)", "İtmek yetmedi: umut veren sonuç doğrulanmadı", """<div class="g" style="grid-template-columns:repeat(3,1fr)"><div class="c"><h2>Denedim</h2><p><b>Fren:</b> düşünmeyi kısaltma<br><b>Gözlük:</b> görüntüye daha çok baktırma<br><b>Tercüman:</b> termali RGB’ye benzetme</p></div>
<div class="c"><h2>Validation</h2><p>Tercüman umut verdi:</p><div class="b m">39 → 51</div><p class="kc">67 drone’da, p = 0,012</p></div><div class="c"><h2>Test</h2><p>Ölçütü geçemedi:</p><div class="b o">40 → 50</div><p class="kc">91 drone’da, p = 0,087</p></div></div>
<div class="c" style="margin-top:24px"><p><b>Kontrol:</b> 19 rastgele yön de denedim; 23 ile 57 arası drone buldular, ikisi tercüman kadar ya da daha iyiydi. Yani kazanç şanstan ayırt edilemiyor.</p></div>""", "→ Tek bir rastgele kontrol yetmez; bu, yöntem açısından önemli bir ders")
sl("DENEY 2 · HEDEFLİ LORA", "Küçük bir ek parça, doğru katmana", """<div class="g" style="grid-template-columns:1fr 1fr"><div class="c"><h2>LoRA nedir?</h2><p>Modelin 2 milyar ağırlığı donuk kalır; seçilen katmanlara <b>küçük bir ek parça</b> takılıp eğitilir. Modelin yaklaşık <b>binde biri</b>. Parça çıkarılınca model eski haline döner.</p></div>
<div class="c"><h2>Eğitim</h2><p>609 termal kare · 300 adım · 3 seed</p><p class="kc">test videoları eğitimde yok</p></div><div class="c"><h2 class="m">Katman 8–14</h2><p>görsel bilginin aktarıldığı yer (Bulgu 3)</p></div><div class="c"><h2 style="color:#8B3BB8">Katman 17–23</h2><p>WeightWatcher’ın “zayıf” dediği yer, ilk tahminim</p></div></div>""", "→ Önceden yazılan ölçüt: 3 seed’in üçünde de anlamlı iyileşme (p < 0,05)")
sl("ANA SONUÇ · 178 TEST KARESİ, MODEL DÜŞÜNEREK KARAR VERİYOR", "LoRA 8–14: 40 drone yerine 83–86 drone", '<div style="display:grid;grid-template-columns:480px 480px 1fr;gap:30px;margin-top:18px"><div><h2>Bulunan drone</h2>' + bar(
    [("orijinal", 44, G), ("LoRA|17–23", 56, P), ("LoRA|8–14", 93, M)], 470, 400) + '</div><div><h2>Boş kareye “yok”</h2>' + bar([("orijinal", 95, G), ("LoRA|17–23", 94, P), ("LoRA|8–14", 87, M)], 470, 400)
   + '</div><div style="padding-top:40px"><p><b>Denge</b></p><div class="b m" style="font-size:42px">%70 → %90</div><p style="margin-top:18px"><b>43–46</b> kare düzeldi, <b>0</b> kare bozuldu</p><p class="kc">drone’lu kareler, p &lt; 10⁻¹²</p><p style="margin-top:18px">Düşünce <b>202 → 119–148</b> token</p></div></div>', "→ Ölçüt sağlandı · yer önemli: aynı parça 17–23’te çok daha az işe yarıyor")
sl("ÖRNEK · AYNI TEST KARESİ (DRONE VAR)", "Düşüncenin kendisi değişti", """<div class="g" style="grid-template-columns:1fr 1fr"><div class="c"><h2>Orijinal → “yok”</h2><q>“…a faint, blurry white shape in the center. A drone… would typically have a distinct shape… The shape doesn't match what a drone would look like.”</q><p style="margin-top:20px">Bulanık → <b>drone değil</b></p></div>
<div class="c"><h2 class="m">LoRA 8–14 → “var”</h2><q>“…a small, compact object that can be seen as a bright spot against a dark background… which matches what a drone might look like…”</q><p style="margin-top:20px">Koyu fonda küçük parlak leke → <b>drone</b></p></div></div>
<p class="kc" style="margin-top:24px">Eğitimde yalnız son karara baktım, düşünce metnini öğretmedim. Yine de modelin gerekçesi değişti.</p>""", "→ Model aynı lekeyi görüyor, ama artık başka yorumluyor")
sl("BEDEL VE İYİLEŞTİRME", "Yanlış alarmı azaltabilir miyim?", (tablo(B) + '<p class="kc" style="margin-top:16px">3 seed ortalaması · koyu satır: önceden yazdığım kurala göre seçilen ayar</p>' + NOT.get("B_test", "")) if B else '<p style="margin-top:24px">LoRA 8–14 boş karelerde 87’de 83 yerine 75–76 doğru: daha çok drone, ama <b>7–8 fazladan yanlış alarm</b>.</p>' + SIMDI, NOT.get("B", ""))
sl("YENİ YÖNTEMLER", "Tek yol LoRA mı? Üç farklı fikir", (tablo(C) + '<p class="kc" style="margin-top:16px">Koyu satır: seçilen yöntem; yalnız o test’te koşuldu</p>' + NOT.get("C_test", "")) if C else """<div class="g" style="grid-template-columns:repeat(3,1fr)"><div class="c"><h2>Düşünce eğitimi</h2><p>Model, kendi ürettiği <b>doğru düşüncelerden</b> öğreniyor</p></div><div class="c"><h2>Tek vektör</h2><p>2,2 milyon sayı yerine <b>2.048</b> sayı: hata tek yönlü bir kayma mı?</p></div><div class="c"><h2>Kontrast</h2><p>Eğitim yok, görüntü netleştiriliyor</p></div></div>""" + SIMDI, NOT.get("C", ""))
sl("DÜRÜST KIYAS", "Düşünmek bu görevde gerekli mi?", """<table style="margin-top:26px"><tr><th>Yöntem (178 test karesi)</th><th class="s">Bulunan drone</th><th class="s">Boşa “yok”</th><th class="s">Denge</th></tr>
<tr><td>Orijinal, düşünerek</td><td class="s">40/91</td><td class="s">83/87</td><td class="s">%70</td></tr><tr><td>Threshold ayarı, düşünerek</td><td class="s">67/91</td><td class="s">78/87</td><td class="s">%82</td></tr>
<tr class="v"><td>LoRA 8–14, düşünerek (3 seed)</td><td class="s">83–86/91</td><td class="s">75–76/87</td><td class="s">%89–90</td></tr><tr><td>Tek vektör, düşünerek (3 seed)</td><td class="s">84/91</td><td class="s">72–73/87</td><td class="s">%88</td></tr><tr><td>Threshold ayarı, düşünmeden</td><td class="s">80/91</td><td class="s">82/87</td><td class="s">%91</td></tr>
<tr><td>LoRA 8–14, düşünmeden (3 seed)</td><td class="s">79–82/91</td><td class="s">84–87/87</td><td class="s">%93</td></tr><tr><td>Qwen’in gözü + sınıflandırıcı</td><td class="s">87/91</td><td class="s">84/87</td><td class="s">%96</td></tr></table>""", "→ Bu basit soruda düşünmek kazandırmıyor; LoRA’nın katkısı düşünen modeli onarmak")
sl("SINIRLAR VE DÜZELTMELER", "Nelere dikkat etmek gerekir?", """<div class="g" style="grid-template-columns:1fr 1fr"><div class="c"><h2>Sınırlar</h2><p>• Tek veri seti, tek model<br>• Test 91 video ama yalnız <b>10 çekim</b><br>• Kırpılmış karede “var/yok” sorusu, tam karede arama değil<br>• Test kareleri LoRA için daha önce de ölçüldü</p></div>
<div class="c"><h2>Geçen sunuma göre düzelttiklerim</h2><p>• “Düşündükçe görüntüden kopuyor, hata bu yüzden”: RGB’de de kopuyor, tek başına <b>açıklamıyor</b><br>• “Hedef 17–23”: daha erken katmanlar (<b>8–14</b>) daha iyi çıktı<br>• Pruning recall’u artırdı ama dili bozdu; <b>bıraktım</b></p></div></div>""", "→ Sıradaki: başka bir termal veri seti ve daha büyük model")
sl("ÖZET", "Dört cümlede", """<div class="g" style="grid-template-columns:1fr 1fr">""" + "".join(f'<div class="c" style="padding:34px"><h2><span class="o">{i}</span>&nbsp; {a}</h2><p>{b}</p></div>' for i, a, b in (
    (1, "Göz görüyor", "Qwen’in gözü %96, yazdığı cevap %70"), (2, "Yer belli", "görsel bilgi 10–16. katmanlarda aktarılıyor"), (3, "Doğru yere küçük parça", "40 → 83–86 drone (91’de); tek vektörle bile 84"), (4, "Bedeli var", "boş karelerde 7–8 fazladan hata (87’de)")))
   + '</div><h1 class="o" style="text-align:center;margin-top:44px">Teşekkürler</h1>', "", "k")
KAY = """Logit lens · nostalgebraist (2020). interpreting GPT: the logit lens. LessWrong.|VLM yorumlama · Neo vd. (2025). Towards Interpreting Visual Information Processing in Vision-Language Models. ICLR 2025. arXiv:2410.07149|Reasoning VLM · Liu vd. (2025). More Thinking, Less Seeing? NeurIPS 2025. arXiv:2505.21523|ThermEval · Shrivastava vd. (2026). KDD 2026. doi:10.1145/3770855.3817469|WeightWatcher · Martin, Peng & Mahoney (2021). Nature Communications. arXiv:2002.06716|AlphaLoRA · Qing vd. (2024). EMNLP 2024. arXiv:2410.10054|LoRA · Hu vd. (2022). ICLR 2022. arXiv:2106.09685|STaR · Zelikman vd. (2022). Bootstrapping Reasoning With Reasoning. NeurIPS 2022. arXiv:2203.14465|CLIP · Radford vd. (2021). ICML 2021. arXiv:2103.00020|DINOv2 · Oquab vd. (2023). arXiv:2304.07193|ResNet · He vd. (2016). CVPR 2016. arXiv:1512.03385|Model · Bai vd. (2025). Qwen3-VL Technical Report. arXiv:2511.21631|Veri · Jiang vd. (2021). Anti-UAV. arXiv:2101.08466"""
sl("KAYNAKÇA", "Kaynaklar", '<ol style="columns:2;column-gap:50px;margin-top:26px;padding-left:24px">' + "".join(f'<li style="font-size:17px;margin-bottom:10px;break-inside:avoid">{k}</li>' for k in KAY.split("|")) + "</ol>")

h = f'<!doctype html><html lang="tr"><meta charset="utf-8"><title>Termal VLM sunumu</title><style>{CSS}</style><body>'
for i, (u, b, ic, son, sin) in enumerate(S, 1):
    h += f'<section class="{sin}">' + (f'<div class="ust">● {u}</div><h1>{b}</h1>' if b else "") + ic + (f'<div class="son">{son}</div>' if son else "")
    h += (f'<div class="alt"><span>Termal VLM · Elif Beyza Çınar</span><span>{i} / {len(S)}</span></div>' if i > 1 else "") + "</section>"
d = Path(__file__).parent
if "--notlu" in sys.argv:  # her slaytın altına açıklama: sunumu dinlemeyen okuyucu için
    sys.argv.remove("--notlu")
    parca = h.split("</section>")
    for i, n in enumerate(json.load(open(d / "notlar.json", encoding="utf-8"))):
        parca[i] += f'</section><div class="not">{n}</div>'
    parca[len(S) - 1] += '</section><div class="not"></div>'
    h = "".join(parca).replace("</style>", "@page{size:1440px 1030px}section{break-after:avoid!important;page-break-after:avoid!important}"
        ".not{box-sizing:border-box;width:1440px;height:219px;padding:26px 90px;background:#fff;font:400 23px/1.45 'Nunito Sans';color:#1B2440;break-after:page}.not:last-child{break-after:auto}</style>")
HTML = d / ("sunum_notlu.html" if "class=\"not\"" in h else "sunum.html")
HTML.write_text(h, encoding="utf-8", newline="\n")
if __name__ == "__main__":
    tar = next(p for p in (Path("C:/Program Files/Google/Chrome/Application/chrome.exe"), Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"), Path("/usr/bin/chromium")) if p.exists())
    cik = Path(sys.argv[1]) if len(sys.argv) > 1 else d / "Termal_VLM_Sunum.pdf"
    subprocess.run([str(tar), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000", f"--print-to-pdf={cik}", HTML.as_uri()], check=True, capture_output=True, timeout=55)
    print(len(S), "slayt ->", cik)
