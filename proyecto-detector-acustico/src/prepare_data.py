"""
Prepara el dataset a partir de ESC-50 (https://github.com/karolpiczak/ESC-50).

Clases del dispositivo:
    0 fondo        sonidos cotidianos que NO deben disparar alerta
    1 vidrio_roto  glass_breaking
    2 ladrido      dog
    3 alarma       clock_alarm + siren

Partición por los folds oficiales de ESC-50 (no hay grabaciones del mismo origen en
dos folds, así que no hay fuga entre particiones):
    entrenamiento = folds 1, 2, 3 · validación = fold 4 · prueba = fold 5

Cada clip de 5 s se corta en ventanas de 1 s. Para el fondo, el salto es de 0.5 s.
Para los clips de eventos de ENTRENAMIENTO, el salto es de 0.25 s: hay pocos eventos
(sobre todo de vidrio roto, que suele durar menos de 1 s) y así el modelo ve el
evento en más posiciones dentro de la ventana. En los clips de eventos, las ventanas
sin energía se etiquetan como fondo, porque ahí el evento no está sonando.

Uso:
    python src/prepare_data.py --esc50 /ruta/a/ESC-50 --out data
Salida: data/{train,val,test}.npz  (X: audio 1 s a 16 kHz, y: clase, clip: nombre)
"""
import argparse
import csv
import os

import numpy as np

from features import SR, WIN_SAMPLES, load_audio, rms_db

CLASSES = ["fondo", "vidrio_roto", "ladrido", "alarma"]
EVENT_MAP = {"glass_breaking": 1, "dog": 2, "clock_alarm": 3, "siren": 3}
# Sonidos de casa y calle que pueden confundirse con los eventos (negativos difíciles)
BACKGROUND = ["rain", "footsteps", "keyboard_typing", "door_wood_knock", "laughing",
              "vacuum_cleaner", "clock_tick", "washing_machine", "wind",
              "can_opening", "pouring_water", "cat", "clapping", "coughing",
              "car_horn", "door_wood_creaks"]
SPLITS = {"train": (1, 2, 3), "val": (4,), "test": (5,)}
HOP = SR // 2
EVENT_HOP_TRAIN = SR // 4
SILENCE_DB = -50.0      # por debajo de esto la ventana es silencio
ACTIVE_REL_DB = 12.0    # ventana activa si está a menos de 12 dB de la más fuerte del clip


def windows(x, hop=HOP):
    for s in range(0, len(x) - WIN_SAMPLES + 1, hop):
        yield x[s:s + WIN_SAMPLES]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--esc50", required=True)
    ap.add_argument("--out", default="data")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    rows = list(csv.DictReader(open(os.path.join(args.esc50, "meta", "esc50.csv"))))
    data = {k: {"X": [], "y": [], "clip": []} for k in SPLITS}
    summary = {k: {c: [0, 0] for c in CLASSES} for k in SPLITS}  # [clips, ventanas]

    for r in rows:
        cat, fold = r["category"], int(r["fold"])
        if cat in EVENT_MAP:
            label = EVENT_MAP[cat]
        elif cat in BACKGROUND:
            label = 0
        else:
            continue
        split = next(k for k, f in SPLITS.items() if fold in f)
        x = load_audio(os.path.join(args.esc50, "audio", r["filename"]))
        hop = EVENT_HOP_TRAIN if (label > 0 and split == "train") else HOP
        ws = list(windows(x, hop))
        levels = np.array([rms_db(w) for w in ws])
        summary[split][CLASSES[label]][0] += 1
        for w, lv in zip(ws, levels):
            if label == 0:
                lab = 0
            elif lv > SILENCE_DB and lv >= levels.max() - ACTIVE_REL_DB:
                lab = label
            else:
                lab = 0          # parte silenciosa de un clip de evento = fondo
            data[split]["X"].append(w.astype(np.float32))
            data[split]["y"].append(lab)
            data[split]["clip"].append(r["filename"])
            summary[split][CLASSES[lab]][1] += 1

    for k, d in data.items():
        np.savez_compressed(os.path.join(args.out, f"{k}.npz"), X=np.stack(d["X"]),
                            y=np.array(d["y"], dtype=np.int64), clip=np.array(d["clip"]))

    lines = ["| Partición | Clase | Clips | Ventanas de 1 s |", "|---|---|---|---|"]
    for k in SPLITS:
        for c in CLASSES:
            lines.append(f"| {k} | {c} | {summary[k][c][0]} | {summary[k][c][1]} |")
    table = "\n".join(lines)
    with open(os.path.join(args.out, "resumen_dataset.md"), "w", encoding="utf-8") as f:
        f.write(table + "\n\nNota: la columna Clips cuenta clips de origen; las ventanas silenciosas "
                "de clips de eventos se cuentan como fondo.\n")
    print(table)


if __name__ == "__main__":
    main()
