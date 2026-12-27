"""Yalnız görsel modeller ile düşünen VLM'in aynı 178 termal test kırpmasında kıyası (GPU gerekmez).

python scripts/18_gorsel_kiyas.py --gorsel docs/veri/gorsel_model --vlm docs/veri/lora_tam_test \
    --fig docs/figures/11_gorsel_model.png
"""
import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--gorsel", required=True)
ap.add_argument("--vlm", required=True)
ap.add_argument("--fig", default="")
ap.add_argument("--boot", type=int, default=5000)
args = ap.parse_args()


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


label, ok = {}, defaultdict(dict)
for r in read(Path(args.vlm) / "kararlar.csv"):
    if r["kosul"] != "base_val":
        label[r["crop_id"]] = int(r["label"])
        ok[r["kosul"]][r["crop_id"]] = int(r["karar"] == r["label"])
for r in read(Path(args.gorsel) / "skorlar.csv"):
    if r["sinama"] == "ir" and r["bolme"] == "test" and r["egitim"] in ("ir", "-"):
        ok[f"{r['model']}_s{r['tohum']}"][r["crop_id"]] = int((float(r["skor"]) > 0) == (r["label"] == "1"))
assert all(set(v) == set(label) for v in ok.values()), "kırpmalar aynı değil"
rec = defaultdict(list)
for c in label:
    rec["_".join(c.split("_")[1:3])].append(c)


def bal(o, cs=None):
    cs = list(label) if cs is None else cs
    g = {k: [o[c] for c in cs if label[c] == k] for k in (0, 1)}
    return sum(g[0]) / len(g[0]) / 2 + sum(g[1]) / len(g[1]) / 2 if g[0] and g[1] else None


def ci(a, b):  # çekimler yeniden örneklenir
    rng, d, keys = random.Random(0), [], sorted(rec)
    while len(d) < args.boot:
        cs = [c for k in rng.choices(keys, k=len(keys)) for c in rec[k]]
        x = bal(a, cs)
        if x is not None:
            d.append(x - bal(b, cs))
    d.sort()
    return d[int(0.025 * len(d))], d[int(0.975 * len(d))]


for k, v in ok.items():
    print(f"{k:<16} denge {bal(v):.3f}  drone'lu {sum(v[c] for c in v if label[c])}/{sum(label.values())}  "
          f"drone'suz {sum(v[c] for c in v if not label[c])}/{len(label) - sum(label.values())}")
for k in ["base"] + sorted(x for x in ok if x.startswith("lora_8_14")):
    lo, hi = ci(ok["qwen_goz_s0"], ok[k])
    print(f"Qwen'in gözü - {k}: {bal(ok['qwen_goz_s0']) - bal(ok[k]):+.3f} [{lo:+.3f}, {hi:+.3f}]")

if args.fig:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    BG, INK, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e1e0d9"
    plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK})
    rows = [("Qwen, düşünerek", "base"), ("Qwen + LoRA 8–14, düşünerek", "lora_8_14"), ("Qwen'in gözü + sınıflandırıcı", "qwen_goz"),
            ("CLIP + sınıflandırıcı", "clip_s0"), ("ResNet-18", "resnet18"), ("DINOv2 + sınıflandırıcı", "dinov2"), ("CLIP, eğitimsiz", "clip_sifir"),
            ("Yalnız parlaklık", "parlaklik")]
    fig, ax = plt.subplots(figsize=(8.5, 4.3), facecolor=BG)
    for i, (_, pre) in enumerate(rows):
        xs = [100 * bal(v) for k, v in ok.items() if k.startswith(pre)]
        ys = [i + (j - (len(xs) - 1) / 2) * 0.18 for j in range(len(xs))]
        ax.plot(xs, ys, "o", ms=9, color="#2a78d6" if i < 3 else "#898781", mec=BG, mew=1.2)
        lo, hi = round(min(xs)), round(max(xs))
        ax.text(max(xs) + 1.5, i, f"{lo}" if lo == hi else f"{lo}–{hi}", va="center")
    ax.axvline(50, color=MUTED, lw=1.2, ls="--")
    ax.text(50.7, len(rows) - 0.45, "yazı tura", color=MUTED, fontsize=9, va="center")
    ax.set_xlim(45, 103)
    ax.set_ylim(len(rows) - 0.2, -0.6)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_xlabel("denge doğruluğu, % (178 termal test kırpması)")
    ax.set_title("Göz drone'u ayırıyor, düşünen modelin cevabı geride kalıyor", loc="left", fontsize=12)
    ax.set_facecolor(BG)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.text(0.01, 0.01, "Mavi: Qwen3-VL. LoRA ve ResNet satırlarında her nokta bir eğitim tohumu.", color=MUTED, fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(args.fig, dpi=160, facecolor=BG)
