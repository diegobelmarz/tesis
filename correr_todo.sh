#!/usr/bin/env bash
# =====================================================================================================================
# Corre la herramienta completa, en el orden del README.
#   bash correr_todo.sh                   bases de costos + modelo de costos + análisis de costos + dashboards (~10 min)
#                                         (la predicción usa los insumos de respaldo de datos/respaldo_prediccion)
#   bash correr_todo.sh --con-prediccion  además corre la predicción en R desde el panel (~20 min, ~6 GB de RAM)
# Cada paso deja su log en resultados/logs/. Si un paso falla, el script se detiene y muestra las últimas líneas.
# =====================================================================================================================
set -euo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
mkdir -p resultados/logs
paso() {  # paso <script.py>
  local log="resultados/logs/$(basename "$1" .py).log"
  echo "   $1"
  $PY "$1" > "$log" 2>&1 || { echo "FALLÓ $1"; tail -20 "$log"; exit 1; }
}
if [[ "${1:-}" == "--con-prediccion" ]]; then
  echo "== 01 Predicción de fallas (R)"
  bash 01_prediccion_fallas/correr_prediccion.sh
fi
echo "== 02 Base de costos"
if [[ -d datos/costos/series_siss_original ]]; then paso 02_base_costos/01_comparar_formatos.py; fi
paso 02_base_costos/02_obras_pr032.py
paso 02_base_costos/03_series_siss.py
paso 02_base_costos/04_construir_bd.py
echo "== 03 Modelo de costos"
paso 03_modelo_costos/00_observado.py
paso 02_base_costos/05_bbdd_completa.py     # la base completa incluye insumos de 03.0 (largo de tramos y θ)
for s in 01_escenarios 02_costos 03_equilibrio 04_rentabilidad 05_colapso 06_proyeccion_externa 07_exportar_dashboards 08_costos_evitados 09_sensibilidades; do
  paso 03_modelo_costos/$s.py
done
echo "== 04 Análisis de costos y teleinspección"
paso 04_analisis/fase7_costos/fase7.py
paso 04_analisis/teleinspeccion/itv.py
echo "Listo. Resultados en resultados/; base de costos en db/."
echo "Dashboards: streamlit run 05_dashboards/local/app_costos.py | streamlit run 05_dashboards/local/app_prediccion.py"
