"""Adayları val'de karşılaştırır ve önceden yazılan kurala göre birini seçer.

Kural: tohumların ortalama denge doğruluğu en yüksek aday; eşitlikte yanlış alarmı az olan.
Karar modelin kendi yazdığı DECISION satırıdır; yazılmayan karar yanlış sayılır.

  python scripts/20_aday_sec.py --runs runs --adaylar "dusunce=val_dusunce_s0,val_dusunce_s1;clahe=val_clahe" \
      --out runs/secim.json
"""
import argparse
import json
from pathlib import Path

import numpy as np


def olc(path: Path) -> dict:
    t = json.load(open(path / "thinking.json", encoding="utf-8"))["base"]
    y = np.array([r["label"] for r in t])
    d = np.array([-1 if r["self_decision"] is None else r["self_decision"] for r in t])
    tp, tn = int(((y == 1) & (d == 1)).sum()), int(((y == 0) & (d == 0)).sum())
    n1, n0 = int((y == 1).sum()), int((y == 0).sum())
    return {"drone": tp, "n_drone": n1, "bos": tn, "n_bos": n0, "denge": (tp / n1 + tn / n0) / 2,
            "yanlis_alarm": int(((y == 0) & (d == 1)).sum()), "karar_yok": int((d == -1).sum()),
            "token": float(np.mean([r["reason_len"] for r in t]))}


def sec(tablo: dict) -> str:
    def anahtar(k):
        v = tablo[k]
        return (round(np.mean([x["denge"] for x in v]), 9), -np.mean([x["yanlis_alarm"] for x in v]))
    return max(tablo, key=anahtar)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--adaylar", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    tablo, eksik = {}, []
    for s in a.adaylar.split(";"):
        ad, kl = s.split("=")
        yollar = [Path(a.runs) / k for k in kl.split(",")]
        yok = [str(p) for p in yollar if not (p / "thinking.json").exists()]
        eksik += yok
        if not yok:  # eksik tohumu olan aday seçime girmez
            tablo[ad] = [olc(p) for p in yollar]
    for ad, v in tablo.items():
        print(f"{ad:14s} denge={np.mean([x['denge'] for x in v]):.3f}  " + "  ".join(
            f"{x['drone']}/{x['n_drone']}+{x['bos']}/{x['n_bos']} (alarm {x['yanlis_alarm']}, {x['token']:.0f} tok)" for x in v))
    secilen = sec(tablo)
    json.dump({"secilen": secilen, "tablo": tablo, "eksik": eksik}, open(a.out, "w", encoding="utf-8"), indent=1)
    print("SEÇİLEN:", secilen, "| eksik:", eksik)
