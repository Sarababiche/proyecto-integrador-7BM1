# Proyecto integrador — Detector acústico de eventos con inferencia en el borde

**Aplicaciones de IA en Sistemas Embebidos** · Grupo 7BM1 · Semestre 27/1
Ingeniería en Inteligencia Artificial · ESCOM-IPN

**Integrantes:** González Chamorro Fabio David · Leyva López Daniel ·
Pinales Quirino Evelyn Julyed · Sarabia Moreno Carlos Alfonso

---

Dispositivo que escucha con un micrófono y detecta **vidrio roto, ladridos y alarmas**. Usa una
CNN propia cuantizada a INT8 (54 KB) que corre **en el propio dispositivo** con ONNX Runtime,
sin enviar audio a la nube. Cuando detecta un evento, emite una alerta local y una notificación.

| Resultado | Valor |
|---|---|
| Exactitud por ventana (prueba) | 0.909 |
| Precisión / recall por evento (flujo continuo de 5 min, 27 eventos) | 0.80 / 0.59 |
| Latencia (log-mel + modelo) | 0.74 ms por ventana de 1 s |
| Tamaño del modelo INT8 | 54.1 KB |

## Contenido del repositorio

| Ruta | Qué es |
|---|---|
| [`proyecto-detector-acustico/`](proyecto-detector-acustico/) | Código, modelos, datos de prueba, resultados y documentación técnica. Su [README](proyecto-detector-acustico/README.md) trae los **pasos exactos para reproducir** |
| [`reporte/reporte_final.pdf`](reporte/reporte_final.pdf) | Reporte final (fuente en `reporte_final.md`, figuras en `reporte/figuras/`) |
| [`video/demo_respaldo.mp4`](video/demo_respaldo.mp4) | Video de respaldo de la demo (5 min, con audio) |
| [`bitacora.md`](bitacora.md) | Bitácora del equipo |

## Inicio rápido

```bash
cd proyecto-detector-acustico
pip install -r requirements.txt
python tests/test_logica.py
python src/main.py --source data/escenario_prueba.wav --truth data/escenario_prueba_verdad.csv
```

## Regenerar el PDF del reporte

```bash
cd reporte
pandoc reporte_final.md -o reporte_final.pdf --pdf-engine=xelatex --toc \
  -V geometry:"top=1.8cm,bottom=1.8cm,left=2.2cm,right=2.2cm,includeheadfoot" \
  -V fontsize=11pt -V mainfont="DejaVu Serif" -V linestretch=1.12 -V colorlinks=true \
  -H plantilla_encabezado.tex
```

## Uso de IA

Usamos IA generativa (Claude, de Anthropic) para generar la primera versión del código y de la
documentación. Todas las métricas se obtuvieron ejecutando el código. El detalle está en
[`proyecto-detector-acustico/docs/uso_de_ia.md`](proyecto-detector-acustico/docs/uso_de_ia.md) y
en la sección 7 del reporte.
