"""Düşünme açıkken LoRA'nın tam testi: önceden yazılan plana göre kıyas (GPU gerekmez).

Karar = modelin kendi yazdığı karar; yazılmayan karar yanlış sayılır. Eşik kontrolünde eşik
düzenlemesiz modelin val çıktısından seçilir, test'e uygulanır.

python scripts/16_lora_tam_test.py --runs <runs> --out docs/veri/lora_tam_test --fig docs/figures/10_lora_tam_test.png
"""
import argparse
import csv
import json
import random
from collections import defaultdict
from math import comb
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True, help="altında dusun_*/thinking.json olan klasör")
ap.add_argument("--out", required=True)
ap.add_argument("--fig", default="")
ap.add_argument("--boot", type=int, default=5000)
args = ap.parse_args()
R = Path(args.runs)


def sign_p(a, b):
    n = a + b
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)


def recording(crop_id):  # test_20190925_111757_1_1_ir_... -> 20190925_111757
    return "_".join(crop_id.split("_")[1:3])


def load(name):
    recs = {r["crop_id"]: r for r in json.loads((R / name / "thinking.json").read_text(encoding="utf-8"))["base"]}
    for r in csv.DictReader(open(R / name / "per_image.csv", encoding="utf-8")):
        recs[r["crop_id"]]["delta0"] = float(r["delta"])
    return recs


def bal(ok, recs):
    g = {l: [ok[c] for c, r in recs.items() if r["label"] == l] for l in (0, 1)}
    return (sum(g[0]) / len(g[0]) + sum(g[1]) / len(g[1])) / 2


def by_thr(recs, key, t):
    return {c: int((r[key] > t) == bool(r["label"])) for c, r in recs.items()}


def pick_thr(recs, key):  # 12_esik_kiyas.py ile aynı kural: 0 ve sıralı Δ'ların orta noktaları
    v = sorted({r[key] for r in recs.values()})
    return max([0.0] + [(a + b) / 2 for a, b in zip(v, v[1:])], key=lambda t: bal(by_thr(recs, key, t), recs))


def own(recs):
    return {c: int(r["self_decision"] == r["label"]) for c, r in recs.items()}


def boot(a, b, recs):  # denge doğruluğu farkı (a - b), çekimler yeniden örneklenir
    groups = defaultdict(list)
    for c in recs:
        groups[recording(c)].append(c)
    keys, rng, d = sorted(groups), random.Random(0), []
    while len(d) < args.boot:
        cs = [c for k in rng.choices(keys, k=len(keys)) for c in groups[k]]
        n = [sum(recs[c]["label"] == l for c in cs) for l in (0, 1)]
        if min(n):
            d.append(sum((a[c] - b[c]) / n[recs[c]["label"]] for c in cs) / 2)
    d.sort()
    return d[int(0.025 * len(d))], d[int(0.975 * len(d))]


base, val = load("dusun_base"), load("dusun_base_val")
jobs = {"base": base} | {p.name[6:]: load(p.name) for p in sorted(R.glob("dusun_lora_*")) if p.is_dir()}
assert all(set(j) == set(base) for j in jobs.values()), "kırpmalar aynı değil"
b_ok = own(base)
rows = []


def add(name, ok, recs=None):
    row = {"kosul": name, "denge": round(bal(ok, base), 4)}
    for tag, l in (("pos", 1), ("neg", 0)):
        g = [c for c in base if base[c]["label"] == l]
        up, dn = sum(ok[c] > b_ok[c] for c in g), sum(ok[c] < b_ok[c] for c in g)
        diff = defaultdict(int)
        for c in g:
            diff[recording(c)] += ok[c] - b_ok[c]
        cu, cd = sum(v > 0 for v in diff.values()), sum(v < 0 for v in diff.values())
        row |= {f"{tag}_dogru": sum(ok[c] for c in g), f"{tag}_n": len(g), f"{tag}_duzelen": up, f"{tag}_bozulan": dn,
                f"{tag}_p": f"{sign_p(up, dn):.2g}", f"{tag}_cekim": f"{cu}/{cd}/{len(diff)}", f"{tag}_cekim_p": f"{sign_p(cu, cd):.2g}"}
    if recs:
        row |= {"karar_yok": sum(r["self_decision"] is None for r in recs.values()),
                "ort_token": round(sum(r["reason_len"] for r in recs.values()) / len(recs), 1),
                "zorla_pos": sum(r["delta_think"] > 0 for r in recs.values() if r["label"] == 1),
                "zorla_neg": sum(r["delta_think"] <= 0 for r in recs.values() if r["label"] == 0),
                "dusunmesiz_denge": round(bal({c: int((r["delta0"] > 0) == bool(r["label"])) for c, r in recs.items()}, base), 4)}
    rows.append(row)


