#!/usr/bin/env python3
"""Práctica 1 - Parte D: costo de la MAC en Python puro vs NumPy (SBC).

Uso (dentro del venv de la SBC):
    python bench_mac.py | tee salida_sbc.txt

Mide ns/MAC para N = 256, 1024 y 4096 con vectores float32 e int8.
- Python puro: bucle for sobre listas (float de Python = 64 bits; int arbitrario).
- NumPy float32: np.dot sobre arreglos float32.
- NumPy int8: los arreglos son int8 pero se convierten UNA VEZ a int32 antes de medir,
  porque np.dot sobre int8 acumularía en int8 y desbordaría. La conversión no se cronometra.
Se toma la mejor de varias repeticiones para reducir el ruido del sistema operativo.
"""
import platform
import time

import numpy as np

TAMANOS = (256, 1024, 4096)
REPS_PY = 20      # repeticiones del producto punto en Python puro
REPS_NP = 2000    # repeticiones con NumPy (mucho más rápido)
TANDAS = 5        # se reporta la mejor tanda


def mac_py(w, x):
    a = 0
    for i in range(len(w)):
        a += w[i] * x[i]
    return a


def mejor_ns_por_mac(fn, n, reps):
    mejor = None
    for _ in range(TANDAS):
        t0 = time.perf_counter_ns()
        for _ in range(reps):
            fn()
        dt = time.perf_counter_ns() - t0
        mejor = dt if mejor is None else min(mejor, dt)
    return mejor / (n * reps)


def main():
    rng = np.random.default_rng(1)
    print(f"Plataforma: {platform.platform()} | {platform.machine()}")
    print(f"Python {platform.python_version()} | NumPy {np.__version__}")
    print("Implementacion | tipo | N | ns/MAC")
    for n in TAMANOS:
        wf = rng.uniform(-1, 1, n).astype(np.float32)
        xf = rng.uniform(-1, 1, n).astype(np.float32)
        wq = rng.integers(-128, 128, n, dtype=np.int8)
        xq = rng.integers(-128, 128, n, dtype=np.int8)
        wq32, xq32 = wq.astype(np.int32), xq.astype(np.int32)
        wf_l, xf_l = wf.tolist(), xf.tolist()
        wq_l, xq_l = wq.tolist(), xq.tolist()

        casos = (
            ("Python puro", "float", lambda: mac_py(wf_l, xf_l), REPS_PY),
            ("Python puro", "int8", lambda: mac_py(wq_l, xq_l), REPS_PY),
            ("NumPy", "float32", lambda: np.dot(wf, xf), REPS_NP),
            ("NumPy", "int8", lambda: np.dot(wq32, xq32), REPS_NP),
        )
        for impl, tipo, fn, reps in casos:
            ns = mejor_ns_por_mac(fn, n, reps)
            print(f"{impl:12s} | {tipo:7s} | {n:4d} | {ns:10.2f}")


if __name__ == "__main__":
    main()
