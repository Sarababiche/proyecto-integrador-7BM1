#!/usr/bin/env python3
"""Calcula el periodo del LED a partir de las líneas "LED=1 t=<ms>" (IMPRIMIR_CAMBIOS 1).

Uso: python periodo_led.py salida_monitor.txt
El periodo es el tiempo entre dos encendidos consecutivos (LED=1). Error = |medido - 500| / 500 * 100.
"""
import re
import statistics
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
t = [int(m.group(1)) for l in open(sys.argv[1], encoding="utf8", errors="replace")
     if (m := re.search(r"LED=1 t=(\d+)", l))]
if len(t) < 3:
    sys.exit("Se necesitan al menos 3 encendidos (LED=1).")
per = [b - a for a, b in zip(t, t[1:])]
medio = statistics.mean(per)
print(f"Encendidos: {len(t)} | periodos: {len(per)}")
print(f"Periodo medio: {medio:.2f} ms | min {min(per)} | max {max(per)}")
print(f"Error frente a 500 ms: {abs(medio - 500) / 500 * 100:.3f} %")
