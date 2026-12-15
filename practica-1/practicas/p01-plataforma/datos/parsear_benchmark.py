#!/usr/bin/env python3
"""Convierte la salida del Listado 4 (monitor serie) a benchmark_mac.csv.

Uso: python parsear_benchmark.py listado4_mac.txt [benchmark_mac.csv]
"""
import csv
import re
import sys

PATRON = re.compile(
    r"(\d+)\s*MHz\s+N=\s*(\d+)\s*\|\s*float32\s+([\d.]+)\s*ns/MAC\s+([\d.]+)\s*ciclos/MAC"
    r"\s*\|\s*int8\s+([\d.]+)\s*ns/MAC\s+([\d.]+)\s*ciclos/MAC"
)

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    salida = sys.argv[2] if len(sys.argv) > 2 else "benchmark_mac.csv"
    filas = [m.groups() for m in map(PATRON.search, open(sys.argv[1], encoding="utf8", errors="replace")) if m]
    if not filas:
        sys.exit("No se encontraron lineas con el formato del Listado 4.")
    with open(salida, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["freq_mhz", "n", "float32_ns_mac", "float32_ciclos_mac", "int8_ns_mac", "int8_ciclos_mac"])
        w.writerows(filas)
    print(f"{len(filas)} filas -> {salida}")

if __name__ == "__main__":
    main()
