"""Rastgele yönlerin dağılımı ve termal→RGB'nin bu dağılımdaki sırası (GPU gerekmez).

python scripts/15_rastgele_dagilim.py --data docs/veri/test_t2r docs/veri/rastgele_yon \
    --fig docs/figures/09_rastgele_yonler.png
"""
import argparse
import csv
from pathlib import Path
from statistics import mean, median

ap = argparse.ArgumentParser()
ap.add_argument("--data", nargs="+", required=True, help="14_mudahale_kiyas.py çıktı klasörleri")
ap.add_argument("--fig", default="")
args = ap.parse_args()

rows = [r for d in args.data for r in csv.DictReader(open(Path(d) / "ozet.csv", encoding="utf-8"))]
n = int(rows[0]["pos_n"])
base = next(int(r["pos_dogru"]) for r in rows if r["kosul"] == "base")
t2r = next(int(r["pos_dogru"]) for r in rows if r["kosul"].startswith("t2r"))
rand = sorted(int(r["pos_dogru"]) for r in rows if r["kosul"].startswith("rand"))
ge = sum(x >= t2r for x in rand)
print(f"rastgele yön: {len(rand)}  aralık {rand[0]}-{rand[-1]}  ortalama {mean(rand):.1f}  ortanca {median(rand)}")
print(f"müdahalesiz {base}/{n}, termal→RGB {t2r}/{n}; en az onun kadar iyi rastgele yön: {ge}; "
      f"sıra p = ({ge}+1)/({len(rand)}+1) = {(ge + 1) / (len(rand) + 1):.2f}")

if args.fig:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    BG, INK, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e1e0d9"
    plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED})
    fig, ax = plt.subplots(figsize=(8.5, 4.3), facecolor=BG)
    x = range(1, len(rand) + 1)
    ax.axhline(base, color=MUTED, lw=1.2, ls="--", zorder=1)
    ax.axhline(t2r, color="#2a78d6", lw=2, zorder=1)
    ax.plot(x, rand, "o", ms=8, color="#898781", mec=BG, mew=1.5, zorder=2)
    ax.text(0.5, t2r + 1, f"termal→RGB: {t2r}", color=INK)
    ax.text(0.5, base + 1, f"müdahalesiz: {base}", color=INK)
    ax.set_xlim(0.3, len(rand) + 0.7)
    ax.set_ylim(0, n)
    ax.set_xticks([])
    ax.set_xlabel(f"{len(rand)} rastgele yön, küçükten büyüğe (her nokta bir yön)")
    ax.set_ylabel(f"bulunan drone ({n} termal kırpmada)")
    ax.set_title("Aynı büyüklükte rastgele itmeler kararı çok oynatıyor", loc="left", color=INK, fontsize=12)
    ax.set_facecolor(BG)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    fig.savefig(args.fig, dpi=160, facecolor=BG)
