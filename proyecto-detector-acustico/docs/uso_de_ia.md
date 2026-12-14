# Uso de IA generativa (declaración)

Conforme a la regla del curso ("permitido y declarado"):

| Herramienta | Para qué se usó | Qué revisamos o modificamos nosotros |
|---|---|---|
| Claude (Anthropic) | Generar la primera versión del código (`src/`, `tests/`), los scripts de entrenamiento, exportación y cuantización, y la redacción de la documentación | Correr cada script, verificar las métricas ejecutándolas, ajustar los parámetros (umbral, suavizado, proporción de fondo por lote) |

El modelo es **propio**: lo entrenamos desde cero con ESC-50. No es un modelo preentrenado
de terceros.

**Regla de oro:** cada integrante debe poder explicar en vivo y modificar:
- qué es un espectrograma log-mel y por qué se usa en lugar del audio crudo (`features.py`);
- por qué los lotes llevan 40 % de fondo y para qué sirve la aumentación (`train.py`);
- qué hace la cuantización estática INT8 y la calibración (`export_model.py`);
- la compuerta de silencio, el suavizado, el umbral y el periodo refractario (`classifier.py`);
- cómo se miden la exactitud, la latencia y la memoria (`evaluate.py`), y cómo se miden la
  precisión y el recall por evento (`main.py`).

Ejercicios para practicar las modificaciones en vivo: cambiar el umbral (`--threshold 0.8`) y
ver cómo bajan las falsas alarmas y el recall; quitar una clase de la acción; cambiar el
periodo refractario; agregar una clase nueva de ESC-50 (por ejemplo `crying_baby`) en
`prepare_data.py` y reentrenar.
