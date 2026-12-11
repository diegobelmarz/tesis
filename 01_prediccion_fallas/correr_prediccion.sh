#!/usr/bin/env bash
# =====================================================================================================================
# Paso 01 completo — Predicción de fallas, del panel a los insumos del modelo de costos.
#
#   01_preparar_panel.py       revisa el contrato de datos del panel y lo deja en csv.gz para R
#   02_binomial_negativa.Rmd   binomial negativa por cohorte (empresa × material × diámetro) con la edad; λ por edad
#   03_supervivencia.R         Weibull PH: forma k por material (la uso para acotar λ fuera de la edad observada)
#   04_insumos_lcc.R           piso de envejecimiento + acotamiento -> insumos del modelo de costos
#                              (curva base con piso 0,87 % y sensibilidades con piso 0,5 % y 1,4 %)
#
# Uso (desde la raíz del repositorio):   bash 01_prediccion_fallas/correr_prediccion.sh [N_RSF=0]
#   N_RSF > 0 agrega el Random Survival Forest con esa cantidad de episodios (solo para el benchmark del informe).
# Tiempo: ~20 minutos y ~6 GB de RAM (corre una red a la vez; AP es la más pesada).
# Cada paso deja su log en resultados/prediccion/*.log: si algo falla, ahí está el detalle.
# =====================================================================================================================
set -euo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
PY=${PYTHON:-python3}
N_RSF=${1:-0}
VENTANA=$($PY -c "import sys; sys.path.insert(0, '$RAIZ'); import config; print(config.VENTANA)")
R="$RAIZ/resultados/prediccion"; mkdir -p "$R"

echo "== 01.1 Revisar y preparar el panel ($VENTANA)"
$PY "$RAIZ/01_prediccion_fallas/01_preparar_panel.py"

cd "$RAIZ/01_prediccion_fallas"
for red in AP AS; do
  PANEL="$RAIZ/datos/prediccion/csv/panel_${red}_${VENTANA}_imputado.csv.gz"
  echo "== 01.2 $red: binomial negativa (~8 min en AP)"
  Rscript -e "rmarkdown::render('02_binomial_negativa.Rmd', output_file='$R/modelo_nb_$red.html', params=list(red='$red', panel_path='$PANEL', out_dir='$R/nb'))" > "$R/nb_$red.log" 2>&1 \
    || { echo "FALLÓ la binomial negativa de $red; ver $R/nb_$red.log"; exit 1; }
  echo "== 01.3 $red: supervivencia (Weibull; RSF con $N_RSF episodios)"
  Rscript 03_supervivencia.R $red "$PANEL" "$R/nb/$red/anios_instalacion_relleno.csv" "$R/supervivencia/$red" $N_RSF > "$R/supervivencia_$red.log" 2>&1 \
    || { echo "FALLÓ supervivencia de $red; ver $R/supervivencia_$red.log"; exit 1; }
  echo "== 01.4 $red: insumos del modelo de costos (piso 0,87 %, 0,5 % y 1,4 %)"
  Rscript 04_insumos_lcc.R $red "$R/nb/$red" "$R/supervivencia/$red/weibull_forma.csv" "$R/insumos_lcc" 0.87 > "$R/insumos_$red.log" 2>&1
  for p in 0.5 1.4; do
    Rscript 04_insumos_lcc.R $red "$R/nb/$red" "$R/supervivencia/$red/weibull_forma.csv" "$R/insumos_lcc_piso$p" $p > "$R/insumos_piso${p}_$red.log" 2>&1
  done
done
echo "Listo: insumos en $R/insumos_lcc*. El modelo de costos los usa en vez del respaldo de datos/respaldo_prediccion."
