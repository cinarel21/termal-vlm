"""Makaleyi docs/veri altındaki ölçümlerden üretir (HTML -> Chrome/Edge -> PDF).

  python makale/makale.py Makale.pdf
Metin: metin.html. {{ad}} yerleri buradan doldurulur; tablolar ve şekiller ham veriden hesaplanır.
"""
import csv
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

D = Path(__file__).resolve().parent
V = D.parent / "docs" / "veri"
F = D / "sekil"
F.mkdir(exist_ok=True)
MAVI, TUR, GRI, INK, SOL, IZ = "#2a78d6", "#d9561f", "#8f9399", "#14181f", "#5a606b", "#dfe2e7"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": SOL,
                     "axes.labelcolor": INK, "xtick.color": SOL, "ytick.color": SOL, "axes.linewidth": .6, "svg.fonttype": "path", "svg.hashsalt": "tvlm",
                     "figure.constrained_layout.use": True, "figure.constrained_layout.h_pad": .02, "figure.constrained_layout.w_pad": .02, "axes.grid": True, "grid.color": IZ, "grid.linewidth": .6, "axes.axisbelow": True})
cs = lambda p: list(csv.DictReader(open(V / p, encoding="utf-8")))
ort = lambda v: sum(v) / len(v)
vir = lambda x, n=3: f"{float(x):.{n}f}".replace(".", ",")
S3 = (0, 1, 2)


def say(rows):  # kosul -> [drone'lu doğru, n, drone'suz doğru, n]
    g = defaultdict(lambda: [0] * 4)
    for r in rows:
        i = 0 if r["label"] == "1" else 2
        g[r["kosul"]][i] += r["karar"] == r["label"]
        g[r["kosul"]][i + 1] += 1
    return g


den = lambda g: (g[0] / g[1] + g[2] / g[3]) / 2
tam_r = cs("lora_tam_test/kararlar.csv")
tam, yy, vk = say(tam_r), say(cs("yeni_yontemler/kararlar.csv")), say(cs("vektor_kontrol/kararlar.csv"))
iy, n3 = say(cs("lora_iyilestirme/kararlar_val.csv")), say(cs("lora_iyilestirme/kararlar_test_neg3.csv"))
oz = {r["kosul"].split(" ")[0]: r for r in cs("lora_tam_test/ozet.csv")}
dm = {(r["model"], r["kosul"]): r for r in cs("diger_modeller/ozet.csv")}
lo, ge = [tam[f"lora_8_14_s{s}"] for s in S3], [tam[f"lora_17_23_s{s}"] for s in S3]
vt, vv = [yy[f"test_yon10_s{s}"] for s in S3], [yy[f"val_yon10_s{s}"] for s in S3]
rast = [vk[f"rast_{i:02d}"] for i in range(19)]
b, bv = tam["base"], tam["base_val"]
# metinde yazılı ana sayılar ham veriyle tutmazsa üretim durur
assert b == [40, 91, 83, 87] and [x[0] for x in lo] == [83, 86, 85] and [x[2] for x in lo] == [76, 75, 76]
assert [x[0] for x in vt] == [84] * 3 and [x[2] for x in vt] == [72, 73, 73] and [x[0] for x in ge] == [47, 53, 53]
assert [int(dm["qwen4b", k]["pos_dogru"]) for k in ("base", "lora_s0", "lora_s1", "lora_s2", "vek_s0", "vek_s1", "vek_s2")] == [20, 48, 77, 81, 71, 63, 60]
assert [int(dm["internvl", k]["pos_dogru"]) for k in ("base", "lora_s0", "lora_s1", "lora_s2", "vek_s0", "vek_s1", "vek_s2")] == [36, 56, 47, 65, 55, 59, 55]
assert min(ort([den(x) for x in vv]) - den(r) for r in rast) > 0
pay = (ort([den(x) for x in vt]) - den(b)) / (ort([den(x) for x in lo]) - den(b))
print(f"vektör kazancı / LoRA kazancı = {pay:.3f}")
q = [r for r in tam_r if r["kosul"] == "base"]
bos = {l: sum(r["label"] == l and r["karar"] == "" for r in q) for l in "10"}
var0 = sum(r["label"] == "0" and r["karar"] == "1" for r in q)
print("düzenlemesiz: karar yok", bos, "yanlış var", var0)


# ------------------------------------------------------------------ şekiller
def kaydet(f, ad):
    f.savefig(F / f"{ad}.svg", metadata={"Date": None})
    plt.close(f)


