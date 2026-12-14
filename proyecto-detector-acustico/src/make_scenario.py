"""
Genera un "escenario" de audio continuo que simula lo que escucharía el micrófono
del dispositivo: ruido ambiente de fondo + eventos insertados en tiempos conocidos.

- Escenario de PRUEBA: clips del fold 5 (que el modelo nunca vio). Solo se usa para reportar.
- Escenario de VALIDACIÓN: clips del fold 4. Se usa para elegir el umbral.
Cada evento se mezcla a una relación señal a ruido (SNR, medida por energía RMS
contra el fondo en ese mismo tramo) aleatoria entre --snr_min y --snr_max dB. Los
tiempos reales y la SNR de cada evento se guardan para medir la detección por evento.

Uso:
    python src/make_scenario.py --esc50 /ruta/ESC-50 --fold 5 --name escenario_prueba
    python src/make_scenario.py --esc50 /ruta/ESC-50 --fold 4 --name escenario_val --seed 2
Salida: data/<name>.wav (16 kHz, mono) y data/<name>_verdad.csv
"""
import argparse
import csv
import os

import numpy as np
import soundfile as sf

from features import SR, load_audio
from prepare_data import BACKGROUND, EVENT_MAP

NAMES = {1: "vidrio_roto", 2: "ladrido", 3: "alarma"}


def active_part(x, max_s=3.0):
    """Recorta el clip a su parte sonora (alrededor del pico de energía)."""
    frame = SR // 20
    e = np.array([np.mean(x[i:i + frame] ** 2) for i in range(0, len(x) - frame, frame)])
    act = np.where(10 * np.log10(e + 1e-12) > 10 * np.log10(e.max() + 1e-12) - 25)[0]
    s, t = act[0] * frame, (act[-1] + 1) * frame
    t = min(t, s + int(max_s * SR))
    return x[s:t]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--esc50", required=True)
    ap.add_argument("--dur", type=float, default=120.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--fold", default="5")
    ap.add_argument("--name", default="escenario_prueba")
    ap.add_argument("--snr_min", type=float, default=5.0)
    ap.add_argument("--snr_max", type=float, default=20.0)
    ap.add_argument("--out", default="data")
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    rows = [r for r in csv.DictReader(open(os.path.join(args.esc50, "meta", "esc50.csv")))
            if r["fold"] == str(args.fold)]
    events = {k: [r for r in rows if EVENT_MAP.get(r["category"]) == k] for k in NAMES}
    bgs = [r for r in rows if r["category"] in BACKGROUND]
    path = lambda r: os.path.join(args.esc50, "audio", r["filename"])

    n = int(args.dur * SR)
    stream = np.zeros(n, dtype=np.float32)
    # Fondo continuo: clips de fondo concatenados a volumen moderado (-12 a -4 dB)
    pos = 0
    while pos < n:
        x = load_audio(path(bgs[rng.integers(len(bgs))]))
        x *= 10 ** (rng.uniform(-12, -4) / 20)
        m = min(len(x), n - pos)
        stream[pos:pos + m] += x[:m]
        pos += m

    # Eventos cada 9-13 s, rotando las 3 clases, sin repetir clip
    truth, t = [], 4.0
    order = [1, 2, 3]
    used = set()
    i = 0
    while t < args.dur - 5:
        k = order[i % 3]
        cands = [r for r in events[k] if r["filename"] not in used]
        if not cands:
            used -= {r["filename"] for r in events[k]}
            cands = events[k]
        r = cands[rng.integers(len(cands))]
        used.add(r["filename"])
        x = active_part(load_audio(path(r)))
        s = int(t * SR)
        m = min(len(x), n - s)
        x = x[:m]
        snr = rng.uniform(args.snr_min, args.snr_max)
        p_bg = np.mean(stream[s:s + m] ** 2) + 1e-10
        p_ev = np.mean(x ** 2) + 1e-12
        x = x * np.sqrt(p_bg * 10 ** (snr / 10) / p_ev)
        stream[s:s + m] += x
        truth.append([NAMES[k], round(t, 2), round(t + m / SR, 2), round(snr, 1),
                      r["filename"]])
        t += rng.uniform(9, 13)
        i += 1

    peak = np.abs(stream).max()
    if peak > 0.99:                      # evita saturación conservando las SNR
        stream *= 0.99 / peak
    os.makedirs(args.out, exist_ok=True)
    sf.write(os.path.join(args.out, f"{args.name}.wav"), stream, SR, subtype="PCM_16")
    with open(os.path.join(args.out, f"{args.name}_verdad.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["evento", "inicio_s", "fin_s", "snr_db", "clip_esc50"])
        w.writerows(truth)
    print(f"{args.dur:.0f} s de audio, {len(truth)} eventos insertados")


if __name__ == "__main__":
    main()