for name, recs in jobs.items():
    add(name, own(recs), recs)
thr = {}
for tag, key in (("esik_dusunmeli", "delta_think"), ("esik_dusunmesiz", "delta0")):
    t = pick_thr(val, key)
    thr[tag] = by_thr(base, key, t)
    add(f"{tag} (t={t:.2f})", thr[tag])
for r in rows:
    print({k: v for k, v in r.items()})
print("\nLoRA - kıyas: denge doğruluğu farkı, çekim düzeyinde bootstrap %95")
cmp = []
for name, recs in jobs.items():
    if name != "base":
        refs = {"base": b_ok} | thr
        if "8_14" in name:
            refs["17-23 aynı tohum"] = own(jobs[name.replace("8_14", "17_23")])
        for ref, ok in refs.items():
            a = own(recs)
            lo, hi = boot(a, ok, base)
            cmp.append({"lora": name, "kiyas": ref, "fark": round(bal(a, base) - bal(ok, base), 4), "alt": round(lo, 4), "ust": round(hi, 4)})
            print(cmp[-1])

out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
keys = list(dict.fromkeys(k for r in rows for k in r))
raw = [{"kosul": n, "crop_id": c, "label": r["label"], "karar": r["self_decision"], "token": r["reason_len"],
        "delta_dusunmeli": r["delta_think"], "delta_dusunmesiz": r["delta0"]}
       for n, recs in (jobs | {"base_val": val}).items() for c, r in recs.items()]
for fn, rs, ks in (("ozet.csv", rows, keys), ("fark.csv", cmp, cmp[0].keys()), ("kararlar.csv", raw, raw[0].keys())):
    with open(out / fn, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ks, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(rs)

if args.fig:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    BG, INK, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e1e0d9"
    plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK})
    groups = [("Düzenlemesiz, düşünerek", ["base"], "#898781"), ("LoRA 17–23, düşünerek", ["lora_17_23"], "#898781"),
              ("LoRA 8–14, düşünerek", ["lora_8_14"], "#2a78d6"), ("Yalnız eşik ayarı, düşünmeden", ["esik_dusunmesiz"], "#898781")]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6), facecolor=BG, sharey=True)
    for ax, tag, title in zip(axes, ("pos", "neg"), ("Drone var: doğru bulunan", "Drone yok: doğru \"yok\" denen")):
        for i, (_, (pre,), col) in enumerate(groups):
            rs = [r for r in rows if r["kosul"].startswith(pre)]
            xs = [100 * r[f"{tag}_dogru"] / r[f"{tag}_n"] for r in rs]
            ax.plot(xs, [i + (j - (len(xs) - 1) / 2) * 0.17 for j in range(len(xs))], "o", ms=9, color=col, mec=BG, mew=1.2)
            c = [r[f"{tag}_dogru"] for r in rs]
            txt = f"{c[0]}" if len(c) == 1 else f"{min(c)}–{max(c)}"
            ax.text(min(xs) - 4, i, f"{txt}/{rs[0][f'{tag}_n']}", ha="right", va="center")
        ax.set_xlim(0, 104)
        ax.set_ylim(3.6, -0.6)
        ax.set_yticks(range(4), [g[0] for g in groups])
        ax.set_xlabel("%")
        ax.set_title(title, loc="left", fontsize=11)
        ax.set_facecolor(BG)
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.text(0.01, 0.01, "Test: 178 termal kırpma, 10 çekim. LoRA satırlarında her nokta bir eğitim tohumu.", color=MUTED, fontsize=9)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(args.fig, dpi=160, facecolor=BG)
