#!/usr/bin/env bash
# Modelos de supervivencia (Weibull PH y Random Survival Forest con 150.000 episodios) para la Fase 3.
# Reconstruido: el correr.sh original no estaba en los archivos; requiere haber corrido fase2c/correr.sh.
export LANG=C.UTF-8 LC_ALL=C.UTF-8
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$RAIZ/01_prediccion_fallas"
O="$RAIZ/resultados/analisis/fase3/corridas"; N="$RAIZ/resultados/analisis/fase2c/corridas"; mkdir -p "$O"
for red in AP AS; do
  Rscript 03_supervivencia.R $red ../datos/prediccion/csv/panel_${red}_2017-2025_imputado.csv.gz "$N/${red}_final/$red/anios_instalacion_relleno.csv" "$O/$red" 150000 > "$O/$red.log" 2>&1 && echo "ok $red" || echo "FAIL $red"
done
