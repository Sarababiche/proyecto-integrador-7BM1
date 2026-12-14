"""
Barrido del umbral de decisión sobre un escenario (por defecto, el de VALIDACIÓN).
El umbral se elige aquí y después se reporta una sola vez en el escenario de prueba.

Uso:  python src/sweep_threshold.py --scenario data/escenario_val
Salida: results/barrido_umbral_suavizado<N>.md
"""
import argparse
import csv
import json
import os
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="data/escenario_val")
    ap.add_argument("--thresholds", nargs="*", type=float,
                    default=[0.4, 0.5, 0.6, 0.7, 0.8])
    ap.add_argument("--smooth", type=int, default=1)
    args = ap.parse_args()
    rows = []
    for th in args.thresholds:
        out = f"/tmp/barrido_{th}"
        subprocess.run([sys.executable, "src/main.py", "--source", args.scenario + ".wav",
                        "--truth", args.scenario + "_verdad.csv", "--threshold", str(th),
                        "--outdir", out, "--quiet", "--smooth", str(args.smooth)], check=True)
        e = json.load(open(os.path.join(out, "resumen_demo.json")))["evaluacion_eventos"]
        rows.append([th, e["aciertos"], e["eventos_reales"], e["falsas_alarmas"],
                     e["duplicados"], e["precision_eventos"], e["recall_eventos"],
                     e["F1_eventos"]])
        print(rows[-1])
    L = [f"Escenario: `{args.scenario}.wav` · suavizado: {args.smooth} ventana(s)", "",
         "| Umbral | Aciertos | Eventos reales | Falsas alarmas | Duplicados | Precisión | Recall | F1 |",
         "|---|---|---|---|---|---|---|---|"]
    L += ["| " + " | ".join(str(v) for v in r) + " |" for r in rows]
    # mayor F1; en empate, menos duplicados y luego el umbral más alto (más conservador)
    best = max(rows, key=lambda r: (r[7], r[5], -r[4], r[0]))
    L += ["", f"Umbral elegido: {best[0]} (mayor F1 por evento; en empate, menos "
          "duplicados y umbral más alto)"]
    os.makedirs("results", exist_ok=True)
    open(f"results/barrido_umbral_suavizado{args.smooth}.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
