"""
Genera el video de respaldo de la demo: espectrograma en movimiento, probabilidades
de cada clase, eventos reales (si hay CSV de verdad) y alertas del dispositivo,
con el audio original. Requiere ffmpeg instalado.
"""
import csv
import os
import subprocess
import tempfile

import cv2
import numpy as np
import soundfile as sf

from features import FB_FULL_HOP, SR, full_logmel

W, H, FPS, SPAN = 960, 540, 10, 10.0          # SPAN: segundos visibles
COLORS = {"fondo": (150, 150, 150), "vidrio_roto": (255, 200, 0),
          "ladrido": (0, 200, 255), "alarma": (60, 60, 255)}
CLS = ["fondo", "vidrio_roto", "ladrido", "alarma"]


def render(wav_path, timeline, dets, truth_path, out_path):
    from features import load_audio
    x = load_audio(wav_path)
    dur = len(x) / SR
    spec = full_logmel(x)                                  # (40, T) dB
    lo, hi = np.percentile(spec, 5), np.percentile(spec, 99.5)
    img = np.clip((spec - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)[::-1]
    img = cv2.applyColorMap(img, cv2.COLORMAP_MAGMA)
    cols_per_s = SR / FB_FULL_HOP
    spec_h = 200
    img = cv2.resize(img, (int(img.shape[1] * (W / (SPAN * cols_per_s))), spec_h),
                     interpolation=cv2.INTER_NEAREST)
    px_per_s = W / SPAN
    truth = list(csv.DictReader(open(truth_path))) if truth_path else []
    tl = np.array(timeline)

    tmp = tempfile.mkdtemp()
    silent = os.path.join(tmp, "v.mp4")
    vw = cv2.VideoWriter(silent, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    font = cv2.FONT_HERSHEY_SIMPLEX
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        t0 = max(0.0, t - SPAN * 0.8)                      # cursor al 80 % del ancho
        frame = np.full((H, W, 3), 20, np.uint8)
        # encabezado
        cv2.putText(frame, "Detector acustico de eventos - inferencia en el borde (CNN INT8)",
                    (12, 26), font, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(frame, f"t = {t:6.1f} s", (W - 150, 26), font, 0.6, (200, 200, 200), 1,
                    cv2.LINE_AA)
        # espectrograma
        a = int(t0 * px_per_s)
        crop = img[:, a:a + W]
        frame[40:40 + spec_h, :crop.shape[1]] = crop
        # eventos reales (franja bajo el espectrograma)
        y_gt = 40 + spec_h + 4
        cv2.putText(frame, "real", (4, y_gt + 12), font, 0.4, (200, 200, 200), 1, cv2.LINE_AA)
        for g in truth:
            s, e = float(g["inicio_s"]), float(g["fin_s"])
            xs, xe = int((s - t0) * px_per_s), int((e - t0) * px_per_s)
            if xe > 0 and xs < W:
                cv2.rectangle(frame, (max(xs, 40), y_gt), (max(xe, 44), y_gt + 14),
                              COLORS[g["evento"]], -1)
        # curvas de probabilidad
        py0, ph = y_gt + 24, 150
        cv2.rectangle(frame, (0, py0), (W - 1, py0 + ph), (60, 60, 60), 1)
        thr_y = py0 + ph - int(0.5 * ph)
        cv2.line(frame, (0, thr_y), (W, thr_y), (90, 90, 90), 1)
        cv2.putText(frame, "umbral 0.5", (W - 90, thr_y - 4), font, 0.35, (150, 150, 150), 1)
        if len(tl):
            m = (tl[:, 0] >= t0) & (tl[:, 0] <= t)
            seg = tl[m]
            for k in range(1, 4):
                pts = np.stack([(seg[:, 0] - t0) * px_per_s,
                                py0 + ph - seg[:, k + 1] * ph], 1).astype(np.int32)
                if len(pts) > 1:
                    cv2.polylines(frame, [pts], False, COLORS[CLS[k]], 2, cv2.LINE_AA)
        # cursor
        xc = int((t - t0) * px_per_s)
        cv2.line(frame, (xc, 40), (xc, py0 + ph), (255, 255, 255), 1)
        # leyenda
        lx = 12
        for k in range(1, 4):
            cv2.rectangle(frame, (lx, py0 + ph + 12), (lx + 14, py0 + ph + 26), COLORS[CLS[k]], -1)
            cv2.putText(frame, CLS[k], (lx + 20, py0 + ph + 24), font, 0.5, (230, 230, 230), 1,
                        cv2.LINE_AA)
            lx += 160
        # alerta activa (2 s después de una detección)
        recent = [d for d in dets if 0 <= t - d["t"] < 2.0]
        by = H - 70
        if recent:
            d = recent[-1]
            cv2.rectangle(frame, (0, by), (W, H), COLORS[d["evento"]], -1)
            cv2.putText(frame, f"ALERTA: {d['evento'].upper().replace('_', ' ')}  "
                        f"(confianza {d['confianza']:.2f})", (20, by + 45), font, 1.0,
                        (0, 0, 0), 2, cv2.LINE_AA)
        else:
            cv2.putText(frame, "Escuchando...", (20, by + 45), font, 0.9, (120, 120, 120), 2,
                        cv2.LINE_AA)
        n_ok = sum(1 for d in dets if d["t"] <= t)
        cv2.putText(frame, f"alertas emitidas: {n_ok}", (W - 230, by - 8), font, 0.5,
                    (200, 200, 200), 1, cv2.LINE_AA)
        vw.write(frame)
    vw.release()

    wav = os.path.join(tmp, "a.wav")
    sf.write(wav, x, SR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                    "-movflags", "+faststart", out_path], check=True)
    print("Video:", out_path)
