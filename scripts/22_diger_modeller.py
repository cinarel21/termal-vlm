"""Başka görsel dil modellerinin test koşularını özetler (plan E).

  python scripts/22_diger_modeller.py <koşu kökü>   # <kök>/kaggle_out_{internvl,qwen4b}/runs
  python scripts/22_diger_modeller.py               # özeti docs/veri/diger_modeller/kararlar.csv'den yeniden hesaplar
"""
import csv
import json
import re
import sys
from collections import defaultdict
from math import comb
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "docs" / "veri" / "diger_modeller"
KOS = ["base"] + [f"{m}_s{i}" for m in ("lora", "vek") for i in range(3)]


def isaret_p(a, b):  # iki yönlü işaret testi
    return min(1, 2 * sum(comb(a + b, i) for i in range(min(a, b) + 1)) / 2 ** (a + b)) if a + b else 1.0


def topla(kok):
    V.mkdir(parents=True, exist_ok=True)
    rows = []
    for m in ("internvl", "qwen4b"):
        for k in KOS:
            d = Path(kok) / f"kaggle_out_{m}" / "runs" / f"test_{k}"
            dl = {r["crop_id"]: r["delta"] for r in csv.DictReader(open(d / "per_image.csv", encoding="utf-8"))}
            for x in next(iter(json.load(open(d / "thinking.json", encoding="utf-8")).values())):
                y = x["self_decision"]
                rows.append(dict(model=m, kosul=k, crop_id=x["crop_id"], label=x["label"], karar="" if y is None else y,
                                 token=x["reason_len"], delta_dusunmesiz=dl[x["crop_id"]]))
    with open(V / "kararlar.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)


def ozetle():
    g = defaultdict(dict)
    for r in csv.DictReader(open(V / "kararlar.csv", encoding="utf-8")):
        g[r["model"], r["kosul"]][r["crop_id"]] = r
    out = []
    for (m, k), q in g.items():
        b = g[m, "base"]
        assert set(q) == set(b) and len(q) == 178
        o = dict(model=m, kosul=k)
        for ad, l in (("pos", "1"), ("neg", "0")):
            I = [c for c in q if q[c]["label"] == l]
            f = {c: (q[c]["karar"] == l) - (b[c]["karar"] == l) for c in I}
            cek = defaultdict(int)  # çekim = kayıt zamanı
            for c in I:
                cek[re.match(r"test_(\d+_\d+)", c).group(1)] += f[c]
            assert len(cek) == 10
            a, z = sum(v > 0 for v in f.values()), sum(v < 0 for v in f.values())
            ca, cz = sum(v > 0 for v in cek.values()), sum(v < 0 for v in cek.values())
            o.update({f"{ad}_n": len(I), f"{ad}_dogru": sum(q[c]["karar"] == l for c in I), f"{ad}_karar_yok": sum(q[c]["karar"] == "" for c in I),
                      f"{ad}_duzelen": a, f"{ad}_bozulan": z, f"{ad}_p": f"{isaret_p(a, z):.3g}",
                      f"{ad}_cekim_iyi": ca, f"{ad}_cekim_kotu": cz, f"{ad}_cekim_p": f"{isaret_p(ca, cz):.3g}",
                      f"{ad}_dusunmesiz": sum((float(q[c]["delta_dusunmesiz"]) > 0) == (l == "1") for c in I)})
        o["denge"] = round((o["pos_dogru"] / o["pos_n"] + o["neg_dogru"] / o["neg_n"]) / 2, 4)
        o["denge_dusunmesiz"] = round((o["pos_dusunmesiz"] / o["pos_n"] + o["neg_dusunmesiz"] / o["neg_n"]) / 2, 4)
        o["ort_token"] = round(sum(int(x["token"]) for x in q.values()) / len(q), 1)
        out.append(o)
    with open(V / "ozet.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, out[0])
        w.writeheader()
        w.writerows(out)
    for m in ("internvl", "qwen4b"):
        R = {o["kosul"]: o for o in out if o["model"] == m}
        b = R["base"]
        print(f"\n{m}: aynı yönde hata = {b['pos_dogru'] / b['pos_n'] < .70 and b['neg_dogru'] / b['neg_n'] >= .85}")
        for y in ("lora", "vek"):
            print(f"  {y} taşınıyor =", all(float(R[f"{y}_s{i}"]["pos_p"]) < .05 and R[f"{y}_s{i}"]["pos_duzelen"] > R[f"{y}_s{i}"]["pos_bozulan"]
                                              and R[f"{y}_s{i}"]["denge"] > b["denge"] for i in range(3)))
        for o in R.values():
            print("  " + "  ".join(f"{a}={o[a]}" for a in ("kosul", "pos_dogru", "neg_dogru", "denge", "pos_karar_yok", "neg_karar_yok", "pos_duzelen", "pos_bozulan", "pos_p", "pos_cekim_iyi", "pos_cekim_kotu", "pos_cekim_p", "neg_p", "pos_dusunmesiz", "neg_dusunmesiz", "denge_dusunmesiz", "ort_token")))


if len(sys.argv) > 1:
    topla(sys.argv[1])
ozetle()
