"""Yalnız görsel modeller aynı kırpmalarda ne yapıyor? (dil modeli yok, düşünme yok)

Soru: termaldeki hata görmede mi, dil/düşünme kısmında mı? LoRA ile aynı train kırpmaları
kullanılır, C (düzenlileştirme) val'de seçilir, test'e bir kez uygulanır. Karar eşiği sabit (skor > 0).

  parlaklik   piksel ortalaması/sapması/en parlak değer + lojistik (görev ne kadar kolay kontrolü)
  dinov2      donuk DINOv2 + lojistik
  clip        donuk CLIP görsel kodlayıcısı + lojistik
  clip_sifir  CLIP sıfır atış: "drone var" ve "drone yok" cümlelerine benzerlik farkı
  qwen_goz    Qwen3-VL'in kendi görsel kodlayıcısının çıktısı (dil modeline girmeden önce) + lojistik
  resnet18    ImageNet ResNet-18, uçtan uca ince ayar (3 tohum)

Her model ir ve rgb'de ayrı eğitilir, ikisinde de sınanır (rgb'de eğit -> termalde sına dahil).

python scripts/17_gorsel_model.py --ir crops/manifest_ir.csv --rgb crops/manifest_rgb.csv --out runs/gorsel
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

ap = argparse.ArgumentParser()
ap.add_argument("--ir", required=True)
ap.add_argument("--rgb", default="")
ap.add_argument("--models", default="parlaklik,dinov2,clip,clip_sifir,qwen_goz,resnet18")
ap.add_argument("--train-per-video", type=int, default=2)
ap.add_argument("--epochs", type=int, default=10)
ap.add_argument("--seeds", default="0,1,2")
ap.add_argument("--device", default="cuda")
ap.add_argument("--qwen", default="Qwen/Qwen3-VL-2B-Thinking")
ap.add_argument("--out", required=True)
args = ap.parse_args()

import torch  # noqa: E402
from tvlm.data_antiuav import read_manifest  # noqa: E402

dev = args.device
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
MODS = {m: p for m, p in (("ir", args.ir), ("rgb", args.rgb)) if p}
PROMPTS = {"ir": ("a thermal infrared image of a drone", "a thermal infrared image of an empty background"),
           "rgb": ("a photo of a drone", "a photo of an empty background")}


def subset(path, split, per_video):
    seen, keep = {}, []
    for r in read_manifest(Path(path)):
        k = (r["video"], r["label"])
        if r["split"] == split and seen.get(k, 0) < per_video:
            seen[k] = seen.get(k, 0) + 1
            keep.append(r)
    return keep


ROWS = {(m, s): subset(p, s, args.train_per_video if s == "train" else 1)
        for m, p in MODS.items() for s in ("train", "val", "test")}
Y = {k: np.array([int(r["label"]) for r in v]) for k, v in ROWS.items()}
print({k: len(v) for k, v in ROWS.items()}, flush=True)


def img(r, side=224):
    return Image.open(r["path"]).convert("RGB").resize((side, side), Image.BICUBIC)


def bal(y, s):
    return ((s[y == 1] > 0).mean() + (s[y == 0] <= 0).mean()) / 2


raw, summary = [], []


def report(model, train_mod, seed, scores):
    """scores: {(modalite, split): skor}"""
    from sklearn.metrics import roc_auc_score
    for (m, sp), s in scores.items():
        y = Y[(m, sp)]
        summary.append({"model": model, "egitim": train_mod, "tohum": seed, "sinama": m, "bolme": sp,
                        "drone_dogru": int((s[y == 1] > 0).sum()), "drone_n": int((y == 1).sum()),
                        "yok_dogru": int((s[y == 0] <= 0).sum()), "yok_n": int((y == 0).sum()),
                        "denge": round(float(bal(y, s)), 4), "auroc": round(float(roc_auc_score(y, s)), 4)})
        raw.extend({"model": model, "egitim": train_mod, "tohum": seed, "sinama": m, "bolme": sp,
                    "crop_id": r["crop_id"], "label": r["label"], "skor": f"{v:.4f}"} for r, v in zip(ROWS[(m, sp)], s))
        if sp == "test":
            print(summary[-1], flush=True)
    for name, rs in (("ozet.csv", summary), ("skorlar.csv", raw)):
        with open(out / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, rs[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(rs)


def linear(name, feats):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    for tm in MODS:
        best = None
        for c in (1e-4, 1e-3, 1e-2, 1e-1, 1.0):
            clf = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=5000))
            clf.fit(feats[(tm, "train")], Y[(tm, "train")])
            b = bal(Y[(tm, "val")], clf.decision_function(feats[(tm, "val")]))
            if best is None or b > best[0]:
                best = (b, c, clf)
        print(f"{name} eğitim={tm} C={best[1]} val denge={best[0]:.3f}", flush=True)
        report(name, tm, 0, {(m, sp): best[2].decision_function(feats[(m, sp)]) for m in MODS for sp in ("val", "test")})


def extract(fn):
    with torch.no_grad():
        return {k: np.stack([fn(r) for r in v]) for k, v in ROWS.items()}


def pooled(tok):  # görüntü parçaları: ortalama + en büyük (küçük nesne ortalamada kaybolmasın)
    return torch.cat([tok.mean(0), tok.max(0).values]).float().cpu().numpy()


def run_parlaklik():
    def f(r):
        a = np.asarray(img(r), dtype=float).mean(2)
        return np.array([a.mean(), a.std(), a.max(), a.min(), np.percentile(a, 99), np.percentile(a, 1)])
    linear("parlaklik", extract(f))


def run_dinov2():
    from transformers import AutoImageProcessor, AutoModel
    p, m = AutoImageProcessor.from_pretrained("facebook/dinov2-base"), AutoModel.from_pretrained("facebook/dinov2-base").to(dev).eval()
    linear("dinov2", extract(lambda r: pooled(m(**p(images=img(r), return_tensors="pt").to(dev)).last_hidden_state[0, 1:])))


def run_clip():
    from transformers import CLIPModel, CLIPProcessor
    n = "openai/clip-vit-base-patch16"
    p, m = CLIPProcessor.from_pretrained(n), CLIPModel.from_pretrained(n).to(dev).eval()

    def vis(r):
        return m.vision_model(pixel_values=p(images=img(r), return_tensors="pt")["pixel_values"].to(dev))
    if "clip" in names:
        linear("clip", extract(lambda r: pooled(vis(r).last_hidden_state[0, 1:])))
    if "clip_sifir" in names:
        with torch.no_grad():
            txt = {}
            for mod in MODS:
                t = p(text=list(PROMPTS[mod]), return_tensors="pt", padding=True).to(dev)
                e = m.text_projection(m.text_model(**t).pooler_output)
                txt[mod] = e / e.norm(dim=-1, keepdim=True)

            def f(r, mod):
                e = m.visual_projection(vis(r).pooler_output)[0]
                s = txt[mod] @ (e / e.norm())
                return float(100 * (s[0] - s[1]))
            report("clip_sifir", "-", 0, {(mod, sp): np.array([f(r, mod) for r in ROWS[(mod, sp)]])
                                          for mod in MODS for sp in ("val", "test")})


def run_qwen_goz():
    from tvlm import vlm as V
    vlm = V.load_vlm(args.qwen, dtype=torch.float16 if dev == "cuda" else torch.float32, device=dev, attn_implementation="sdpa")
    visual = next(mod for n, mod in vlm.model.named_modules() if n.endswith("visual"))
    box = {}
    h = visual.merger.register_forward_hook(lambda _m, _i, o: box.__setitem__("x", o))

    def f(r):
        inp = V.build_inputs(vlm, V.prepare_image(r["path"]), "x")
        visual(inp["pixel_values"].to(next(visual.parameters()).dtype), grid_thw=inp["image_grid_thw"])
        return pooled(box["x"])
    linear("qwen_goz", extract(f))
    h.remove()


def run_resnet18():
    import torchvision
    w = torchvision.models.ResNet18_Weights.IMAGENET1K_V1
    tf = w.transforms()
    X = {k: torch.stack([tf(img(r, 256)) for r in v]) for k, v in ROWS.items()}
    for seed in map(int, args.seeds.split(",")):
        for tm in MODS:
            torch.manual_seed(seed)
            net = torchvision.models.resnet18(weights=w)
            net.fc = torch.nn.Linear(net.fc.in_features, 1)
            net.to(dev)
            opt = torch.optim.AdamW(net.parameters(), lr=1e-4, weight_decay=1e-2)
            x, y = X[(tm, "train")], torch.tensor(Y[(tm, "train")], dtype=torch.float32)

            def score(k):
                net.eval()
                with torch.no_grad():
                    return torch.cat([net(b.to(dev))[:, 0].cpu() for b in X[k].split(64)]).numpy()
            best = (-1.0, None)
            for _ in range(args.epochs):
                net.train()
                for idx in torch.randperm(len(x)).split(32):
                    if len(idx) < 2:
                        continue
                    b = x[idx]
                    if torch.rand(1) < 0.5:
                        b = b.flip(-1)
                    loss = torch.nn.functional.binary_cross_entropy_with_logits(net(b.to(dev))[:, 0], y[idx].to(dev))
                    opt.zero_grad()
                    loss.backward()
                    opt.step()
                v = bal(Y[(tm, "val")], score((tm, "val")))
                if v > best[0]:  # en iyi devir val'de seçilir
                    best = (v, {k: t.detach().clone() for k, t in net.state_dict().items()})
            net.load_state_dict(best[1])
            report("resnet18", tm, seed, {(m, sp): score((m, sp)) for m in MODS for sp in ("val", "test")})


names = args.models.split(",")
for n, fn in (("parlaklik", run_parlaklik), ("dinov2", run_dinov2), ("clip", run_clip),
              ("qwen_goz", run_qwen_goz), ("resnet18", run_resnet18)):
    if n in names or (n == "clip" and "clip_sifir" in names):
        fn()
json.dump({"n": {f"{m}_{s}": len(v) for (m, s), v in ROWS.items()}, "models": names, "prompts": PROMPTS},
          open(out / "bilgi.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("BİTTİ", flush=True)
