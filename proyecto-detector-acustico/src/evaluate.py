"""
Mediciones obligatorias: exactitud, latencia de inferencia y memoria.
Compara el modelo FP32 contra el INT8 sobre el conjunto de PRUEBA (fold 5 de ESC-50).

- Exactitud por ventana de 1 s: exactitud, exactitud balanceada, precisión, recall
  y F1 por clase, y matriz de confusión.
- Latencia: log-mel (NumPy) + modelo (ONNX Runtime, 1 hilo), con 20 iteraciones de
  calentamiento y 300 medidas; se reportan media, p50 y p95.
- Memoria: tamaño del archivo y RAM que agrega la sesión (medida en un proceso nuevo).

Uso:  python src/evaluate.py
Salida: results/metricas.json y results/metricas.md
"""
import json
import os
import platform
import subprocess
import sys
import time

import numpy as np
import psutil

from classifier import CLASSES, AudioClassifier

MODELS = ["models/audio_cnn_fp32.onnx", "models/audio_cnn_int8.onnx"]

_MEM = """
import sys, gc, psutil, numpy as np
sys.path.insert(0, {src!r})
p = psutil.Process()
import onnxruntime, features, classifier
gc.collect(); before = p.memory_info().rss
c = classifier.AudioClassifier({model!r}, {stats!r})
for _ in range(5): c(np.zeros(16000, np.float32))
print(before, p.memory_info().rss)
"""


def memory(model):
    code = _MEM.format(src=os.path.dirname(os.path.abspath(__file__)),
                       model=os.path.abspath(model),
                       stats=os.path.abspath("models/feature_stats.json"))
    b, a = map(int, subprocess.run([sys.executable, "-c", code], capture_output=True,
                                   text=True, check=True).stdout.split()[-2:])
    return {"archivo_KB": round(os.path.getsize(model) / 1024, 1),
            "ram_sesion_MB": round((a - b) / 1e6, 2),
            "ram_proceso_total_MB": round(a / 1e6, 1)}


def latency(clf, X, runs=300, warmup=20):
    tf, tm = [], []
    for i in range(warmup + runs):
        x = X[i % len(X)]
        f = clf.features(x)
        clf.run(f)
        if i >= warmup:
            tf.append(clf.feat_ms)
            tm.append(clf.model_ms)
    tf, tm = np.array(tf), np.array(tm)
    tot = tf + tm
    r = lambda a: {"media_ms": round(float(a.mean()), 3),
                   "p50_ms": round(float(np.percentile(a, 50)), 3),
                   "p95_ms": round(float(np.percentile(a, 95)), 3)}
    return {"logmel": r(tf), "modelo": r(tm), "total": r(tot)}


def accuracy(clf, X, y):
    feats = [clf.features(x) for x in X]
    pred = np.array([int(np.argmax(clf.run(f))) for f in feats])
    k = len(CLASSES)
    cm = np.zeros((k, k), int)
    for t, p in zip(y, pred):
        cm[t, p] += 1
    per = {}
    for c in range(k):
        tp = cm[c, c]
        P = tp / max(cm[:, c].sum(), 1)
        R = tp / max(cm[c, :].sum(), 1)
        per[CLASSES[c]] = {"precision": round(P, 4), "recall": round(R, 4),
                           "F1": round(2 * P * R / max(P + R, 1e-9), 4),
                           "soporte": int(cm[c, :].sum())}
    return {"exactitud": round(float(np.mean(pred == y)), 4),
            "exactitud_balanceada": round(float(np.mean([per[c]["recall"] for c in CLASSES])), 4),
            "F1_macro": round(float(np.mean([per[c]["F1"] for c in CLASSES])), 4),
            "por_clase": per, "matriz_confusion": cm.tolist()}, pred


def main():
    te = np.load("data/test.npz")
    X, y = te["X"], te["y"]
    info = {"plataforma": platform.platform(), "nucleos_logicos": os.cpu_count(),
            "ram_total_GB": round(psutil.virtual_memory().total / 1e9, 1),
            "fecha": time.strftime("%Y-%m-%d %H:%M")}
    res = {"equipo_de_medicion": info, "ventanas_prueba": int(len(y)), "modelos": {}}
    preds = {}
    for m in MODELS:
        print("==>", m)
        clf = AudioClassifier(m)
        acc, preds[m] = accuracy(clf, X, y)
        res["modelos"][os.path.basename(m)] = {"memoria": memory(m),
                                               "latencia_1_hilo": latency(clf, X),
                                               "exactitud": acc}
    a, b = preds.values()
    res["acuerdo_fp32_int8"] = round(float(np.mean(a == b)), 4)
    os.makedirs("results", exist_ok=True)
    json.dump(res, open("results/metricas.json", "w", encoding="utf-8"), indent=2,
              ensure_ascii=False)

    L = [f"Medido en: {info['plataforma']} · {info['nucleos_logicos']} núcleos · {info['fecha']}",
         f"Conjunto de prueba: {len(y)} ventanas de 1 s (fold 5 de ESC-50)", "",
         "| Modelo | Archivo (KB) | RAM sesión (MB) | Log-mel (ms) | Modelo (ms) | Total p95 (ms) "
         "| Exactitud | Exact. balanceada | F1 macro |", "|---|---|---|---|---|---|---|---|---|"]
    for n, r in res["modelos"].items():
        L.append(f"| {n} | {r['memoria']['archivo_KB']} | {r['memoria']['ram_sesion_MB']} | "
                 f"{r['latencia_1_hilo']['logmel']['media_ms']} | "
                 f"{r['latencia_1_hilo']['modelo']['media_ms']} | "
                 f"{r['latencia_1_hilo']['total']['p95_ms']} | {r['exactitud']['exactitud']} | "
                 f"{r['exactitud']['exactitud_balanceada']} | {r['exactitud']['F1_macro']} |")
    L += ["", f"Coincidencia de predicciones FP32 contra INT8: {res['acuerdo_fp32_int8']}", ""]
    for n, r in res["modelos"].items():
        L += [f"**{n}** por clase:", "", "| Clase | Precisión | Recall | F1 | Soporte |",
              "|---|---|---|---|---|"]
        for c, v in r["exactitud"]["por_clase"].items():
            L.append(f"| {c} | {v['precision']} | {v['recall']} | {v['F1']} | {v['soporte']} |")
        L += ["", "Matriz de confusión (filas = real, columnas = predicho; orden: "
              + ", ".join(CLASSES) + "):", "", "```"]
        L += ["  ".join(f"{v:5d}" for v in row) for row in r["exactitud"]["matriz_confusion"]]
        L += ["```", ""]
    open("results/metricas.md", "w", encoding="utf-8").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
