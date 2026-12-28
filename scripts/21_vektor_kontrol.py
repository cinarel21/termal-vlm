"""Tek vektörün kontrolleri: aynı büyüklükte rastgele yönler, ters yön, yarım güç (GPU gerekmez).

  python scripts/21_vektor_kontrol.py --in docs/veri/yeni_yontemler --out runs/vektorler
"""
import argparse
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--in", dest="src", default="docs/veri/yeni_yontemler")
ap.add_argument("--out", required=True)
ap.add_argument("--n-random", type=int, default=19)
args = ap.parse_args()
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
Z = [np.load(Path(args.src) / f"yon10_s{s}.npz") for s in range(3)]
V, layer = [z["v"] for z in Z], int(Z[0]["layer"])
boy = float(np.mean([np.linalg.norm(v) for v in V]))


def kaydet(ad, v):
    np.savez(out / f"{ad}.npz", v=v.astype(np.float32), layer=layer)


for s, v in enumerate(V):
    kaydet(f"ters_s{s}", -v)
    kaydet(f"yarim_s{s}", 0.5 * v)
for i in range(args.n_random):
    r = np.random.default_rng(1000 + i).standard_normal(V[0].shape)
    kaydet(f"rast_{i:02d}", r / np.linalg.norm(r) * boy)
print(f"katman {layer}, ortalama uzunluk {boy:.3f}, {len(list(out.glob('*.npz')))} vektör")
