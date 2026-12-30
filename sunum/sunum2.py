"""İkinci sunumu docs/veri altındaki ölçümlerden üretir (HTML -> Chrome/Edge -> PDF).

  python sunum/sunum2.py Sunum_2.pdf
"""
import csv
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

D = Path(__file__).resolve().parent
V = D.parent / "docs" / "veri"
MAVI, TUR, GRI, INK, SOL, IZ = "#2a78d6", "#d9561f", "#8f9399", "#14181f", "#5a606b", "#e4e6ea"
js = lambda p: json.load(open(V / p, encoding="utf-8"))
cs = lambda p: list(csv.DictReader(open(V / p, encoding="utf-8")))
ort = lambda v: sum(v) / len(v)
vir = lambda x, n=3: f"{x:.{n}f}".replace(".", ",")

CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');
@page{{size:1440px 810px;margin:0}}*{{box-sizing:border-box;margin:0}}
body{{font-family:'IBM Plex Sans',sans-serif;color:{INK};-webkit-print-color-adjust:exact}}
section{{width:1440px;height:810px;background:#fff;padding:52px 84px 0;position:relative;overflow:hidden;break-after:page}}
section:last-child{{break-after:auto}}
.bol{{font-size:17px;font-weight:600;color:{MAVI};margin-bottom:8px}}
h1{{font-size:37px;line-height:1.2;font-weight:600;letter-spacing:-.4px;max-width:1240px}}
.alt{{position:absolute;left:84px;right:84px;bottom:24px;padding-top:10px;border-top:1px solid {IZ};display:flex;justify-content:space-between;font-size:14px;color:{SOL}}}
.ic{{margin-top:30px}}p,li{{font-size:22px;line-height:1.46}}.kc{{font-size:18px;color:{SOL};line-height:1.45}}
h2{{font-size:22px;font-weight:600;margin-bottom:8px}}
table{{border-collapse:collapse;width:100%}}th{{font-size:17px;font-weight:500;color:{SOL};text-align:left;padding:8px 12px;border-bottom:2px solid {INK}}}
td{{font-size:21px;padding:10px 12px;border-bottom:1px solid {IZ};vertical-align:top}}.s{{text-align:right!important;font-variant-numeric:tabular-nums;white-space:nowrap}}
tr.v td{{font-weight:600;background:#eaf2fc}}
.iki{{display:grid;gap:56px;align-items:start}}.yan p+p,.yan p+h2,.yan ul+h2,.yan ul+p{{margin-top:18px}}
.yor{{position:absolute;left:84px;right:84px;bottom:74px;font-size:22px;font-weight:600;line-height:1.35;background:#eef1f5;padding:13px 20px}}
q{{quotes:none;display:block;font-size:20px;line-height:1.5;color:#2c323c}}svg text{{font-family:'IBM Plex Sans';fill:{INK}}}
ul{{padding-left:22px}}li+li{{margin-top:8px}}
"""
L = []


def sl(bol, bas, ic, yor=""):
    L.append((bol, bas, ic, yor))


def T(x, y, s, a="start", f=17, c=INK, w=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" font-size="{f}" font-weight="{w}" style="fill:{c}">{s}</text>'


def svg(w, h, s):
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">{s}</svg>'


def cizgi(xs, ser, w, h, xad):
    l, r, t, b = 56, 130, 16, 62
    X, Y = lambda i: l + (w - l - r) * i / (len(xs) - 1), lambda v: t + (h - t - b) * (1 - v)
    s = "".join(f'<line x1="{l}" x2="{w-r}" y1="{Y(g)}" y2="{Y(g)}" stroke="{IZ}"/>' + T(l - 10, Y(g) + 6, f"%{g*100:.0f}", "end", 16, SOL) for g in (0, .25, .5, .75, 1))
    s += "".join(T(X(i), h - b + 26, x, "middle", 17, SOL) for i, x in enumerate(xs)) + T((l + w - r) / 2, h - 6, xad, "middle", 17, SOL)
    for ad, v, c in ser:
        s += f'<polyline fill="none" stroke="{c}" stroke-width="2.5" points="{" ".join(f"{X(i):.1f},{Y(q):.1f}" for i, q in enumerate(v))}"/>'
        s += "".join(f'<circle cx="{X(i):.1f}" cy="{Y(q):.1f}" r="5.5" fill="{c}" stroke="#fff" stroke-width="2"/>' for i, q in enumerate(v))
        s += T(X(len(xs) - 1) + 14, Y(v[-1]) + 1, ad, f=18, w=600) + T(X(len(xs) - 1) + 14, Y(v[-1]) + 22, f"%{100*v[-1]:.0f}", f=17)
    return svg(w, h, s)


def nokta(satir, w, x0, x1, tik, et, lx=330, sy=58, birim="", dikey=None):
    """satir: [(ad, değerler, renk, sağdaki yazı)]; her nokta bir koşu."""
    r, t = 150, 12
    h = t + sy * len(satir) + 56
    X = lambda v: lx + (w - lx - r) * (v - x0) / (x1 - x0)
    s = "".join(f'<line x1="{X(g):.1f}" x2="{X(g):.1f}" y1="{t}" y2="{h-50}" stroke="{IZ}"/>' + T(X(g), h - 28, f"{g:g}".replace(".", ",") + birim, "middle", 16, SOL) for g in tik)
    if dikey is not None:
        s += f'<line x1="{X(dikey):.1f}" x2="{X(dikey):.1f}" y1="{t}" y2="{h-50}" stroke="{SOL}" stroke-dasharray="5 4"/>'
    s += T(lx + (w - lx - r) / 2, h - 4, et, "middle", 16, SOL)
    for i, (ad, vs, c, yz) in enumerate(satir):
        y = t + sy * (i + .5)
        s += T(lx - 18, y + 6, ad, "end", 19, INK, 600 if c == MAVI else 400) + T(w - r + 16, y + 6, yz, f=18, w=600 if c == MAVI else 400)
        gor = defaultdict(int)
        for v in sorted(vs):  # üst üste gelen koşular dikeyde ayrılır
            k = round(X(v) / 12)
            j = gor[k]
            gor[k] += 1
            dy = (0 if j == 0 else ((j + 1) // 2) * 13 * (1 if j % 2 else -1))
            s += f'<circle cx="{X(v):.1f}" cy="{y+dy:.1f}" r="6.5" fill="{c}" stroke="#fff" stroke-width="1.6"/>'
    return svg(w, h, s)


def iki(a, b, oran="1fr 400px"):
    return f'<div class="iki" style="grid-template-columns:{oran}"><div>{a}</div><div class="yan">{b}</div></div>'


def tab(bas, satir, vurgu=(), sol=1):
    h = "<table><tr>" + "".join(f'<th class="{"s" if i >= sol else ""}">{x}</th>' for i, x in enumerate(bas)) + "</tr>"
    for j, r in enumerate(satir):
        h += f'<tr class="{"v" if j in vurgu else ""}">' + "".join(f'<td class="{"s" if i >= sol else ""}">{x}</td>' for i, x in enumerate(r)) + "</tr>"
    return h + "</table>"


# ------------------------------------------------------------------ ölçümler
oz = {r["kosul"].split(" ")[0]: r for r in cs("lora_tam_test/ozet.csv")}
S3 = (0, 1, 2)
lo = [oz[f"lora_8_14_s{s}"] for s in S3]
ge = [oz[f"lora_17_23_s{s}"] for s in S3]
dg = lambda rs: [float(r["denge"]) for r in rs]


def say(rows):  # kosul -> (drone'lu doğru, n, drone'suz doğru, n, yanlış "var")
    g = defaultdict(lambda: [0] * 5)
    for r in rows:
        k, d, y = r["kosul"], r["karar"], r["label"]
        g[k][1 if y == "1" else 3] += 1
        g[k][0 if y == "1" else 2] += d == y
        g[k][4] += y == "0" and d == "1"
    return g


den = lambda g: (g[0] / g[1] + g[2] / g[3]) / 2
yy = say(cs("yeni_yontemler/kararlar.csv"))
vk = say(cs("vektor_kontrol/kararlar.csv"))
iy = say(cs("lora_iyilestirme/kararlar_val.csv"))
n3 = say(cs("lora_iyilestirme/kararlar_test_neg3.csv"))
tam = say(cs("lora_tam_test/kararlar.csv"))
vt = [yy[f"test_yon10_s{s}"] for s in S3]
vv = [yy[f"val_yon10_s{s}"] for s in S3]
rast = [vk[f"rast_{i:02d}"] for i in range(19)]
bv = tam["base_val"]
assert min(ort([den(x) for x in vv]) - den(r) for r in rast) > 0

B = [r for r in cs("mekanizma/butce.csv") if r["label"] == "1"]
BUT = (0, 32, 64, 128, 256, 512)
but = {m: [ort([float(r[f"delta_{b}"]) > 0 for r in B if r["modality"] == m]) for b in BUT] for m in ("ir", "rgb")}
YA = [r for r in cs("mekanizma/yamalama.csv") if r["modality"] == "ir" and r["where"] == "all_image"]
kat = sorted({int(r["layer"]) for r in YA})
geri = []
for k in kat:
    q = [r for r in YA if int(r["layer"]) == k]
    f = lambda a: ort([float(r[a]) for r in q])
    geri.append(max(0.0, (f("patched") - f("corrupt")) / (f("clean") - f("corrupt"))))
print("bütçe", {k: [round(x, 2) for x in v] for k, v in but.items()}, "\nyamalama", dict(zip(kat, [round(x, 2) for x in geri])))
RY = cs("rastgele_yon/ozet.csv") + [r for r in cs("test_t2r/ozet.csv") if r["kosul"].startswith("rand")]
ry = {r["kosul"]: int(r["pos_dogru"]) for r in RY}
print("rastgele test", ry)
gm = [r for r in cs("gorsel_model/ozet.csv") if r["sinama"] == "ir" and r["bolme"] == "test" and r["egitim"] in ("ir", "-")]
cek = defaultdict(lambda: defaultdict(list))
for r in cs("lora_tam_test/kararlar.csv"):
    if r["label"] == "1" and r["kosul"] in ("base", "lora_8_14_s0", "lora_8_14_s1", "lora_8_14_s2"):
        cek["_".join(r["crop_id"].split("_")[1:3])][r["kosul"][:4]].append(r["karar"] == "1")

dm = {(r["model"], r["kosul"]): r for r in cs("diger_modeller/ozet.csv")}
DM = lambda m, y: [dm[m, f"{y}_s{s}"] for s in S3]
ara = lambda rs, k: f"{min(int(r[k]) for r in rs)}–{max(int(r[k]) for r in rs)}"
dara = lambda rs: f"{vir(min(float(r['denge']) for r in rs))}–{vir(max(float(r['denge']) for r in rs))}"

# ------------------------------------------------------------------ slaytlar
sl("", "", f"""<div style="display:grid;grid-template-columns:1fr 400px;gap:70px;padding-top:80px"><div>
<p style="font-weight:600;color:{MAVI}">İkinci sunum: deney sonuçları</p><h1 style="font-size:46px;margin-top:18px">Termal Görüntülerde Görsel Dil Modellerinin Düşünme Sürecinin Mekanistik Analizi ve İyileştirilmesi: Drone Tespiti Uygulaması</h1>
<p style="margin-top:46px;font-weight:600">Elif Beyza Çınar</p><p>İTÜ Fizik Mühendisliği</p><p class="kc" style="margin-top:6px">Danışman: Prof. Dr. Emre Onur Kahya · Aralık 2026</p>
<p class="kc" style="margin-top:36px">Kod, ham veri ve deney planları: github.com/cinarel21/termal-vlm</p></div><img src="img/kapak.png" style="width:400px;margin-top:14px"></div>""")

sl("Özet", "Küçük ve doğru yere yapılan bir müdahale, düşünen modelin termaldeki hatasını büyük ölçüde düzeltiyor",
   f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:44px;border-top:2px solid {INK};padding-top:20px">' + "".join(
       f'<div><div style="font-size:42px;font-weight:600;letter-spacing:-1px;white-space:nowrap;color:{c}">{a}</div><p class="kc" style="margin-top:6px;color:{INK}">{b}</p></div>' for a, b, c in (
           ("40 → 83–86", "91 test karesinde bulunan drone. LoRA, katman 8–14, üç eğitim tekrarı", MAVI),
           ("0,70 → 0,89–0,90", "denge doğruluğu (drone’lu ve boş karelerdeki başarının ortalaması)", MAVI),
           ("83 → 75–76", "87 boş karede doğru “yok”: müdahalenin bedeli", TUR))) + """</div>
<ul style="margin-top:34px"><li><b>Bilgi modele giriyor:</b> modelin kendi görsel kodlayıcısı aynı kareleri 0,96 doğrulukla ayırıyor.</li>
<li><b>Aktarım yeri:</b> görsel bilgi 10–16. katmanlar arasında metne geçiyor; geç katmanlara müdahale zayıf kalıyor.</li>
<li><b>Hatanın yapısı:</b> 10. katmana eklenen tek bir vektör (2.048 sayı) 84/91 drone buluyor. Aynı uzunlukta 19 rastgele vektörün hiçbiri ortalamasına yetişmiyor.</li>
<li><b>Başka modeller:</b> aynı hata ve aynı düzeltme InternVL3.5-2B ve Qwen3-VL-4B’de de görülüyor.</li></ul>""")

sl("Araştırma soruları", "Altı soru, altı ölçüm", tab(["Soru", "Yöntem", "Bulgu"], [
    ["Düşünmek termalde işe yarıyor mu?", "0–512 token düşünme bütçesi, termal ve renkli", "Az: termalde %3 → %29, renklide %32 → %81"],
    ["Hata görmede mi, sonrasında mı?", "Yalnız görsel modellerle kıyas", "Büyük ölçüde sonrasında: göz 0,96, yazılan cevap 0,70"],
    ["Görsel bilgi nerede aktarılıyor?", "Activation patching", "10–16. katmanlar"],
    ["Eğitmeden düzeltilebilir mi?", "Yönlendirme, dikkat artırma, erken durdurma", "Doğrulanmadı"],
    ["Küçük bir eğitimle düzeltilebilir mi?", "Hedefli LoRA ve tek öğrenilmiş vektör", "Evet: 83–86 ve 84 drone (91’de)"],
    ["Yalnız bu modele mi özgü?", "Aynı deney, iki başka görsel dil modeli", "Hayır: iki modelde de aynı hata, aynı düzeltme"]], (4, 5), 3),
   "Birinci sunumda bu soruların ön sonuçları vardı. Burada tam test, üç eğitim tekrarı ve kontroller var.")

sl("Yöntem", "Ayarlar validation’da seçildi, planlar koşudan önce yazıldı", iki(tab(["Bölme", "Video", "Drone’lu kare", "Boş kare", "Kullanım"], [
    ["Eğitim", "160", "320", "289", "LoRA ve vektör eğitimi"], ["Validation", "67", "67", "62", "ayar seçimi, kontroller"], ["Test", "91", "91", "87", "son ölçüm"]]) +
    '<h2 style="margin-top:36px">Model ve görev</h2><p>Ana model Qwen3-VL-2B-Thinking, 28 katman. Model termal kırpmaya bakıyor, 512 tokene kadar düşünüyor ve “drone var / yok” kararını kendisi yazıyor. Yazılmayan karar yanlış sayılıyor.</p>',
    '<h2>Ölçüler</h2><ul><li>Bulunan drone, boş karede doğru “yok”</li><li>Denge doğruluğu: ikisinin ortalaması, 0,5 şans düzeyi</li></ul><h2>İstatistik</h2><ul><li>Aynı karelerde eşli işaret testi</li><li>10 ayrı çekim düzeyinde ikinci kontrol</li><li>Üç eğitim tekrarı (seed 0, 1, 2)</li></ul>', "1fr 420px"),
   "Ana testlerin seçim kuralları ve başarı ölçütleri, sonuçlardan önce tarihli olarak GitHub’a kondu.")

sl("Başlangıç durumu", "Orijinal model 91 drone’un 40’ını buluyor", iki(tab(["178 test karesi", "“Var” dedi", "“Yok” dedi", "Karar yazmadı"], (lambda q: [
    ["Drone var (91)"] + [sum(r["label"] == "1" and r["karar"] == k for r in q) for k in ("1", "0", "")],
    ["Drone yok (87)"] + [sum(r["label"] == "0" and r["karar"] == k for r in q) for k in ("1", "0", "")]])([r for r in cs("lora_tam_test/kararlar.csv") if r["kosul"] == "base"])) +
    '<p style="margin-top:30px">Boş karelerde model güvenilir. Hata tek yönlü: drone olan karelerde “yok” diyor ya da karara varamıyor.</p>',
    '<h2>Drone olan bir karede modelin düşüncesi</h2><q>“…the bright spot is in the center. A drone would have a more defined structure. Since the image is blurry, we can’t confirm. So DECISION: NO.”</q><p class="kc" style="margin-top:16px">Model parlak lekeyi tarif ediyor, sonra bulanık olduğu için “yok” diyor.</p>', "1fr 460px"),
   "Denge doğruluğu 0,697. Model lekeyi fark ediyor ama kararına yansıtmıyor.")

sl("Sonuç 1: düşünme bütçesi", "Daha uzun düşünmek renkli görüntüde çok, termalde az kazandırıyor", iki(cizgi(BUT, [("Renkli", but["rgb"], MAVI), ("Termal", but["ir"], TUR)], 800, 440, "modele verilen düşünme payı (token)"),
   '<p>Dikey eksen: bulunan drone oranı. Her modalitede 31 drone’lu, 29 boş validation karesi.</p><p>Aynı videolar, aynı model, aynı soru. Yalnız kamera türü değişiyor.</p><p class="kc">Düşünürken görüntüye giden dikkat iki modalitede de benzer biçimde azalıyor. Bu yüzden dikkat kaybı termaldeki farkı tek başına açıklamıyor.</p>'),
   "Termaldeki sorun, modele daha çok düşünme süresi vererek çözülmüyor.")

AD = {"parlaklik": "Yalnız parlaklık", "dinov2": "DINOv2", "resnet18": "ResNet-18, ince ayar", "clip": "CLIP", "qwen_goz": "Qwen’in görsel kodlayıcısı"}
gs = [(ad, [float(r["denge"]) for r in gm if r["model"] == k], MAVI if k == "qwen_goz" else GRI) for k, ad in AD.items()]
gs = [(a, v, c, vir(v[0]) if len(v) == 1 else f"{vir(min(v))}–{vir(max(v))}") for a, v, c in gs]
sl("Sonuç 2: yalnız görsel modeller", "Modelin gözü drone’u ayırıyor; bilgi yazılan cevaba tam taşınmıyor", iki(nokta(
    [("Qwen3-VL, düşünerek", [float(oz["base"]["denge"])], TUR, vir(float(oz["base"]["denge"])))] + gs, 820, .5, 1, (.5, .6, .7, .8, .9, 1), "test denge doğruluğu", 290),
   '<p>Görsel modellere drone/boş ayıran basit bir sınıflandırıcı eklendi ve aynı eğitim kareleriyle eğitildi. ResNet-18 üç kez eğitildi.</p><p>Qwen’in kendi görsel kodlayıcısı 91 drone’un 87’sini, 87 boş karenin 84’ünü doğru ayırıyor.</p><p class="kc">Kıyas tam eşit değil: sınıflandırıcılar etiketle eğitildi, orijinal Qwen eğitilmedi. Farkın bir kısmı karar eşiğinin kaymasından geliyor.</p>'),
   "Hata büyük ölçüde görmede değil, görülenin karara dönüştüğü bölümde.")

sl("Sonuç 3: activation patching", "Görsel bilgi 10–16. katmanlar arasında metne aktarılıyor", iki(cizgi(kat, [("Termal", geri, TUR)], 820, 440, "orijinal görüntü bilgisinin geri konduğu katman"),
   '<p>Dikey eksen: kararın geri gelen kısmı (30 drone’lu kare).</p><ul style="margin-top:16px"><li>Drone görüntüden silinince karar “yok”a kayıyor.</li><li>Tek bir katmanda orijinal görüntü bilgisi geri konuyor.</li><li>Kararın ne kadar geri geldiği ölçülüyor.</li></ul><p class="kc">10. katmana kadar etki neredeyse tam. 14. katmanda dörtte bire iniyor, 18’den sonra kalmıyor.</p>'),
   "Görüntü bilgisini etkileyecek bir müdahale 16. katmandan önce yapılmalı.")

assert len([k for k in ry if k.startswith("rand")]) == 19
rv = [v for k, v in ry.items() if k.startswith("rand")]
sl("Sonuç 4: eğitimsiz müdahale", "Termali renkliye benzetme etkisi şanstan ayırt edilemedi", iki(nokta(
    [("Termal → renkli yönü", [50], TUR, "50"), (f"{len(rv)} rastgele yön", rv, GRI, f"ort. {ort(rv):.0f}")], 820, 15, 70, (20, 30, 40, 50, 60, 70), "bulunan drone, test (91’de); kesikli çizgi: orijinal model, 40", 250, 130, dikey=40),
   '<p>10. katmanda termal temsili renkliye doğru kaydırmak validation’da umut verdi: 39’dan 51’e (67 drone’da).</p><p>Test’te 40’tan 50’ye çıktı, ama önceden konan ölçütü geçemedi (p = 0,087).</p><p class="kc">Dikkat artırma ve erken durdurma yönü de anlamlı bir iyileşme vermedi.</p>'),
   "19 rastgele yönün ikisi en az onun kadar iyi. Bu yöntem başarı olarak sayılmadı.")

kt = [(a, [den(iy[f"{k}_s{s}"]) for s in ss]) for a, k, ss in (("Katman 0–6", "katman_0_6", (0, 1)), ("Katman 8–14", "doz1.0", S3), ("Katman 12–18", "katman_12_18", (0, 1)), ("Katman 17–23", "katman_17_23", (0, 1)), ("Katman 21–27", "katman_21_27", (0, 1)))]
sl("Sonuç 5: LoRA nereye konmalı?", "Erken katmanlara konan LoRA işe yarıyor, geç katmanlarda kazanç düşüyor", iki(nokta(
    [(a, v, MAVI if "8–14" in a else GRI, "ort. " + vir(ort(v))) for a, v in kt], 820, .7, .95, (.7, .75, .8, .85, .9, .95), f"validation denge doğruluğu; kesikli çizgi: orijinal model, {vir(den(bv))}", 210, 72, dikey=den(bv)),
   '<p>LoRA: modelin ağırlıkları donuk kalıyor, seçilen yedi katmana 2,2 milyon sayılık küçük bir ek eğitiliyor (modelin yaklaşık binde biri).</p><p>609 termal kare, 300 adım. Her nokta ayrı bir eğitim.</p><p class="kc">8–14 tek iyi yer değil: 0–6 ve 12–18 ona yakın. Tarama betimseldir, 8–14 bundan önce seçilmişti.</p>'),
   "Sonuç, görsel bilginin 10–16. katmanlarda aktarılmasıyla uyumlu.")

A = lambda k, rs: f"{min(int(r[k]) for r in rs)}–{max(int(r[k]) for r in rs)}"
sl("Ana sonuç: tam test", "LoRA 8–14 üç eğitimde de drone’ların 83–86’sını buluyor", tab(
    ["178 test karesi, model düşünerek", "Bulunan drone (91)", "Boş karede “yok” (87)", "Denge", "Düzelen / bozulan", "p (kare)", "p (çekim)", "Token"],
    [["Orijinal model", 40, 83, vir(.6968), "", "", "", 202]] +
    [[f"LoRA 17–23, seed {s}", r["pos_dogru"], r["neg_dogru"], vir(float(r["denge"])), f'{r["pos_duzelen"]} / {r["pos_bozulan"]}', vir(float(r["pos_p"]), 4), vir(float(r["pos_cekim_p"])), f'{float(r["ort_token"]):.0f}'] for s, r in enumerate(ge)] +
    [[f"LoRA 8–14, seed {s}", r["pos_dogru"], r["neg_dogru"], vir(float(r["denge"])), f'{r["pos_duzelen"]} / {r["pos_bozulan"]}', "&lt; 10⁻¹²", vir(float(r["pos_cekim_p"])), f'{float(r["ort_token"]):.0f}'] for s, r in enumerate(lo)], (4, 5, 6)) +
   '<p class="kc" style="margin-top:20px">Düzelen / bozulan ve p değerleri drone’lu kareler içindir, orijinal modelle eşli kıyastır. Bedel boş karelerde: doğru “yok” 83’ten 75–76’ya iniyor. Bu fazladan 7–8 hatanın 4–7’si yanlış “var”, kalanı yazılmamış karar.</p>',
   "Önceden konan ölçüt sağlandı: 43–46 kare düzeldi, drone’lu hiçbir kare bozulmadı. Model daha kısa düşünüyor.")

cs_ = sorted(cek.items(), key=lambda k: ort(k[1]["base"]))
w, hh, sy, lx = 800, 500, 43, 170
Xc = lambda v: lx + (w - lx - 40) * v
g = "".join(f'<line x1="{Xc(q)}" x2="{Xc(q)}" y1="34" y2="{34+sy*10}" stroke="{IZ}"/>' + T(Xc(q), 34 + sy * 10 + 24, f"%{q*100:.0f}", "middle", 16, SOL) for q in (0, .25, .5, .75, 1))
for i, (k, d) in enumerate(cs_):
    y, a, b = 34 + sy * (i + .5), ort(d["base"]), ort(d["lora"])
    g += T(lx - 18, y + 6, f"Çekim {i+1} ({len(d['base'])} kare)", "end", 17) + f'<line x1="{Xc(a)}" x2="{Xc(b)}" y1="{y}" y2="{y}" stroke="#b9cdea" stroke-width="4"/><circle cx="{Xc(a)}" cy="{y}" r="7" fill="{GRI}" stroke="#fff" stroke-width="1.6"/><circle cx="{Xc(b)}" cy="{y}" r="7" fill="{MAVI}" stroke="#fff" stroke-width="1.6"/>'
g += f'<circle cx="{lx+6}" cy="14" r="7" fill="{GRI}"/>' + T(lx + 20, 20, "orijinal") + f'<circle cx="{lx+126}" cy="14" r="7" fill="{MAVI}"/>' + T(lx + 140, 20, "LoRA 8–14 (üç seed ortalaması)")
sl("Ana sonuç: çekim düzeyi", "İyileşme tek bir videodan gelmiyor: 10 çekimin 9’unda var", iki(svg(w, hh, g),
   '<p>Yatay eksen: bulunan drone oranı, test.</p><p>Aynı çekimden gelen kareler birbirine benzer. Bu yüzden sonuç, çekimler tek birim sayılarak da sınandı.</p><p>9 çekim iyileşti, kötüleşen olmadı (p = 0,004). Kalan çekimde orijinal model zaten bütün drone’ları buluyordu.</p>'),
   "Bağımsız birim sayısı 10 olduğu için genelleme sınırlı; yön ise tutarlı.")

dz = [("LoRA gücü 1,0 (şimdiki)", "doz1.0"), ("LoRA gücü 0,75", "doz0.75"), ("LoRA gücü 0,5", "doz0.5"), ("LoRA gücü 0,25", "doz0.25"), ("Boş kareye 3 kat ağırlık", "neg3")]
nt = [den(n3[f"neg3_s{s}"]) for s in S3]
sl("Ek deney: bedeli azaltma", "Boş karelerdeki hatayı azaltan ayar test’te doğrulanmadı", iki(
    "<h2>Validation: ayar seçimi (üç seed ortalaması)</h2>" + tab(["Ayar", "Drone (67)", "Boş (62)", "Denge"], [[a] + [vir(ort([iy[f"{k}_s{s}"][j] for s in S3]), 1) for j in (0, 2)] + [vir(ort([den(iy[f"{k}_s{s}"]) for s in S3]))] for a, k in dz], (4,)),
    "<h2>Test: seçilen ayar, denge</h2>" + tab(["", "Şimdiki", "3 kat ağırlık"], [[f"Seed {s}", vir(float(lo[s]["denge"])), vir(nt[s])] for s in S3]) + '<p class="kc" style="margin-top:20px">Ölçüt, üç seed’in üçünde de daha iyi olmasıydı. Yalnız birinde daha iyi çıktı.</p>', "1fr 460px"),
   "LoRA ilk haliyle bırakıldı. Validation’daki 0,017’lik üstünlük test’e taşınmadı.")

yo = [("Tek vektör, katman 10", "yon10", S3), ("Tek vektör, katman 20", "yon20", S3), ("Kendi doğru düşünceleriyle LoRA", "dusunce", S3), ("Kontrast artırma (CLAHE)", "clahe", None), ("Kontrast germe", "auto", None)]
yd = lambda k, ss: [yy[f"val_{k}_s{s}"] for s in ss] if ss else [yy[f"val_{k}"]]
sl("Sonuç 6: tek vektör", "2.048 sayılık tek bir vektör LoRA’ya çok yaklaşıyor", iki(
    "<h2>Validation: beş aday</h2>" + tab(["Yöntem", "Drone (67)", "Boş (62)", "Denge"], [[a] + [vir(ort([q[j] for q in yd(k, ss)]), 1) for j in (0, 2)] + [vir(ort([den(q) for q in yd(k, ss)]))] for a, k, ss in yo], (0,)) +
    '<p class="kc" style="margin-top:16px">Vektör, 10. katmanın çıkışında bütün tokenlara ekleniyor; modelin ağırlıkları değişmiyor.</p>',
    "<h2>Test: seçilen aday</h2>" + tab(["", "Orijinal", "Vektör", "LoRA"], [["Drone (91)", 40, "84 / 84 / 84", "83 / 86 / 85"], ["Boş (87)", 83, " / ".join(str(q[2]) for q in vt), "76 / 75 / 76"], ["Denge", "0,697", f"{vir(min(map(den, vt)))}–{vir(max(map(den, vt)))}", "0,893–0,904"], ["Eğitilen sayı", "0", "2.048", "2,2 milyon"]]) +
    '<p class="kc" style="margin-top:16px">Üç seed’de de 44 drone’lu kare düzeldi, bozulan yok (p &lt; 10⁻¹²). Denge LoRA’nın biraz altında.</p>', "1fr 560px"),
   "Termaldeki hatanın büyük kısmı, modelin içinde tek bir yöndeki kayma gibi davranıyor.")

tr, ya = [vk[f"ters_s{s}"] for s in S3], [vk[f"yarim_s{s}"] for s in S3]
ar = lambda q: f"{q[0]:.0f}"
sl("Sonuç 6: kontrol", "Etki yöne özgü: aynı uzunlukta 19 rastgele vektör ona yetişmiyor", iki(nokta([
    ("Öğrenilen vektör", [den(q) for q in vv], MAVI, "ort. " + vir(ort([den(q) for q in vv]))), ("Yarı gücü", [den(q) for q in ya], GRI, "ort. " + vir(ort([den(q) for q in ya]))),
    ("19 rastgele vektör", [den(q) for q in rast], GRI, "ort. " + vir(ort([den(q) for q in rast]))), ("Ters yönü", [den(q) for q in tr], TUR, "ort. " + vir(ort([den(q) for q in tr])))],
    820, .5, .95, (.5, .6, .7, .8, .9), f"validation denge doğruluğu; kesikli çizgi: orijinal model, {vir(den(bv))}", 200, 98, dikey=den(bv)),
   f'<p>Önceden konan ölçüt: öğrenilen vektörün ortalaması 19 rastgele vektörün hepsini geçmeli. Geçti (sıra p = 0,05).</p><p>Ters yön eklenince bulunan drone {bv[0]}’dan {min(q[0] for q in tr)}–{max(q[0] for q in tr)}’e düşüyor (67’de).</p><p class="kc">En iyi rastgele vektör {vir(max(map(den, rast)))}; öğrenilen üç vektörden en zayıfının ({vir(min(map(den, vv)))}) biraz üstünde. Kıyas vektörün seçildiği validation’da yapıldı.</p>'),
   "Aynı yön ileri itilince drone bulunuyor, geri itilince kayboluyor.")

Q2 = {"b": (40, 83, "0,697"), "lora": (A("pos_dogru", lo), A("neg_dogru", lo), f"{vir(min(dg(lo)))}–{vir(max(dg(lo)))}"), "vek": ("84", "72–73", f"{vir(min(map(den, vt)))}–{vir(max(map(den, vt)))}")}
sat, nk = [], []
nk += [("Qwen3-VL-2B, orijinal", [40], TUR, "40"), ("LoRA", [int(r["pos_dogru"]) for r in lo], MAVI, Q2["lora"][0]), ("tek vektör", [84, 84, 84], MAVI, "84")]
for m, ad in (("qwen4b", "Qwen3-VL-4B"), ("internvl", "InternVL3.5-2B")):
    nk += [(f"{ad}, orijinal", [int(dm[m, "base"]["pos_dogru"])], TUR, dm[m, "base"]["pos_dogru"])]
    nk += [(a, [int(r["pos_dogru"]) for r in DM(m, y)], MAVI, ara(DM(m, y), "pos_dogru")) for a, y in (("LoRA", "lora"), ("tek vektör", "vek"))]
sl("Sonuç 7: başka görsel dil modelleri", "Hata da düzeltme de tek modele özgü değil", iki(nokta(nk, 820, 0, 91, (0, 20, 40, 60, 80), "bulunan drone, test (91’de); her nokta bir eğitim", 250, 47),
   '<p>Aynı test kareleri, aynı soru, aynı eğitim. Yeni modeller için hiçbir ayar seçilmedi.</p><p><b>Qwen3-VL-4B:</b> aynı ailenin iki kat büyüğü. Tek başına daha iyi değil, 20 drone buluyor.</p><p><b>InternVL3.5-2B:</b> görsel kodlayıcısı ve eğitimi farklı. Kazanç var ama daha küçük.</p><p class="kc">InternVL’in dil kısmı da Qwen3’ten geliyor; tamamen bağımsız bir model değil.</p>'),
   "Üç model de termalde “yok”a kayıyor, küçük ek hepsinde daha çok drone buldurtuyor.")

for m, ad in (("qwen4b", "Qwen3-VL-4B"), ("internvl", "InternVL3.5-2B")):
    o = dm[m, "base"]
    sat.append([f"{ad}, orijinal", o["pos_dogru"], o["neg_dogru"], vir(float(o["denge"])), "", "", o["pos_karar_yok"]])
    for a, y in (("LoRA", "lora"), ("tek vektör", "vek")):
        q = DM(m, y)
        sat.append([f"{ad}, {a}", " / ".join(r["pos_dogru"] for r in q), " / ".join(r["neg_dogru"] for r in q), dara(q),
                    " · ".join(f'{r["pos_duzelen"]}/{r["pos_bozulan"]}' for r in q), " · ".join(f'{r["pos_cekim_iyi"]}/{r["pos_cekim_kotu"]}' for r in q), " / ".join(r["pos_karar_yok"] for r in q)])
sl("Sonuç 7: ayrıntı", "Önceden yazılan iki ölçüt iki modelde de sağlandı", tab(
    ["178 test karesi, üç seed", "Drone (91)", "Boş (87)", "Denge", "Düzelen/bozulan", "Çekim: iyi/kötü", "Karar yok (drone)"], sat, (1, 2, 4, 5)) +
   '<ul style="margin-top:22px"><li style="font-size:20px"><b>Aynı hata var mı?</b> Drone’ların %70’inden azı bulunmalı, boş karelerin en az %85’i doğru olmalı: ikisinde de öyle.</li><li style="font-size:20px"><b>Düzeltme taşınıyor mu?</b> Üç seed’in üçünde de drone’lu karelerde p &lt; 0,05 ve denge daha yüksek olmalı: LoRA ve vektörde de öyle (en zayıfı p = 0,013).</li></ul><p class="kc" style="margin-top:12px">Seed’ler arası fark 2B’dekinden büyük. Karar yazılmayan karelerin hepsinde model 512 token sınırına takıldı. Düşünmeden sorulunca LoRA’lı modellerin dengesi daha yüksek: 4B’de 0,841–0,967, InternVL’de 0,879–0,934.</p>',
   "Bu iki modelde boş karelerde anlamlı bir kayıp görülmedi. InternVL’de kazanç sınırlı kalıyor.")

sl("Örnek", "Aynı test karesinde gerekçe de değişiyor", """<div class="iki" style="grid-template-columns:1fr 1fr"><div><h2>Orijinal model: “yok”</h2><q>“…a faint, blurry white shape in the center. A drone… would typically have a distinct shape… The shape doesn't match what a drone would look like.”</q></div>
<div><h2>LoRA 8–14: “var”</h2><q>“…a small, compact object that can be seen as a bright spot against a dark background… which matches what a drone might look like…”</q></div></div>
<p style="margin-top:44px">İki model de aynı lekeyi tarif ediyor. Orijinal model bulanıklığı drone’a karşı kanıt sayıyor; LoRA’lı model küçük ve parlak olmasını drone’a uygun buluyor.</p><p class="kc" style="margin-top:14px">Eğitimde yalnız son karara bakıldı, düşünce metni öğretilmedi. Bu tek bir örnektir.</p>""",
   "Müdahale yalnız son kelimeyi değil, ona giden düşünceyi de değiştiriyor.")

sl("Bütün yöntemler", "Ana model Qwen3-VL-2B: test sonuçlarının özeti", tab(["178 test karesi", "Bulunan drone (91)", "Boş karede “yok” (87)", "Denge"], [
    ["Orijinal model, düşünerek", 40, 83, "0,697"], ["LoRA 17–23, düşünerek", A("pos_dogru", ge), A("neg_dogru", ge), f"{vir(min(dg(ge)))}–{vir(max(dg(ge)))}"],
    ["Yalnız eşik ayarı, düşünerek", 67, 78, "0,816"], ["Tek vektör, düşünerek", 84, f"{min(q[2] for q in vt)}–{max(q[2] for q in vt)}", f"{vir(min(map(den, vt)))}–{vir(max(map(den, vt)))}"],
    ["LoRA 8–14, düşünerek", A("pos_dogru", lo), A("neg_dogru", lo), f"{vir(min(dg(lo)))}–{vir(max(dg(lo)))}"], ["Yalnız eşik ayarı, düşünmeden", 80, 82, "0,911"],
    ["LoRA 8–14, düşünmeden", "79–82", "84–87", "0,928–0,934"], ["Qwen’in görsel kodlayıcısı + sınıflandırıcı", 87, 84, "0,961"]], (4,)),
   "Bu basit soruda düşünmek kazanç getirmiyor. LoRA’nın katkısı, düşünen modelin kararını onarmak.")

sl("Tartışma", "Sınırlar ve sıradaki adımlar", iki("""<h2>Sınırlar</h2><ul><li>Tek veri seti; test 91 video ama yalnız 10 çekim.</li><li>Üç modelin dil kısmı da Qwen3 tabanlı. Mekanizma ölçümleri yalnız 2B’de yapıldı.</li><li>Görev kırpılmış karede “var / yok” sorusu; tam karede arama değil.</li><li>Test kareleri LoRA için daha önce küçük ölçekte de ölçüldü.</li><li>Yalnız drone bulmak için küçük bir görsel model daha ucuz ve daha doğru. Buradaki amaç, düşünen modelin neden yanıldığını anlamak.</li></ul>
<h2 style="margin-top:26px">Birinci sunuma göre düzeltilenler</h2><ul><li>Hedef 17–23 değil, daha erken katmanlar.</li><li>Görüntüden kopma renklide de var; hatayı tek başına açıklamıyor.</li></ul>""",
   "<h2>Sıradaki adımlar</h2><ul><li>Başka bir termal veri setinde, yeniden eğitmeden sınama</li><li>Kuş ve uçak gibi drone’a benzeyen nesneler</li><li>Düşünmenin gerekli olduğu daha zor sorular</li><li>Dil kısmı Qwen’den gelmeyen bir model</li></ul>", "1fr 440px"))

sl("Sonuç", "Göz görüyor, cevap kaybediyor, küçük bir ek geri kazandırıyor", f"""<ol style="padding-left:28px;max-width:1160px"><li style="font-size:26px;margin-bottom:20px">Termal görüntüde drone bilgisi modele giriyor (görsel kodlayıcı 0,96) ama düşünerek yazılan cevaba tam taşınmıyor (0,70).</li>
<li style="font-size:26px;margin-bottom:20px">Görsel bilgi 10–16. katmanlarda aktarılıyor. Bu bölgeye konan LoRA, bulunan drone sayısını 40’tan 83–86’ya çıkarıyor.</li><li style="font-size:26px;margin-bottom:20px">Kazancın büyük kısmı tek bir yöne sığıyor: 2.048 sayılık vektör 84 drone buluyor, rastgele vektörler ortalamasına yetişmiyor.</li>
<li style="font-size:26px;margin-bottom:20px">Aynı hata ve düzeltme Qwen3-VL-4B ve InternVL3.5-2B’de de görülüyor; InternVL’de kazanç daha küçük.</li>
<li style="font-size:26px">Ana modelde bedel, boş karelerde 7–8 fazladan hata. Bunu azaltma denemesi test’te doğrulanmadı.</li></ol><p class="kc" style="margin-top:44px">Bütün kararlar, betikler ve önceden yazılan planlar: github.com/cinarel21/termal-vlm</p>""")

KAY = "Bai vd. (2025). Qwen3-VL Technical Report. arXiv:2511.21631|Wang vd. (2025). InternVL3.5: Advancing Open-Source Multimodal Models in Versatility, Reasoning, and Efficiency. arXiv:2508.18265|Jiang vd. (2021). Anti-UAV: A Large Multi-Modal Benchmark for UAV Tracking. arXiv:2101.08466|Hu vd. (2022). LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685|Neo vd. (2025). Towards Interpreting Visual Information Processing in Vision-Language Models. ICLR 2025. arXiv:2410.07149|Liu vd. (2025). More Thinking, Less Seeing? NeurIPS 2025. arXiv:2505.21523|Shrivastava vd. (2026). ThermEval. KDD 2026. doi:10.1145/3770855.3817469|Zelikman vd. (2022). STaR: Bootstrapping Reasoning With Reasoning. NeurIPS 2022. arXiv:2203.14465|Radford vd. (2021). CLIP. ICML 2021. arXiv:2103.00020|Oquab vd. (2023). DINOv2. arXiv:2304.07193|He vd. (2016). Deep Residual Learning for Image Recognition. CVPR 2016. arXiv:1512.03385|Martin, Peng ve Mahoney (2021). WeightWatcher. Nature Communications. arXiv:2002.06716"
sl("Kaynaklar", "Kaynakça", '<ol style="padding-left:28px">' + "".join(f'<li style="font-size:19px;margin-bottom:6px">{k}</li>' for k in KAY.split("|")) + "</ol>")

h = f'<!doctype html><html lang="tr"><meta charset="utf-8"><title>Termal VLM: ikinci sunum</title><style>{CSS}</style><body>'
for i, (u, b, ic, y) in enumerate(L, 1):
    h += "<section>" + (f'<div class="bol">{u}</div><h1>{b}</h1><div class="ic">{ic}</div>' if b else ic) + (f'<div class="yor">{y}</div>' if y else "")
    h += (f'<div class="alt"><span>Elif Beyza Çınar · Termal VLM</span><span>{i} / {len(L)}</span></div>' if i > 1 else "") + "</section>"
(D / "sunum2.html").write_text(h, encoding="utf-8", newline="\n")
tar = next(p for p in (Path("C:/Program Files/Google/Chrome/Application/chrome.exe"), Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"), Path("/usr/bin/chromium")) if p.exists())
cik = Path(sys.argv[1] if len(sys.argv) > 1 else "Sunum_2.pdf").resolve()
subprocess.run([str(tar), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000", f"--print-to-pdf={cik}", (D / "sunum2.html").as_uri()], check=True, capture_output=True, timeout=55)
print(len(L), "slayt ->", cik)
