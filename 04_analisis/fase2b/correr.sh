#!/usr/bin/env bash
export LANG=C.UTF-8 LC_ALL=C.UTF-8
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$RAIZ/01_prediccion_fallas"
O="$RAIZ/resultados/analisis/fase2b/corridas"; mkdir -p "$O"
run(){ Rscript -e "rmarkdown::render('02_binomial_negativa.Rmd', output_file='$O/$1.html', params=list(red='$2', panel_path='../datos/prediccion/csv/panel_$2_2017-2025_imputado.csv.gz', out_dir='$O/$1', modelo_historial=FALSE, chequeo_splines=FALSE $3))" > $O/$1.log 2>&1 && echo "ok $1" || echo "FAIL $1"; }
run AP_excluir AP ""
run AP_covariable AP ", excluir_anio_dudoso=FALSE, dudoso_como_covariable=TRUE"
run AS_excluir_2017 AS ""
run AS_covariable_2017 AS ", excluir_anio_dudoso=FALSE, dudoso_como_covariable=TRUE"
run AS_excluir_2021 AS ", anio_min_train=2021"
run AS_covariable_2021 AS ", excluir_anio_dudoso=FALSE, dudoso_como_covariable=TRUE, anio_min_train=2021"
echo FIN