im = Image.open(D.parent / "docs/figures/03_kirpmalar.png").convert("RGB")
tuval = Image.new("RGB", (3 * 308 + 24, 2 * 308 + 12), "white")
for j, y in enumerate((43, 1164)):
    for i, x in enumerate((15, 384, 754)):
        tuval.paste(im.crop((x, y, x + 308, y + 308)), (i * 320, j * 320))
tuval.save(F / "kirpma.png")

B = [r for r in cs("mekanizma/butce.csv") if r["label"] == "1"]
BUT = (0, 32, 64, 128, 256, 512)
but = {m: [100 * ort([float(r[f"delta_{x}"]) > 0 for r in B if r["modality"] == m]) for x in BUT] for m in ("ir", "rgb")}
f, a = plt.subplots(figsize=(3.35, 2.05))
for m, ad, c in (("rgb", "Renkli", MAVI), ("ir", "Termal", TUR)):
    a.plot(range(6), but[m], "-o", color=c, lw=1.6, ms=4)
    a.annotate(f"{ad} %{but[m][-1]:.0f}", (5, but[m][-1]), xytext=(6, -2), textcoords="offset points", color=INK, weight="bold")
a.set(xticks=range(6), xticklabels=BUT, ylim=(0, 100), xlabel="düşünme bütçesi (token)", ylabel="bulunan drone (%)", xlim=(-.2, 5.15))
kaydet(f, "butce")

f, a = plt.subplots(figsize=(3.35, 2.05))
for m, ad, c, yer in (("rgb", "Renkli", MAVI, (6.6, 42)), ("ir", "Termal", TUR, (12.6, 62))):
    Y = [r for r in cs("mekanizma/yamalama.csv") if r["modality"] == m and r["where"] == "all_image"]
    kat, g = sorted({int(r["layer"]) for r in Y}), []
    for k in kat:
        t = [r for r in Y if int(r["layer"]) == k]
        o = lambda s: ort([float(r[s]) for r in t])
        g.append(100 * (o("patched") - o("corrupt")) / (o("clean") - o("corrupt")))
    a.plot(kat, g, "-o", color=c, lw=1.6, ms=4)
    a.text(*yer, ad, weight="bold", color=INK)
    print("yamalama", m, dict(zip(kat, [round(x) for x in g])))
a.set(ylim=(-4, 104), xlabel="yamalanan dil modeli katmanı", ylabel="geri gelen karar farkı (%)")
kaydet(f, "yamalama")


