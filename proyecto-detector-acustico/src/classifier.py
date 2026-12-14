"""
Clasificador de eventos acústicos en el dispositivo (ONNX Runtime, solo CPU).
"""
import json
import os
import time

import numpy as np
import onnxruntime as ort

from features import logmel, rms_db

CLASSES = ["fondo", "vidrio_roto", "ladrido", "alarma"]


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


class AudioClassifier:
    def __init__(self, model_path, stats_path="models/feature_stats.json", threads=1):
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads     # el modelo es pequeño: 1 hilo basta
        so.inter_op_num_threads = 1
        self.session = ort.InferenceSession(model_path, so,
                                            providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        self.stats = json.load(open(stats_path))
        self.feat_ms = 0.0
        self.model_ms = 0.0

    def features(self, x):
        t0 = time.perf_counter()
        f = (logmel(x) - self.stats["mean"]) / self.stats["std"]
        self.feat_ms = (time.perf_counter() - t0) * 1000
        return f[None, None].astype(np.float32)

    def run(self, feat):
        t0 = time.perf_counter()
        out = self.session.run(None, {self.input_name: feat})[0][0]
        self.model_ms = (time.perf_counter() - t0) * 1000
        return softmax(out)

    def __call__(self, x):
        """Audio de 1 s a 16 kHz -> vector de 4 probabilidades."""
        return self.run(self.features(x))


class EventDetector:
    """Decide cuándo se dispara un evento a partir del flujo de ventanas.

    - Compuerta de energía: si la ventana está casi en silencio no se ejecuta el
      modelo (ahorra cómputo y energía en el dispositivo).
    - Suavizado opcional: promedio de las últimas `smooth` ventanas. En validación,
      smooth=1 (sin suavizar) detectó más eventos sin agregar falsas alarmas, porque
      el suavizado diluye los eventos cortos como el vidrio roto.
    - Umbral por clase y periodo refractario: una vez disparada una clase, no se
      vuelve a notificar durante `refractory_s` segundos.
    """

    def __init__(self, clf, threshold=0.5, smooth=1, gate_db=-55.0, refractory_s=3.0):
        self.clf = clf
        self.threshold = threshold
        self.smooth = smooth
        self.gate_db = gate_db
        self.refractory_s = refractory_s
        self.history = []
        self.last_fire = {c: -1e9 for c in CLASSES[1:]}
        self.skipped = 0
        self.inferred = 0

    def step(self, x, t):
        """Procesa una ventana que termina en el tiempo t (s). Regresa (probs, evento|None)."""
        if rms_db(x) < self.gate_db:
            probs = np.array([1.0, 0, 0, 0], dtype=np.float32)
            self.skipped += 1
        else:
            probs = self.clf(x)
            self.inferred += 1
        self.history = (self.history + [probs])[-self.smooth:]
        avg = np.mean(self.history, axis=0)
        k = int(np.argmax(avg))
        if k > 0 and avg[k] >= self.threshold:
            name = CLASSES[k]
            if t - self.last_fire[name] >= self.refractory_s:
                self.last_fire[name] = t
                return avg, {"evento": name, "t": round(t, 2),
                             "confianza": round(float(avg[k]), 3)}
        return avg, None
