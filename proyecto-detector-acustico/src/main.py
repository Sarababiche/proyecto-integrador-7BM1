"""
Dispositivo inteligente en el borde: detector acústico de eventos
(vidrio roto, ladrido, alarma) con micrófono.

Flujo: micrófono (o WAV que lo simula) -> búfer circular de 1 s, avanzando 0.5 s ->
log-mel (NumPy) -> CNN INT8 en ONNX Runtime EN el dispositivo -> suavizado y umbral ->
acción: alerta local + registro CSV + notificación JSON (lo único que iría a la nube).

Ejemplos:
    python src/main.py --source data/escenario_prueba.wav --truth data/escenario_prueba_verdad.csv
    python src/main.py --source data/escenario_prueba.wav --video results/demo.mp4
    python src/main.py --mic                  # micrófono real (requiere sounddevice)
"""
import argparse
import csv
import json
import os
import queue
import subprocess
import time

import numpy as np
import psutil

from classifier import CLASSES, AudioClassifier, EventDetector
from features import SR, WIN_SAMPLES, load_audio

HOP = SR // 2   # se clasifica una ventana de 1 s cada 0.5 s


def wav_chunks(path, realtime=False):
    x = load_audio(path)
    for s in range(0, len(x) - HOP + 1, HOP):
        if realtime:
            time.sleep(HOP / SR)
        yield x[s:s + HOP]


def mic_chunks(device=None):
    import sounddevice as sd   # solo se necesita con micrófono real
    q = queue.Queue()

    def cb(indata, frames, t, status):
        q.put(indata[:, 0].copy())

    with sd.InputStream(samplerate=SR, channels=1, blocksize=HOP, dtype="float32",
                        callback=cb, device=device):
        print("Escuchando... (Ctrl+C para terminar)")
        while True:
            yield q.get()


