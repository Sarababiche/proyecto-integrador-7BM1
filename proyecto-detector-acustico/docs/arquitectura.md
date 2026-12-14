# Arquitectura del dispositivo

## Diagrama de bloques

```mermaid
flowchart LR
    subgraph Borde["Dispositivo en el borde (Raspberry Pi + micrófono USB · en esta entrega: PC que lo simula)"]
        MIC["Micrófono<br/>16 kHz mono<br/>(o WAV de escenario)"] --> BUF["Búfer circular<br/>1 s, avanza 0.5 s"]
        BUF --> GATE{"¿Energía ><br/>-55 dBFS?"}
        GATE -- no --> SIL["Silencio:<br/>no se ejecuta el modelo"]
        GATE -- sí --> MEL["Log-mel NumPy<br/>40 bandas × 98 tramas"]
        MEL --> CNN["CNN INT8<br/>ONNX Runtime<br/>~40 mil parámetros"]
        CNN --> DEC["Decisión<br/>umbral 0.5<br/>refractario 3 s"]
        DEC --> ACT["Acción local<br/>buzzer/LED GPIO<br/>registro CSV"]
    end
    DEC -- "solo el evento en JSON<br/>(nunca audio)" --> NUBE["Nube opcional<br/>MQTT / Telegram"]
    PC["PC de desarrollo<br/>entrenamiento + cuantización"] -. "archivo .onnx" .-> CNN
```

El audio **nunca sale del dispositivo**. Solo se envía el evento detectado (clase, hora y
confianza), lo que protege la privacidad de las personas que están cerca del micrófono.
En esta entrega la notificación se simula escribiendo `results/notificaciones.jsonl`.

## Módulos de software

| Archivo | Responsabilidad |
|---|---|
| `src/features.py` | Log-mel en NumPy, el mismo código para entrenar y para inferir |
| `src/prepare_data.py` | Arma el dataset de 4 clases desde ESC-50 y lo parte por folds |
| `src/model.py` | Definición de la CNN pequeña |
| `src/train.py` | Entrenamiento con muestreo controlado por clase y aumentación de datos (en la PC) |
| `src/export_model.py` | De PyTorch a ONNX FP32 y cuantización estática INT8 |
| `src/classifier.py` | Inferencia con ONNX Runtime + `EventDetector` (compuerta de silencio, suavizado, umbral, periodo refractario) |
| `src/main.py` | Ciclo del dispositivo: micrófono o WAV → detección → acción y notificación |
| `src/make_scenario.py` | Genera un audio continuo de prueba con eventos en tiempos conocidos |
| `src/evaluate.py` | Mide exactitud, latencia y memoria |
| `src/render_video.py` | Genera el video de respaldo de la demo |

## Conexiones físicas (para el despliegue real)

Esta entrega es una simulación en PC, así que no hay hardware armado. Para pasarla a
una Raspberry Pi:

| Elemento | Conexión |
|---|---|
| Micrófono USB (recomendado) | Cualquier puerto USB; se usa con `--mic` |
| Micrófono I2S INMP441 (alternativa) | VDD→3.3 V (pin 1), GND→GND (pin 6), SCK→GPIO18 (pin 12), WS→GPIO19 (pin 35), SD→GPIO20 (pin 38), L/R→GND |
| Buzzer activo de 5 V (acción) | GPIO17 (pin 11) → base de un transistor 2N2222 con resistencia de 1 kΩ; buzzer entre 5 V y colector; emisor a GND |
| LED de alerta | GPIO27 (pin 13) → 330 Ω → LED → GND |
| Alimentación | Fuente oficial de 5 V 3 A (Pi 4). Verificar la polaridad y el voltaje antes de energizar |

**Nota:** el INMP441 funciona a **3.3 V**. Conectarlo a 5 V lo daña.

## Ciclo de vida de una ventana

1. Llegan 0.5 s nuevos de audio (8000 muestras) y se agregan al búfer de 1 s.
2. Si la energía RMS es menor a -55 dBFS, la ventana se marca como fondo **sin ejecutar el
   modelo**.
3. Si no, se calcula el log-mel (40×98), se normaliza y se ejecuta la CNN INT8, que devuelve 4
   probabilidades.
4. Si una clase de evento llega a 0.5 o más y no se notificó en los últimos 3 s, se dispara
   la acción. El umbral se eligió con el escenario de validación. El suavizado (promediar
   varias ventanas) se probó y se descartó, porque diluía los eventos cortos.
