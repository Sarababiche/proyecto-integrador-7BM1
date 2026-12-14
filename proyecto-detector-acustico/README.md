# Detector acústico de eventos con inferencia en el borde

Proyecto integrador · **Aplicaciones de IA en Sistemas Embebidos** · Grupo 7BM1 · Semestre 27/1
Ingeniería en Inteligencia Artificial · ESCOM-IPN

**Integrantes:** González Chamorro Fabio David · Leyva López Daniel ·
Pinales Quirino Evelyn Julyed · Sarabia Moreno Carlos Alfonso

---

## Qué hace

Dispositivo (tema 8: *detector acústico de eventos con micrófono*) que:

1. **Escucha** con un micrófono a 16 kHz. En esta entrega, un audio continuo de 5 minutos
   simula el micrófono.
2. Cada 0.5 s toma el último segundo de audio, calcula su **espectrograma log-mel** y ejecuta
   una **CNN propia cuantizada a INT8** con ONNX Runtime **en el propio dispositivo**.
3. Clasifica en **vidrio roto, ladrido, alarma o fondo**.
4. **Actúa:** cuando detecta un evento lanza una **alerta** (buzzer o LED en la Pi; mensaje en
   la simulación), la registra en CSV y emite una **notificación** JSON. El audio nunca sale
   del dispositivo.

> **Nota sobre el hardware:** esta entrega es una **simulación en PC** (sin Raspberry Pi
> física). El código es el mismo que correría en la Pi; los pasos para desplegarlo están en
> la sección *Despliegue en Raspberry Pi*.

El diagrama de bloques y las conexiones están en [`docs/arquitectura.md`](docs/arquitectura.md).

## Resultados principales

| | FP32 | **INT8 (desplegado)** |
|---|---|---|
| Tamaño del modelo | 157.8 KB | **54.1 KB** |
| Exactitud por ventana (prueba, 1440 ventanas) | 0.904 | **0.909** |
| Exactitud balanceada | 0.876 | **0.876** |
| Latencia log-mel + modelo (media, 1 hilo, PC x86) | 0.68 ms | **0.74 ms** |
| RAM de la sesión | 13.3 MB | **13.2 MB** |

**Flujo continuo** (escenario de prueba de 5 min con 27 eventos y SNR de 5 a 20 dB):
**16/27 eventos detectados, 4 falsas alarmas → precisión 0.80, recall 0.59, F1 0.68**.

Detalle, matriz de confusión y análisis (incluida la debilidad con vidrios cortos) en
[`docs/resultados.md`](docs/resultados.md).

## Estructura

```
├── src/
│   ├── features.py        # log-mel en NumPy (el mismo código para entrenar y para inferir)
│   ├── prepare_data.py    # ESC-50 → 4 clases, partición por folds
│   ├── model.py           # CNN pequeña (39 796 parámetros)
│   ├── train.py           # entrenamiento con aumentación de datos (en la PC)
│   ├── export_model.py    # PyTorch → ONNX FP32 → INT8 (cuantización estática)
│   ├── classifier.py      # inferencia + lógica de detección (compuerta, umbral, refractario)
│   ├── main.py            # programa del dispositivo: micrófono o WAV → alerta y notificación
│   ├── make_scenario.py   # genera audio continuo de prueba con eventos conocidos
│   ├── sweep_threshold.py # elige el umbral con el escenario de validación
│   ├── evaluate.py        # mediciones: exactitud, latencia, memoria
│   └── render_video.py    # video de respaldo de la demo
├── models/                # audio_cnn.pt, audio_cnn_fp32.onnx, audio_cnn_int8.onnx, feature_stats.json
├── data/                  # escenarios de validación y prueba (.wav + verdad .csv), resumen del dataset
├── results/               # métricas, barrido de umbral, detecciones, notificaciones, entrenamiento
├── tests/test_logica.py   # pruebas unitarias
└── docs/                  # arquitectura, dataset, resultados, bitácora, uso de IA
```

## Reproducir paso a paso (Python 3.10 o mayor)

### A. Solo la demo y las mediciones (con los modelos ya incluidos)

```bash
git clone <URL-DEL-REPO> detector-acustico && cd detector-acustico
python -m venv .venv
# Windows:  .venv\Scripts\activate      Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt

python tests/test_logica.py                     # pruebas unitarias

# Demo: escucha el escenario de prueba y lanza alertas
python src/main.py --source data/escenario_prueba.wav --truth data/escenario_prueba_verdad.csv
#   --realtime  procesa al ritmo real (0.5 s por paso)
#   --video results/demo.mp4  genera el video (requiere opencv-python y ffmpeg)
#   --mic       usa el micrófono real (pip install sounddevice)
```

Salidas: `results/resumen_demo.json` (latencias, RAM, precisión y recall por evento),
`results/detecciones.csv`, `results/notificaciones.jsonl` (lo que iría a la nube) y
`results/probabilidades.csv`.

### B. Todo desde cero (dataset → entrenamiento → cuantización → mediciones)

```bash
pip install -r requirements-train.txt
git clone https://github.com/karolpiczak/ESC-50 ../ESC-50          # ~770 MB

python src/prepare_data.py --esc50 ../ESC-50 --out data             # ~10 s
python src/train.py --epochs 40                                     # ~6 min en CPU
python src/export_model.py                                          # ONNX FP32 + INT8
python src/make_scenario.py --esc50 ../ESC-50 --fold 4 --name escenario_val --seed 2 --dur 300
python src/make_scenario.py --esc50 ../ESC-50 --fold 5 --name escenario_prueba --seed 1 --dur 300
python src/sweep_threshold.py --scenario data/escenario_val         # elegir umbral (validación)
python src/evaluate.py                                              # métricas por ventana
python src/main.py --source data/escenario_prueba.wav --truth data/escenario_prueba_verdad.csv
```

Al reentrenar pueden salir números ligeramente distintos: el resultado depende de la semilla
(`--seed`) y de la versión de PyTorch.

## Despliegue en Raspberry Pi (cuando se tenga el hardware)

Probado solo en simulación; pasos para una Raspberry Pi 4/5 con Raspberry Pi OS de 64 bits y
un micrófono USB:

```bash
sudo apt update && sudo apt install -y python3-venv libportaudio2
git clone <URL-DEL-REPO> detector-acustico && cd detector-acustico
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt sounddevice
python -c "import sounddevice as sd; print(sd.query_devices())"   # ver índice del micrófono
python src/main.py --mic --device <índice>
python src/evaluate.py                                             # medir en la Pi
```

- Para el buzzer o el LED, agregar `gpiozero.Buzzer(17).beep(0.2, 0.2, n=3)` en el bloque de
  ACCIÓN de `main.py`.
- Seguridad eléctrica: fuente oficial de 5 V 3 A; el micrófono I2S INMP441 va a **3.3 V**.

## Documentación

- [Arquitectura y conexiones](docs/arquitectura.md)
- [Dataset](docs/dataset.md)
- [Resultados y análisis](docs/resultados.md)
- [Bitácora](../bitacora.md)
- [Reporte final (PDF)](../reporte/reporte_final.pdf)
- [Declaración de uso de IA](docs/uso_de_ia.md)

## Créditos y licencias

- ESC-50: K. J. Piczak, *ESC: Dataset for Environmental Sound Classification*, ACM MM 2015.
  CC BY-NC 3.0. Los escenarios de audio de `data/` son mezclas de clips de ESC-50 y
  conservan esa licencia (uso no comercial).
