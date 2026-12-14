"""Pruebas unitarias (no requieren el modelo entrenado).

Ejecutar:  python -m pytest tests/      o   python tests/test_logica.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from classifier import EventDetector      # noqa: E402
from features import N_FRAMES, N_MELS, SR, logmel, mel_filterbank  # noqa: E402


def test_forma_logmel():
    assert logmel(np.zeros(SR, np.float32)).shape == (N_MELS, N_FRAMES) == (40, 98)


def test_tono_cae_en_la_banda_correcta():
    t = np.arange(SR) / SR
    low = logmel(0.5 * np.sin(2 * np.pi * 300 * t)).mean(axis=1).argmax()
    high = logmel(0.5 * np.sin(2 * np.pi * 4000 * t)).mean(axis=1).argmax()
    assert low < high


def test_banco_mel_sin_filtros_vacios():
    fb = mel_filterbank()
    assert fb.shape == (40, 257) and np.all(fb.sum(axis=1) > 0)


class FakeClf:
    """Clasificador falso: regresa probabilidades fijas."""
    def __init__(self, probs):
        self.probs = np.array(probs, np.float32)

    def __call__(self, x):
        return self.probs


LOUD = 0.3 * np.ones(SR, np.float32)


def test_compuerta_de_silencio_no_ejecuta_modelo():
    d = EventDetector(FakeClf([0, 1, 0, 0]))
    _, ev = d.step(np.zeros(SR, np.float32), 1.0)
    assert ev is None and d.skipped == 1 and d.inferred == 0


def test_dispara_y_respeta_periodo_refractario():
    d = EventDetector(FakeClf([0.05, 0.05, 0.9, 0.0]), threshold=0.6, smooth=1,
                      refractory_s=3.0)
    evs = [d.step(LOUD, t)[1] for t in (1.0, 1.5, 2.0, 4.5)]
    assert evs[0]["evento"] == "ladrido"
    assert evs[1] is None and evs[2] is None    # dentro de los 3 s
    assert evs[3]["evento"] == "ladrido"        # 3.5 s después: vuelve a notificar


def test_bajo_umbral_no_dispara():
    d = EventDetector(FakeClf([0.5, 0.5, 0, 0]), threshold=0.6, smooth=1)
    assert d.step(LOUD, 1.0)[1] is None


def test_suavizado_evita_disparo_por_una_sola_ventana():
    d = EventDetector(FakeClf([1, 0, 0, 0]), threshold=0.6, smooth=2)
    d.step(LOUD, 1.0)                      # ventana de fondo
    d.clf = FakeClf([0, 0, 0, 1.0])        # luego una sola ventana de alarma
    _, ev = d.step(LOUD, 1.5)
    assert ev is None                      # promedio = 0.5 < 0.6


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK", name)
