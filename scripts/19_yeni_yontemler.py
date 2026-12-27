"""LoRA 8–14'e (karar kaybı) alternatif iki eğitim yöntemi. Ölçüm: 10_agirlik_duzenleme.py.

vektor : Bütün ağırlıklar donuk; tek bir katmanın çıkışına eklenen tek bir vektör öğrenilir
         (2.048 sayı; LoRA 2,2 milyon). Hata tek yönlü bir kayma mı, onu sınar.
         Kayıp, 11_lora_hedefli.py ile aynı: düşünmeden karar konumunda NO/YES çapraz entropisi.
topla  : Düzenlemesiz model train kırpmalarında örneklemeyle birkaç kez düşünür; doğru karara
         kendi ulaştığı ve bitirdiği düşünceler saklanır.
dusunce: LoRA 8–14, yalnız bu doğru düşüncelerin metniyle (düşünce + karar) eğitilir.
         Müdahale karar tokenına değil düşünme sürecinin kendisine yapılır (STaR benzeri).
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=["vektor", "topla", "dusunce"])
ap.add_argument("--model", default="Qwen/Qwen3-VL-2B-Thinking")
ap.add_argument("--manifest", required=True)
ap.add_argument("--layers", default="8-14", help="dusunce: LoRA katmanları; vektor: tek katman")
ap.add_argument("--per-video", type=int, default=2)
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--part", default="0/1", help="topla: i/n, işi GPU'lara bölmek için")
ap.add_argument("--samples", type=int, default=4)
ap.add_argument("--budget", type=int, default=512)
ap.add_argument("--traces", default="", help="dusunce: virgüllü jsonl dosyaları")
ap.add_argument("--max-per-crop", type=int, default=2)
ap.add_argument("--rank", type=int, default=8)
ap.add_argument("--steps", type=int, default=300)
ap.add_argument("--lr", type=float, default=0.0, help="0: vektor 3e-3, dusunce 1e-4")
ap.add_argument("--dtype", choices=["bf16", "fp16", "fp32"], default="fp16")
ap.add_argument("--device", default="cuda")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--out", required=True)
args = ap.parse_args()

import torch  # noqa: E402
from tvlm import vlm as V  # noqa: E402
from tvlm import weights as WT  # noqa: E402
from tvlm.data_antiuav import read_manifest  # noqa: E402
from tvlm.steer import parse_decision  # noqa: E402

torch.manual_seed(args.seed)
random.seed(args.seed)
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
rows, seen = [], {}
for r in read_manifest(Path(args.manifest)):
    k = (r["video"], r["label"])
    if r["split"] == "train" and seen.get(k, 0) < args.per_video:
        rows.append(r)
        seen[k] = seen.get(k, 0) + 1
if args.limit:
    rows = [r for r in rows if r["label"] == "1"][: args.limit] + [r for r in rows if r["label"] == "0"][: args.limit]
vlm = V.load_vlm(args.model, dtype={"bf16": torch.bfloat16, "fp16": torch.float16, "fp32": torch.float32}[args.dtype],
                 device=args.device, attn_implementation="sdpa")
layers = V.decoder_layers(vlm)
model = vlm.model


def inputs_of(r: dict) -> dict:
    return V.build_inputs(vlm, V.prepare_image(r["path"]), V.PROMPTS["free"])


def logits(inp: dict, ids: torch.Tensor) -> torch.Tensor:
    kw = {}
    mm = inp.get("mm_token_type_ids")
    if mm is not None:
        kw["mm_token_type_ids"] = torch.cat([mm, mm.new_zeros(1, ids.shape[1] - mm.shape[1])], dim=1)
    return model(input_ids=ids, attention_mask=torch.ones_like(ids), pixel_values=inp["pixel_values"],
                 image_grid_thw=inp["image_grid_thw"], use_cache=False, **kw).logits[0]


def fit(params: list, lr: float, items: list, loss_of) -> list:
    """items: (etiket, öğe). Sırayla drone'lu / drone'suz örnek seçer."""
    opt = torch.optim.AdamW(params, lr=lr, weight_decay=0.0)
    pos, neg = [x for y, x in items if y == 1], [x for y, x in items if y == 0]
    print(f"eğitim: {len(pos)} drone'lu, {len(neg)} drone'suz öğe", flush=True)
    log, t0 = [], time.time()
    for step in range(1, args.steps + 1):
        y = step % 2
        loss = loss_of(random.choice(pos if y else neg), y)
        if not torch.isfinite(loss):
            raise SystemExit(f"kayıp sonlu değil (adım {step})")
        opt.zero_grad()
        loss.backward()
        opt.step()
        log.append(float(loss.detach()))
        if step % 20 == 0:
            print(f"  adım {step}/{args.steps} kayıp(son20)={np.mean(log[-20:]):.3f} {time.time() - t0:.0f}s", flush=True)
    return log


if args.mode == "topla":
    i, n = map(int, args.part.split("/"))
    ok = tot = 0
    with open(out / "dusunceler.jsonl", "w", encoding="utf-8") as f:
        for j, r in enumerate(rows[i::n]):
            inp = inputs_of(r)
            with torch.no_grad():
                g = model.generate(**inp, max_new_tokens=args.budget, do_sample=True, temperature=1.0, top_p=0.95,
                                   top_k=None, num_return_sequences=args.samples)
            for s in g[:, inp["input_ids"].shape[1]:]:
                end = (s == vlm.tok.eos_token_id).nonzero()
                done = len(end) > 0
                s = s[: int(end[0]) + 1] if done else s
                txt = vlm.tok.decode(s, skip_special_tokens=True)
                d = parse_decision(txt)
                good = done and d == int(r["label"])
                ok += good
                tot += 1
                f.write(json.dumps({"crop_id": r["crop_id"], "label": int(r["label"]), "decision": d, "done": done,
                                    "ok": bool(good), "ids": s.tolist(), "text": txt}, ensure_ascii=False) + "\n")
            f.flush()
            if (j + 1) % 10 == 0:
                print(f"  {j + 1}/{len(rows[i::n])} kırpma, doğru düşünce {ok}/{tot}", flush=True)
elif args.mode == "vektor":
    layer = int(args.layers)
    for p in model.parameters():
        p.requires_grad_(False)
    norms = []
    h = layers[layer].register_forward_hook(lambda _m, _i, o: norms.append(float(V._hidden_of(o)[0].float().norm(dim=-1).median())))
    with torch.no_grad():
        for r in rows[:8]:
            inp = inputs_of(r)
            logits(inp, inp["input_ids"])
    h.remove()
    d = model.lm_head.weight.shape[1]
    scale = float(np.median(norms)) / d ** 0.5  # u'nun birimi: tipik gizli durum bileşeni
    u = torch.nn.Parameter(torch.zeros(d, device=model.device))

    def hook(_m, _i, o):
        x = V._hidden_of(o)
        x = x + (u * scale).to(x.dtype)
        return (x,) + tuple(o[1:]) if isinstance(o, tuple) else x
    layers[layer].register_forward_hook(hook)

    def loss_v(r, y):
        inp = inputs_of(r)
        lg = logits(inp, V.forced_sequence(vlm, inp, torch.zeros(0, dtype=torch.long), 0))[-1].float()
        two = torch.stack([lg[vlm.no_id], lg[vlm.yes_id]])
        return torch.nn.functional.cross_entropy(two[None], torch.tensor([y], device=two.device))
    log = fit([u], args.lr or 3e-3, [(int(r["label"]), r) for r in rows], loss_v)
    v = (u * scale).detach().float().cpu().numpy()
    np.savez(out / "yon.npz", v=v, layer=layer)
    rel = float(np.linalg.norm(v) / np.median(norms))
    json.dump({"layer": layer, "seed": args.seed, "loss_curve": log, "rel_norm": rel, "params": d},
              open(out / "egitim.json", "w"), indent=1)
    print(f"yön: katman {layer}, göreli uzunluk {rel:.3f}, son kayıp {np.mean(log[-20:]):.3f}")
else:
    from peft import LoraConfig, get_peft_model
    by_id = {r["crop_id"]: r for r in rows}
    items, cnt = [], {}
    for p in args.traces.split(","):
        for line in open(p, encoding="utf-8"):
            t = json.loads(line)
            if t["ok"] and t["crop_id"] in by_id and cnt.get(t["crop_id"], 0) < args.max_per_crop:
                cnt[t["crop_id"]] = cnt.get(t["crop_id"], 0) + 1
                items.append((t["label"], t))
    alt = "|".join(n.replace(".", r"\.") for n in WT.ATTN + WT.MLP)
    ids_ = "|".join(map(str, WT.parse_layers(args.layers)))
    model = vlm.model = get_peft_model(vlm.model, LoraConfig(
        r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.0, bias="none",
        target_modules=rf".*language_model\.layers\.({ids_})\.({alt})"))
    params = [p for p in model.parameters() if p.requires_grad]
    for p in params:
        p.data = p.data.float()

    def loss_t(t, _y):
        inp = inputs_of(by_id[t["crop_id"]])
        g = torch.tensor(t["ids"], device=inp["input_ids"].device)
        lg = logits(inp, torch.cat([inp["input_ids"], g[None]], dim=1))
        return torch.nn.functional.cross_entropy(lg[-len(g) - 1:-1].float(), g)
    log = fit(params, args.lr or 1e-4, items, loss_t)
    json.dump({"layers": args.layers, "seed": args.seed, "loss_curve": log, "n_items": len(items), "n_crops": len(cnt),
               "text_nll": WT.text_nll(model, vlm.tok)}, open(out / "egitim.json", "w"), indent=1)
    model.save_pretrained(out / "adapter")
    print(f"düşünce LoRA: {len(items)} düşünce, {len(cnt)} kırpma, son kayıp {np.mean(log[-20:]):.3f}")
