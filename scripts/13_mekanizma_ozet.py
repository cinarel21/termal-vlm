"""Mekanizma koşusunun (03, 04, 06) ham kayıtlarını küçük CSV'lere indirger ve özet şekli çizer.

python scripts/13_mekanizma_ozet.py --runs /kaggle/working/runs --data docs/veri/mekanizma
python scripts/13_mekanizma_ozet.py --data docs/veri/mekanizma --fig docs/figures/08_mekanizma.png
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--runs", default="", help="ham json klasörü; verilirse CSV'ler yeniden üretilir")
ap.add_argument("--data", required=True)
ap.add_argument("--fig", default="")
args = ap.parse_args()
data = Path(args.data)
data.mkdir(parents=True, exist_ok=True)
BUDGETS = ["0", "32", "64", "128", "256", "512"]


def load(name):
    return [json.load(open(p, encoding="utf-8")) for p in sorted((Path(args.runs) / name).glob("*.json"))
            if p.name != "summary.json"]


def dump(name, header, rows):
    with open(data / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def read(name):
    with open(data / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


if args.runs:
    rows = []
    for mod in ("ir", "rgb"):
        for r in load(f"{mod}_free_val"):
            a = r["attention"].get("image") or []
            ok = len(a) >= 64
            rows.append([mod, r["crop_id"], r["label"], r["size_bin"], r["reasoning_len"],
                         *[r["sweep_logit_diff"][b] for b in BUDGETS],
                         f"{np.mean(a[:32]):.4f}" if ok else "", f"{np.mean(a[-32:]):.4f}" if ok else ""])
    dump("butce.csv", ["modality", "crop_id", "label", "size_bin", "reasoning_len",
                       *[f"delta_{b}" for b in BUDGETS], "att_first32", "att_last32"], rows)
    rows = []
    for mod in ("ir", "rgb"):
        for r in load(f"{mod}_patch"):
            for layer, d in r["layers"].items():
                for where, v in d.items():
                    if v:
                        rows.append([mod, r["crop_id"], layer, where, v["clean"], v["corrupt"], v["patched"]])
    dump("yamalama.csv", ["modality", "crop_id", "layer", "where", "clean", "corrupt", "patched"], rows)
    rows = [[r["crop_id"], r["label"], c, v["decision"], v["tokens"]]
            for r in load("ir_intervene") for c, v in r["conds"].items()]
    dump("mudahale.csv", ["crop_id", "label", "condition", "decision", "tokens"], rows)


def recovery(rows, mod, where):
    """Ortalamaların oranı: (yamalı - bozuk) / (temiz - bozuk). Tek tek oranların ortalaması,
    temiz ile bozuk farkı küçük örneklerde patladığı için kullanılmaz."""
    out = {}
    for layer in sorted({int(r["layer"]) for r in rows}):
        v = np.array([[float(r[k]) for k in ("clean", "corrupt", "patched")] for r in rows
                      if r["modality"] == mod and r["where"] == where and int(r["layer"]) == layer])
        c, x, p = v.mean(0)
        out[layer] = (p - x) / (c - x)
    return out


patch, bud = read("yamalama.csv"), read("butce.csv")
tpr = {m: [np.mean([float(r[f"delta_{b}"]) > 0 for r in bud if r["modality"] == m and r["label"] == "1"])
           for b in BUDGETS] for m in ("ir", "rgb")}
for m in ("ir", "rgb"):
    print(m, "TPR", [round(float(x), 2) for x in tpr[m]])
    for w in ("all_image", "drone_region"):
        print("  ", w, {k: round(float(v), 2) for k, v in recovery(patch, m, w).items()})

if args.fig:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, MUTED, GRID, BG = "#0b0b0b", "#52514e", "#e1e0d9", "#fcfcfb"
    COL = {"ir": "#2a78d6", "rgb": "#eb6834"}
    NAME = {"ir": "Termal", "rgb": "Renkli (RGB)"}
    plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED})
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.3), facecolor=BG)
    for m in ("ir", "rgb"):
        a.plot(range(6), [100 * x for x in tpr[m]], color=COL[m], lw=2, marker="o", ms=7, label=NAME[m])
        a.annotate(f"%{100 * tpr[m][-1]:.0f}", (5, 100 * tpr[m][-1]), xytext=(9, -4),
                   textcoords="offset points", color=INK)
        rec = recovery(patch, m, "all_image")
        b.plot(list(rec), [100 * x for x in rec.values()], color=COL[m], lw=2, marker="o", ms=6, label=NAME[m])
    a.set_xticks(range(6), BUDGETS)
    a.set_xlim(-0.2, 5.6)
    a.set(xlabel="Karardan önce düşünülen token", ylabel="Doğru bulunan drone (%)")
    b.set(xlabel="Yamalanan katman", ylabel="Geri gelen YES−NO farkı (%)")
    b.set_xticks(range(0, 28, 4))
    a.set_title("Düşünmek renkli görüntüde işe yarıyor,\ntermalde çok az", loc="left", fontsize=11)
    b.set_title("Görüntü tokenlarının karara etkisi\n10–16. katmanlar arasında bitiyor", loc="left", fontsize=11)
    for ax in (a, b):
        ax.set_ylim(-3, 103)
        ax.set_facecolor(BG)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.legend(frameon=False, loc="upper left" if ax is a else "upper right")
    fig.tight_layout(w_pad=3)
    fig.savefig(args.fig, dpi=160, facecolor=BG)
