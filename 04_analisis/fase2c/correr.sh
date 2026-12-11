#!/usr/bin/env bash
# Versión final de la binomial negativa (AP y AS) para las tablas de las fases 3 a 5.
# Reconstruido: el correr.sh original no estaba en los archivos; usa los parámetros por defecto del Rmd (versión final).
export LANG=C.UTF-8 LC_ALL=C.UTF-8
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$RAIZ/01_prediccion_fallas"
O="$RAIZ/resultados/analisis/fase2c/corridas"; mkdir -p "$O"
for red in AP AS; do
  Rscript -e "rmarkdown::render('02_binomial_negativa.Rmd', output_file='$O/${red}_final.html', params=list(red='$red', panel_path='../datos/prediccion/csv/panel_${red}_2017-2025_imputado.csv.gz', out_dir='$O/${red}_final'))" > "$O/${red}_final.log" 2>&1 && echo "ok ${red}_final" || echo "FAIL ${red}_final"
done
