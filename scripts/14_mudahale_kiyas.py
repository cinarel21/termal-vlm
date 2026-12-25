"""Müdahale koşullarını aynı kırpmalarda müdahalesiz modelle karşılaştırır (GPU gerekmez).

Her koşul için: drone'lu/drone'suz doğru sayısı, düzelen/bozulan ve iki yönlü işaret testi.
Aynı çekimin videoları bağımsız olmadığından test çekim (kayıt zamanı) düzeyinde de yapılır.
Karar yazılmadan biten çıktılar yanlış sayılır.

python scripts/14_mudahale_kiyas.py --runs /kaggle/working/runs --out docs/veri/dogru_katman
"""
import argparse
import csv
import json
from collections import defaultdict
from math import comb
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True, help="altında <iş>/<kırpma>.json olan klasör")
ap.add_argument("--out", required=True)
args = ap.parse_args()


def sign_p(a, b):
    n = a + b
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)


def recording(crop_id):  # val_20190925_101846_1_4_ir_... -> 20190925_101846
    return "_".join(crop_id.split("_")[1:3])


out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
raw, table = [], []
for job in sorted(p for p in Path(args.runs).iterdir() if p.is_dir()):
    recs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(job.glob("*.json")) if f.name != "summary.json"]
    if not recs:
        continue
    for c in recs[0]["conds"]:
        def ok(r, k):
            return r["conds"][k]["decision"] == r["label"]
        row = {"is": job.name, "kosul": c}
        for name, g in (("pos", [r for r in recs if r["label"] == 1]),
                        ("neg", [r for r in recs if r["label"] == 0]), ("hepsi", recs)):
            up = sum(ok(r, c) and not ok(r, "base") for r in g)
            dn = sum(ok(r, "base") and not ok(r, c) for r in g)
            diff = defaultdict(int)
            for r in g:
                diff[recording(r["crop_id"])] += ok(r, c) - ok(r, "base")
            cu, cd = sum(v > 0 for v in diff.values()), sum(v < 0 for v in diff.values())
            row |= {f"{name}_dogru": sum(ok(r, c) for r in g), f"{name}_n": len(g), f"{name}_duzelen": up,
                    f"{name}_bozulan": dn, f"{name}_p": round(sign_p(up, dn), 4),
                    f"{name}_cekim_iyi": cu, f"{name}_cekim_kotu": cd, f"{name}_cekim_p": round(sign_p(cu, cd), 4)}
        row["karar_yok"] = sum(r["conds"][c]["decision"] is None for r in recs)
        row["ort_token"] = round(sum(r["conds"][c]["tokens"] for r in recs) / len(recs), 1)
        table.append(row)
        raw += [{"is": job.name, "kosul": c, "crop_id": r["crop_id"], "label": r["label"], "boyut": r["size_bin"],
                 "karar": r["conds"][c]["decision"], "token": r["conds"][c]["tokens"]} for r in recs]
for name, rows in (("kararlar.csv", raw), ("ozet.csv", table)):
    with open(out / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
for r in table:
    print(f"{r['is']:<14}{r['kosul']:<11} drone'lu {r['pos_dogru']}/{r['pos_n']} (+{r['pos_duzelen']}/-{r['pos_bozulan']}, "
          f"p={r['pos_p']:.3f}, çekim p={r['pos_cekim_p']:.3f})  drone'suz {r['neg_dogru']}/{r['neg_n']}  "
          f"hepsi p={r['hepsi_p']:.3f}, çekim p={r['hepsi_cekim_p']:.3f}  karar yok {r['karar_yok']}  token {r['ort_token']}")
