# Dataset

## Origen

**ESC-50** (Piczak, 2015): 2000 clips de 5 s de sonidos ambientales en 50 clases, a 44.1 kHz,
etiquetados a mano y repartidos en 5 *folds*. Repositorio:
https://github.com/karolpiczak/ESC-50. Licencia: **CC BY-NC 3.0** (uso no comercial, que
incluye el académico). Las atribuciones de cada clip están en el archivo `LICENSE` de ESC-50.

> El dataset no viene en este repositorio porque pesa unos 770 MB. Se descarga con
> `git clone https://github.com/karolpiczak/ESC-50` y se procesa con `src/prepare_data.py`.

## Clases del dispositivo

| Clase | Clases de ESC-50 | Clips |
|---|---|---|
| `vidrio_roto` | glass_breaking | 40 |
| `ladrido` | dog | 40 |
| `alarma` | clock_alarm, siren | 80 |
| `fondo` | rain, footsteps, keyboard_typing, door_wood_knock, laughing, vacuum_cleaner, clock_tick, washing_machine, wind, can_opening, pouring_water, cat, clapping, coughing, car_horn, door_wood_creaks | 640 |

En la clase `fondo` se eligieron sonidos de casa y calle que pueden confundirse con los
eventos (negativos difíciles): golpes de puerta, aplausos o abrir una lata contra vidrio;
gato o risas contra ladrido; claxon o aspiradora contra alarma.

## Preprocesamiento y etiquetado

1. Se convierte a mono y se remuestrea a **16 kHz**.
2. Se corta en **ventanas de 1 s**. El salto es de 0.5 s, salvo en los eventos de
   entrenamiento, donde es de 0.25 s para tener más ejemplos de pocos clips.
3. **Etiqueta por ventana:** las ventanas de un clip de evento que tienen energía (menos de
   12 dB por debajo de la ventana más fuerte del clip y por encima de -50 dBFS) llevan la
   etiqueta del evento. Las ventanas silenciosas de esos clips se etiquetan como `fondo`.
4. **Características:** espectrograma log-mel de 40 bandas × 98 tramas (25 ms, salto de 10 ms,
   FFT de 512), normalizado con la media y la desviación del entrenamiento
   (`models/feature_stats.json`).

## Partición (por folds oficiales: no hay clips del mismo origen en dos particiones)

| Partición | Folds | fondo | vidrio_roto | ladrido | alarma |
|---|---|---|---|---|---|
| Entrenamiento | 1, 2, 3 | 3921 ventanas | 117 | 294 | 756 |
| Validación | 4 | 1220 | 28 | 58 | 134 |
| Prueba | 5 | 1226 | 17 | 56 | 141 |

(En la tabla se cuentan ventanas de 1 s; el detalle está en `data/resumen_dataset.md`.)

- **Entrenamiento:** para ajustar los pesos, con aumentación de datos (ganancia, desplazamiento
  y mezcla con fondo).
- **Validación:** para elegir la mejor época y el umbral de decisión.
- **Prueba:** solo para reportar resultados finales.

## Escenarios de flujo continuo

Para evaluar el dispositivo como funcionaría de verdad (audio continuo, no clips aislados),
`src/make_scenario.py` genera 5 minutos de audio con fondo continuo y 27 eventos insertados en
tiempos conocidos, a una SNR aleatoria de 5 a 20 dB:

| Escenario | Clips de origen | Uso |
|---|---|---|
| `data/escenario_val.wav` | fold 4 | Elegir el umbral |
| `data/escenario_prueba.wav` | fold 5 | Reportar la precisión y el recall por evento, y la demo |

Los tiempos reales y la SNR de cada evento quedan en `*_verdad.csv`.

## Limitaciones

1. **Hay pocos datos de eventos** (40 clips de vidrio en total). El vidrio roto es la clase más
   difícil.
2. Los clips de ESC-50 vienen de Freesound: la calidad del micrófono y la acústica de la sala
   son distintas a las de un micrófono barato en una casa. **Trabajo futuro:** grabar con el
   micrófono del dispositivo, hacer *fine-tuning* y comparar.
3. Los escenarios son mezclas sintéticas. Con micrófono real, la reverberación y la distancia
   cambian el resultado.
