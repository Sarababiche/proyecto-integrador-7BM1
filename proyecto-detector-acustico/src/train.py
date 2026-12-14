"""
Entrenamiento de la CNN (se corre en la PC; el dispositivo solo hace inferencia).

- Muestreo controlado: en cada lote el 40 % es fondo y el 60 % se reparte por igual
  entre los 3 eventos (hay ~10 veces más ventanas de fondo que de eventos). Con
  lotes 25/25/25/25 el modelo daba demasiadas falsas alarmas (aspiradora -> alarma,
  lluvia -> vidrio), por eso se le da más peso al fondo.
- Aumentación en línea (solo en entrenamiento):
    * ganancia aleatoria de -12 a +6 dB (el micrófono puede estar lejos o cerca)
    * desplazamiento temporal aleatorio de hasta ±0.25 s
    * mezcla (50 % de las veces) con una ventana de fondo a SNR aleatoria de 5 a 25 dB
- Se guarda el modelo con mejor F1 macro en validación (castiga tanto las falsas
  alarmas como los eventos perdidos).

Uso:  python src/train.py --data data --epochs 40
Salida: models/audio_cnn.pt, models/feature_stats.json, results/entrenamiento.csv
"""
import argparse
import csv
import json
import os
import time

import numpy as np
import torch
import torch.nn as nn

from features import logmel
from model import TinyAudioCNN

CLASSES = ["fondo", "vidrio_roto", "ladrido", "alarma"]


def augment(x, bg, rng):
    x = x.copy()
    shift = rng.integers(-4000, 4001)
    x = np.roll(x, shift)
    if shift > 0:
        x[:shift] = 0
    elif shift < 0:
        x[shift:] = 0
    x *= 10 ** (rng.uniform(-12, 6) / 20)
    if rng.random() < 0.5:
        n = bg[rng.integers(len(bg))]
        snr = rng.uniform(5, 25)
        px, pn = np.mean(x ** 2) + 1e-9, np.mean(n ** 2) + 1e-9
        x = x + n * np.sqrt(px / (pn * 10 ** (snr / 10)))
    return np.clip(x, -1, 1)


def feats(X, stats):
    F = np.stack([logmel(x) for x in X])
    return (F - stats["mean"]) / stats["std"]


def macro_f1(y, p, k=4):
    f = []
    for c in range(k):
        tp = np.sum((p == c) & (y == c))
        P = tp / max(np.sum(p == c), 1)
        R = tp / max(np.sum(y == c), 1)
        f.append(2 * P * R / max(P + R, 1e-9))
    return float(np.mean(f))


def balanced_acc(y, p, k=4):
    return float(np.mean([np.mean(p[y == c] == c) for c in range(k) if np.any(y == c)]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--steps", type=int, default=60, help="lotes por época")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--bg_frac", type=float, default=0.4, help="fracción de fondo por lote")
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    tr = np.load(os.path.join(args.data, "train.npz"))
    va = np.load(os.path.join(args.data, "val.npz"))
    Xtr, ytr = tr["X"], tr["y"]
    bg = Xtr[ytr == 0]

    # Normalización global (un escalar de media y otro de desviación: sencillo de llevar al MCU)
    sample = feats(Xtr[rng.choice(len(Xtr), 800, replace=False)],
                   {"mean": 0.0, "std": 1.0})
    stats = {"mean": float(sample.mean()), "std": float(sample.std())}
    os.makedirs("models", exist_ok=True)
    json.dump(stats, open("models/feature_stats.json", "w"), indent=2)

    Fva = torch.from_numpy(feats(va["X"], stats)[:, None])
    yva = va["y"]
    by_class = [np.where(ytr == c)[0] for c in range(4)]

    model = TinyAudioCNN()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=3e-3,
                                                total_steps=args.epochs * args.steps)
    lossf = nn.CrossEntropyLoss(label_smoothing=0.05)
    best, log = -1, []
    print(f"{sum(p.numel() for p in model.parameters())} parámetros")

    for ep in range(1, args.epochs + 1):
        t0 = time.time()
        model.train()
        tot = 0.0
        for _ in range(args.steps):
            n_bg = int(args.batch * args.bg_frac)
            per = (args.batch - n_bg) // 3
            idx = np.concatenate([rng.choice(by_class[0], n_bg)] +
                                 [rng.choice(ix, per) for ix in by_class[1:]])
            X = [augment(Xtr[i], bg, rng) for i in idx]
            xb = torch.from_numpy(feats(X, stats)[:, None])
            yb = torch.from_numpy(ytr[idx])
            opt.zero_grad()
            loss = lossf(model(xb), yb)
            loss.backward()
            opt.step()
            sched.step()
            tot += loss.item()
        model.eval()
        with torch.no_grad():
            pv = model(Fva).argmax(1).numpy()
        bacc = balanced_acc(yva, pv)
        acc = float(np.mean(pv == yva))
        f1 = macro_f1(yva, pv)
        log.append([ep, round(tot / args.steps, 4), round(acc, 4), round(bacc, 4), round(f1, 4)])
        mark = ""
        if f1 > best:
            best = f1
            torch.save(model.state_dict(), "models/audio_cnn.pt")
            mark = "  <- mejor"
        print(f"época {ep:2d}  pérdida {tot / args.steps:.3f}  val exactitud {acc:.3f}  "
              f"balanceada {bacc:.3f}  F1 macro {f1:.3f}  ({time.time() - t0:.1f}s){mark}")

    os.makedirs("results", exist_ok=True)
    with open("results/entrenamiento.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["epoca", "perdida_train", "exactitud_val", "exactitud_balanceada_val", "f1_macro_val"])
        w.writerows(log)
    print(f"Mejor F1 macro en validación: {best:.4f}")


if __name__ == "__main__":
    main()
