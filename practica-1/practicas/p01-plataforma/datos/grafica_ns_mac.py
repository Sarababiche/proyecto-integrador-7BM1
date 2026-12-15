#!/usr/bin/env python3
"""Gráfica obligatoria: ns/MAC vs frecuencia de CPU (N=1024) para float32 e int8.

Uso: python grafica_ns_mac.py [benchmark_mac.csv] [salida.png]
Lee el CSV generado por parsear_benchmark.py (datos reales medidos).
"""
import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

entrada = sys.argv[1] if len(sys.argv) > 1 else "benchmark_mac.csv"
salida = sys.argv[2] if len(sys.argv) > 2 else "../evidencias/grafica_ns_mac_vs_frecuencia.png"
N = 1024

filas = [r for r in csv.DictReader(open(entrada)) if int(r["n"]) == N]
if not filas:
    sys.exit(f"No hay filas con N={N} en {entrada}")
filas.sort(key=lambda r: int(r["freq_mhz"]))
f = [int(r["freq_mhz"]) for r in filas]

plt.figure(figsize=(6, 4), dpi=150)
plt.plot(f, [float(r["float32_ns_mac"]) for r in filas], "o-", label="float32")
plt.plot(f, [float(r["int8_ns_mac"]) for r in filas], "s-", label="int8")
plt.xlabel("Frecuencia de CPU (MHz)")
plt.ylabel("Costo por MAC (ns/MAC)")
plt.title(f"ESP32: ns/MAC vs frecuencia (N={N})")
plt.xticks(f)
plt.ylim(0, max(float(r["int8_ns_mac"]) for r in filas) * 1.25)
plt.grid(alpha=0.3)
plt.legend(loc="lower right")
plt.tight_layout()
plt.savefig(salida)
print("Guardada", salida)