def noktalar(ad, satir, x0, x1, et, w, h, dikey=None, tik=None):
    f, a = plt.subplots(figsize=(w, h))
    n = len(satir)
    for i, (_, vs, c, yz) in enumerate(satir):
        gor = defaultdict(int)
        for v in sorted(vs):  # üst üste gelen koşular dikeyde ayrılır
            k = round((v - x0) / (x1 - x0) * 60)
            j = gor[k]
            gor[k] += 1
            a.plot(v, n - 1 - i + (0 if j == 0 else ((j + 1) // 2) * .17 * (1 if j % 2 else -1)), "o", color=c, ms=4.6, mec="white", mew=.6)
        a.text(1.02, n - 1 - i, yz, transform=a.get_yaxis_transform(), va="center", color=INK)
    if dikey is not None:
        a.axvline(dikey, color=SOL, lw=.9, ls=(0, (4, 3)))
    a.set(yticks=range(n), yticklabels=[s[0] for s in satir][::-1], ylim=(-.6, n - .4), xlim=(x0, x1), xlabel=et)
    if tik:
        a.set_xticks(tik)
    a.xaxis.set_major_formatter(lambda v, _: f"{v:g}".replace(".", ","))
    a.tick_params(axis="y", length=0, labelcolor=INK)
    a.grid(axis="y", visible=False)
    a.spines["left"].set_visible(False)
    kaydet(f, ad)


kt = [(ad, [den(iy[f"{k}_s{s}"]) for s in ss]) for ad, k, ss in (("0–6", "katman_0_6", (0, 1)), ("8–14", "doz1.0", S3), ("12–18", "katman_12_18", (0, 1)), ("17–23", "katman_17_23", (0, 1)), ("21–27", "katman_21_27", (0, 1)))]
noktalar("katman", [(a_, v, MAVI if a_ == "8–14" else GRI, vir(ort(v))) for a_, v in kt], .7, .95, "doğrulama denge doğruluğu", 2.2, 2.3, den(bv))
ya, tr = [vk[f"yarim_s{s}"] for s in S3], [vk[f"ters_s{s}"] for s in S3]
noktalar("vektor", [(a_, [den(x) for x in v], c, vir(ort([den(x) for x in v]))) for a_, v, c in (("Öğrenilen", vv, MAVI), ("Yarı güç", ya, GRI), ("19 rastgele", rast, GRI), ("Ters yön", tr, TUR))],
         .5, .95, "doğrulama denge doğruluğu", 2.2, 2.3, den(bv), [.5, .6, .7, .8, .9])
P = lambda m, y: [int(dm[m, f"{y}_s{s}"]["pos_dogru"]) for s in S3]
ar = lambda v: f"{min(v)}–{max(v)}" if min(v) != max(v) else str(v[0])
sat = []
for ad, o, l, v in (("Qwen3-VL-2B", 40, [x[0] for x in lo], [x[0] for x in vt]), ("Qwen3-VL-4B", 20, P("qwen4b", "lora"), P("qwen4b", "vek")), ("InternVL3.5-2B", 36, P("internvl", "lora"), P("internvl", "vek"))):
    sat += [(f"{ad}, özgün", [o], TUR, str(o)), ("LoRA", l, MAVI, ar(l)), ("tek vektör", v, MAVI, ar(v))]
noktalar("modeller", sat, 0, 91, "bulunan drone (91’de)", 2.5, 2.3, None, [0, 20, 40, 60, 80])


# ------------------------------------------------------------------ tablolar
def tab(bas, satir, vurgu=()):
    h = "<table><tr>" + "".join(f"<th{'' if i == 0 else ' class=s'}>{x}</th>" for i, x in enumerate(bas)) + "</tr>"
    for j, r in enumerate(satir):
        h += f"<tr{' class=v' if j in vurgu else ''}>" + "".join(f"<td{'' if i == 0 else ' class=s'}>{x}</td>" for i, x in enumerate(r)) + "</tr>"
    return h + "</table>"


ucl = lambda v: " / ".join(map(str, v))
dn = lambda g: ucl([vir(den(x)) for x in g])
z = lambda rs, k: " · ".join(f'{r["pos_duzelen"]}/{r["pos_bozulan"]}' for r in rs)
gm = {}
for r in cs("gorsel_model/ozet.csv"):
    if r["sinama"] == "ir" and r["bolme"] == "test" and r["egitim"] == "ir":
        gm.setdefault(r["model"], []).append(r)
g1 = lambda k: [ar([int(r["drone_dogru"]) for r in gm[k]]), ar([int(r["yok_dogru"]) for r in gm[k]]), (lambda v: vir(v[0]) if len(v) == 1 else f"{vir(min(v))}–{vir(max(v))}")([float(r["denge"]) for r in gm[k]])]
yv = lambda k, ss: [yy[f"val_{k}_s{s}"] for s in ss] if ss else [yy[f"val_{k}"]]


def satir_m(ad, m):
    o = dm[m, "base"]
    R = lambda y: [dm[m, f"{y}_s{s}"] for s in S3]
    out = [[f"{ad}, özgün", o["pos_dogru"], o["neg_dogru"], vir(o["denge"]), "", "", o["pos_karar_yok"]]]
    for a_, y in (("LoRA", "lora"), ("tek vektör", "vek")):
        r = R(y)
        out.append([f"{ad}, {a_}", ucl([x["pos_dogru"] for x in r]), ucl([x["neg_dogru"] for x in r]), ucl([vir(x["denge"]) for x in r]), z(r, 0),
                    " · ".join(f'{x["pos_cekim_iyi"]}/{x["pos_cekim_kotu"]}' for x in r), ucl([x["pos_karar_yok"] for x in r])])
    return out


T = {
    "T_ANA": tab(["Koşul (178 test kırpması)", "Bulunan drone (91)", "Boşta doğru “yok” (87)", "Denge doğruluğu", "Düzelen / bozulan", "Ort. token"], [
        ["Özgün model, düşünerek", b[0], b[2], vir(den(b)), "", vir(oz["base"]["ort_token"], 0)],
        ["LoRA 17–23, düşünerek", ucl([x[0] for x in ge]), ucl([x[2] for x in ge]), dn(ge), " · ".join(f'{oz[f"lora_17_23_s{s}"]["pos_duzelen"]}/{oz[f"lora_17_23_s{s}"]["pos_bozulan"]}' for s in S3), ucl([vir(oz[f"lora_17_23_s{s}"]["ort_token"], 0) for s in S3])],
        ["LoRA 8–14, düşünerek", ucl([x[0] for x in lo]), ucl([x[2] for x in lo]), dn(lo), " · ".join(f'{oz[f"lora_8_14_s{s}"]["pos_duzelen"]}/{oz[f"lora_8_14_s{s}"]["pos_bozulan"]}' for s in S3), ucl([vir(oz[f"lora_8_14_s{s}"]["ort_token"], 0) for s in S3])],
        ["Tek vektör (katman 10), düşünerek", ucl([x[0] for x in vt]), ucl([x[2] for x in vt]), dn(vt), "44/0 · 44/0 · 44/0", ""],
        ["Yalnız eşik ayarı, düşünerek", 67, 78, "0,816", "", ""], ["Yalnız eşik ayarı, düşünmeden", 80, 82, "0,911", "", "0"],
        ["LoRA 8–14, düşünmeden", "79–82", "84–87", "0,928–0,934", "", "0"]], (2, 3)),
    "T_GOZ": tab(["Model", "Drone (91)", "Boş (87)", "Denge"], [["Qwen3-VL-2B, düşünerek", b[0], b[2], vir(den(b))], ["Yalnız parlaklık"] + g1("parlaklik"), ["DINOv2"] + g1("dinov2"), ["ResNet-18 (3 tohum)"] + g1("resnet18"), ["CLIP"] + g1("clip"), ["Qwen3-VL’in görsel kodlayıcısı"] + g1("qwen_goz")], (5,)),
    "T_ADAY": tab(["Yöntem", "Drone (67)", "Boş (62)", "Denge"], [["Özgün model", bv[0], bv[2], vir(den(bv))]] + [[a_, vir(ort([x[0] for x in yv(k, ss)]), 1), vir(ort([x[2] for x in yv(k, ss)]), 1), vir(ort([den(x) for x in yv(k, ss)]))] for a_, k, ss in (("Tek vektör, katman 10", "yon10", S3), ("Tek vektör, katman 20", "yon20", S3), ("Kendi doğru düşünceleri", "dusunce", S3), ("Kontrast, CLAHE", "clahe", None), ("Kontrast, germe", "auto", None))], (1,)),
    "T_MODEL": tab(["Koşul (178 test kırpması)", "Drone (91)", "Boş (87)", "Denge doğruluğu", "Düzelen / bozulan", "Çekim: iyi / kötü", "Karar yok (drone’lu)"], satir_m("Qwen3-VL-4B", "qwen4b") + satir_m("InternVL3.5-2B", "internvl"), (1, 2, 4, 5)),
    "NEG3": dn([n3[f"neg3_s{s}"] for s in S3]), "BOS1": str(bos["1"]), "BOS0": str(bos["0"]), "VAR0": str(var0), "YOK1": str(91 - 40 - bos["1"]),
    "RMIN": vir(min(map(den, rast))), "RMAX": vir(max(map(den, rast))), "RORT": vir(ort(list(map(den, rast)))), "VORT": vir(ort(list(map(den, vv)))), "VMIN": vir(min(map(den, vv))), "PAY": f"{100*pay:.0f}",
}
m = (D / "metin.html").read_text(encoding="utf-8")
# atıflar: [@anahtar,anahtar] -> [n, n]; kaynak listesi ilk geçiş sırasıyla
kay = json.loads((D / "kaynaklar.json").read_text(encoding="utf-8"))
sira = []


def at(e):
    for k in e.group(1).split(","):
        if k not in sira:
            sira.append(k)
    return "[" + ", ".join(str(n) for n in sorted(sira.index(k) + 1 for k in e.group(1).split(","))) + "]"


m = re.sub(r"\[@([\w,]+)\]", at, m)
assert set(sira) == set(kay), set(kay) ^ set(sira)
T["KAYNAK"] = "<ol class=kay>" + "".join(f"<li>{kay[k]}</li>" for k in sira) + "</ol>"
for k, v in T.items():
    assert "{{" + k + "}}" in m, k
    m = m.replace("{{" + k + "}}", v)
assert "{{" not in m
(D / "makale.html").write_text(m, encoding="utf-8", newline="\n")
tar = next(p for p in (Path("C:/Program Files/Google/Chrome/Application/chrome.exe"), Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"), Path("/usr/bin/chromium")) if p.exists())
cik = Path(sys.argv[1] if len(sys.argv) > 1 else "Makale.pdf").resolve()
subprocess.run([str(tar), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000", f"--print-to-pdf={cik}", (D / "makale.html").as_uri()], check=True, capture_output=True, timeout=55)
print("->", cik)
