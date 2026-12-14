# Bitácora del proyecto

**Proyecto:** Detector acústico de eventos (vidrio roto, ladrido, alarma) con inferencia en el borde
**Materia:** Aplicaciones de IA en Sistemas Embebidos · Grupo 7BM1 · Semestre 27/1 · ESCOM-IPN

**Integrantes:**
- González Chamorro Fabio David
- Leyva López Daniel
- Pinales Quirino Evelyn Julyed
- Sarabia Moreno Carlos Alfonso

> Cada integrante cambia "Pendiente" por la fecha real y su resultado al terminar su tarea,
> y hace commit desde su propia cuenta. El historial de Git se revisa.

| Fecha | Integrante | Actividad | Resultado / evidencia | Problemas y decisiones |
|---|---|---|---|---|
| 2026-12-14 | Sarabia Moreno Carlos Alfonso | Implementación con apoyo de IA generativa (ver `proyecto-detector-acustico/docs/uso_de_ia.md`): dataset desde ESC-50, log-mel, CNN, entrenamiento, cuantización INT8, detector de flujo continuo, métricas, pruebas y video de la demo | `proyecto-detector-acustico/`, `reporte/reporte_final.pdf`, `video/demo_respaldo.mp4` | Con lotes balanceados 25/25/25/25 el modelo marcaba como evento el 20 % del fondo (aspiradora → alarma, lluvia → vidrio). Se cambió a 40 % de fondo por lote, mezcla de ruido más suave y selección del modelo por F1 macro. El umbral (0.5) se eligió en el escenario de validación; se descartó el suavizado porque diluía los vidrios cortos |
| 2026-12-14 | Sarabia Moreno Carlos Alfonso | Reparto de tareas de validación | Tareas asignadas en esta bitácora | Faltaban pruebas con micrófono real y mediciones en una segunda máquina |
| Pendiente | González Chamorro Fabio David | Crear el repositorio en GitHub, subir el código y correr `src/evaluate.py` en su equipo | Pendiente: tabla de métricas de una segunda máquina en `proyecto-detector-acustico/docs/resultados.md` | Pendiente |
| Pendiente | Pinales Quirino Evelyn Julyed | Probar con micrófono real (`--mic`): reproducir desde el celular sonidos de vidrio, ladridos y alarmas, y anotar aciertos y falsas alarmas | Pendiente: tabla de prueba con micrófono | Pendiente |
| Pendiente | Leyva López Daniel | Agregar una clase nueva de ESC-50 (por ejemplo `crying_baby`), reentrenar y comparar las métricas | Pendiente: commit con el cambio y tabla comparativa | Pendiente |