def score_events(dets, truth_path, tol_before=0.5, tol_after=1.5):
    """Precisión y recall a nivel de evento contra la verdad del escenario.

    Una alerta es correcta si es de la misma clase y cae entre 0.5 s antes del
    inicio y 1.5 s después del fin de un evento real. Una segunda alerta del mismo
    evento cuenta como duplicado (ni acierto ni falsa alarma)."""
    truth = list(csv.DictReader(open(truth_path)))
    matched = set()
    tp = dup = 0
    for d in dets:
        hit = None
        inside = [i for i, g in enumerate(truth)
                  if g["evento"] == d["evento"] and
                  float(g["inicio_s"]) - tol_before <= d["t"] <= float(g["fin_s"]) + tol_after]
        new = [i for i in inside if i not in matched]
        if new:
            hit = new[0]
            matched.add(hit)
            tp += 1
            d["correcto"] = "si"
        elif inside:                 # segunda alerta del mismo evento ya detectado
            dup += 1
            d["correcto"] = "duplicado"
        else:
            d["correcto"] = "no"
    per = {}
    for c in CLASSES[1:]:
        g = [i for i, t in enumerate(truth) if t["evento"] == c]
        dc = [d for d in dets if d["evento"] == c]
        per[c] = {"reales": len(g), "detectados_ok": sum(i in matched for i in g),
                  "falsas_alarmas": sum(d["correcto"] == "no" for d in dc)}
    fa = sum(d["correcto"] == "no" for d in dets)
    P = tp / max(tp + fa, 1)         # los duplicados no cuentan como falsa alarma
    R = len(matched) / max(len(truth), 1)
    return {"eventos_reales": len(truth), "detecciones": len(dets), "aciertos": tp,
            "duplicados": dup, "falsas_alarmas": fa,
            "precision_eventos": round(P, 3), "recall_eventos": round(R, 3),
            "F1_eventos": round(2 * P * R / max(P + R, 1e-9), 3), "por_clase": per}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="models/audio_cnn_int8.onnx")
    ap.add_argument("--source", default="data/escenario_prueba.wav")
    ap.add_argument("--truth", default="", help="CSV de eventos reales para medir")
    ap.add_argument("--mic", action="store_true", help="usar el micrófono real")
    ap.add_argument("--device", default=None, help="índice del micrófono (sounddevice)")
    ap.add_argument("--threshold", type=float, default=0.5,
                    help="elegido con el escenario de validación (results/barrido_umbral.md)")
    ap.add_argument("--smooth", type=int, default=1, help="ventanas a promediar")
    ap.add_argument("--realtime", action="store_true", help="simular tiempo real con un WAV")
    ap.add_argument("--video", default="", help="generar video de la demo (mp4)")
    ap.add_argument("--outdir", default="results")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    clf = AudioClassifier(args.model)
    det = EventDetector(clf, threshold=args.threshold, smooth=args.smooth)
    src = mic_chunks(args.device) if args.mic else wav_chunks(args.source, args.realtime)

    notif_path = os.path.join(args.outdir, "notificaciones.jsonl")
    open(notif_path, "w").close()
    buf = np.zeros(WIN_SAMPLES, dtype=np.float32)
    timeline, dets, lat_feat, lat_model = [], [], [], []
    n = 0
    proc = psutil.Process()
    t_start = time.perf_counter()
    try:
        for chunk in src:
            buf = np.concatenate([buf[len(chunk):], chunk])
            n += 1
            t = n * HOP / SR
            if n < 2:            # aún no hay 1 s completo
                continue
            before = det.inferred
            probs, ev = det.step(buf, t)
            if det.inferred > before:
                lat_feat.append(clf.feat_ms)
                lat_model.append(clf.model_ms)
            timeline.append([round(t, 2), *[round(float(p), 4) for p in probs]])
            if ev:
                # ACCIÓN: en la Pi aquí se enciende el buzzer/LED (GPIO) y se publica por MQTT
                if not args.quiet:
                    print(f"[{ev['t']:7.2f} s] ALERTA: {ev['evento']}  (confianza {ev['confianza']})")
                ev["hora"] = time.strftime("%Y-%m-%d %H:%M:%S")
                dets.append(ev)
                with open(notif_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    except KeyboardInterrupt:
        pass
    total = time.perf_counter() - t_start

    with open(os.path.join(args.outdir, "probabilidades.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_s", *CLASSES])
        w.writerows(timeline)

    summary = {
        "modelo": os.path.basename(args.model),
        "audio_procesado_s": round(n * HOP / SR, 1),
        "tiempo_de_computo_s": round(total, 2),
        "factor_tiempo_real": round((n * HOP / SR) / max(total, 1e-9), 1),
        "ventanas": len(timeline),
        "ventanas_inferidas": det.inferred,
        "ventanas_omitidas_por_silencio": det.skipped,
        "latencia_logmel_ms_media": round(float(np.mean(lat_feat)), 3) if lat_feat else None,
        "latencia_modelo_ms_media": round(float(np.mean(lat_model)), 3) if lat_model else None,
        "latencia_modelo_ms_p95": round(float(np.percentile(lat_model, 95)), 3) if lat_model else None,
        "memoria_rss_MB": round(proc.memory_info().rss / 1e6, 1),
        "detecciones": len(dets),
    }
    if args.truth:
        summary["evaluacion_eventos"] = score_events(dets, args.truth)
    with open(os.path.join(args.outdir, "resumen_demo.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    with open(os.path.join(args.outdir, "detecciones.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "evento", "confianza", "correcto"])
        for d in dets:
            w.writerow([d["t"], d["evento"], d["confianza"], d.get("correcto", "")])
    if not args.quiet:
        print(json.dumps(summary, indent=2, ensure_ascii=False))

    if args.video and not args.mic:
        from render_video import render
        render(args.source, timeline, dets, args.truth, args.video)


if __name__ == "__main__":
    main()
