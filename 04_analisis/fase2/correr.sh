#!/usr/bin/env bash
export LANG=C.UTF-8 LC_ALL=C.UTF-8
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$RAIZ/01_prediccion_fallas"
O="$RAIZ/resultados/analisis/fase2/corridas"; mkdir -p "$O"
run(){ # nombre red extra_params
 Rscript -e "rmarkdown::render('02_binomial_negativa.Rmd', output_file='$O/$1.html', params=list(red='$2', panel_path='../datos/prediccion/csv/panel_$2_2017-2025_imputado.csv.gz', out_dir='$O/$1' $3))" > $O/$1.log 2>&1 && echo "ok $1" || echo "FAIL $1"
}
run AP_final AP ""
run AS_final AS ""
run AP_e0_base AP ", efecto_empresa_anio=FALSE, excluir_anio_dudoso=FALSE, modelo_historial=FALSE, chequeo_splines=FALSE"
run AP_e1_dudoso AP ", efecto_empresa_anio=FALSE, excluir_anio_dudoso=TRUE, modelo_historial=FALSE, chequeo_splines=FALSE"
run AS_e0_base AS ", efecto_empresa_anio=FALSE, excluir_anio_dudoso=FALSE, modelo_historial=FALSE, chequeo_splines=FALSE"
run AS_e1_dudoso AS ", efecto_empresa_anio=FALSE, excluir_anio_dudoso=TRUE, modelo_historial=FALSE, chequeo_splines=FALSE"
run AS_desde2021 AS ", anio_min_train=2021, modelo_historial=FALSE, chequeo_splines=FALSE"
echo FIN
