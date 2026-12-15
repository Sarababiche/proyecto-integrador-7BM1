# datos/

Guarda aquí las salidas en texto (copiadas del Monitor Serie y de `size`):

| Archivo | Origen |
|---|---|
| `listado1_plataforma.txt` | Monitor Serie, Listado 1 |
| `listado2a_const.txt`, `listado2b_data.txt`, `listado2c_bss.txt` | Monitor Serie, Listado 2 (MEMORY_TEST 1/2/3) |
| `size_listado1.txt`, `size_listado2a.txt`, `size_listado2b.txt`, `size_listado2c.txt` | `./extraer_secciones.sh <archivo.elf> > size_...txt` |
| `wokwi_superlazo_modo1_fragmento.txt`, `..._modo2_...`, `..._modo3_...` | Monitor Serie de Wokwi, superlazo (modos 1/2/3) |
| `periodo_led.py` | Calcula el periodo del LED con `IMPRIMIR_CAMBIOS 1` |
| `listado4_mac.txt` | Monitor Serie, Listado 4 |
| `benchmark_mac.csv` | `python parsear_benchmark.py listado4_mac.txt benchmark_mac.csv` |
