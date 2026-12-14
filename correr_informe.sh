#!/usr/bin/env bash
# =====================================================================================================================
# Regenera las tablas y figuras del informe y las junta en resultados/informe/, con el número que llevan en el informe.
#
# Uso (desde la raíz del repositorio, en la terminal de VS Code; en Windows, con Git Bash):
#   bash correr_informe.sh               modo rápido, ~15 min, solo Python
#   bash correr_informe.sh --completo    agrega las corridas en R (predicción, variantes de la binomial negativa,
#                                        Weibull, Random Survival Forest, benchmark): varias horas y ~6 GB de RAM
#
# El modo rápido usa la predicción de respaldo (datos/respaldo_prediccion, idéntica a la última corrida completa) y
# genera todo el capítulo 7 salvo la Tabla 7.3, y los anexos salvo los que salen de las corridas largas
# (Tablas E.1-E.3, F.1-F.5, Figuras F.1-F.2). El detalle de cada tabla y figura está en docs/10_mapa_informe.md.
# Cada paso deja su log en resultados/informe_logs/. Si un paso falla, el resto sigue y al final se listan los fallos.
# =====================================================================================================================
set -uo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONIOENCODING=utf-8
RAIZ="$(cd "$(dirname "$0")" && pwd)"; cd "$RAIZ"
export TESIS_ROOT="$RAIZ"
PY=${PYTHON:-python3}; command -v "$PY" >/dev/null || PY=python
COMPLETO=0; [[ "${1:-}" == "--completo" ]] && COMPLETO=1
LOG="$RAIZ/resultados/informe_logs"; mkdir -p "$LOG"
FALLOS=()
inicio=$(date +%s)

paso() {  # paso <nombre> <comando...>
  local nombre="$1"; shift
  local t0=$(date +%s)
  printf "   %-58s" "$nombre"
  if "$@" > "$LOG/${nombre//[\/ ]/_}.log" 2>&1; then
    printf "ok (%ss)\n" $(( $(date +%s) - t0 ))
  else
    printf "FALLÓ (ver resultados/informe_logs/%s.log)\n" "${nombre//[\/ ]/_}"; FALLOS+=("$nombre")
  fi
}

PANEL() { echo "datos/prediccion/csv/panel_$1_2017-2025_imputado.csv.gz"; }

if [[ ! -f "$(PANEL AP)" || ! -f "$(PANEL AS)" ]]; then
  echo "== Panel en csv.gz (lo leen la cadena en R y dos verificaciones; solo la primera vez)"
  paso preparar_panel $PY 01_prediccion_fallas/01_preparar_panel.py
fi

if [[ $COMPLETO == 1 ]]; then
  echo "== 0. Predicción en R (binomial negativa, Weibull, insumos del modelo de costos; ~20 min)"
  paso prediccion bash 01_prediccion_fallas/correr_prediccion.sh
fi

echo "== Cap. 7.1 y Anexo C: calidad de los datos"
paso fase0 $PY 04_analisis/fase0/fase0.py

echo "== Cap. 7.2 y Anexo D: diagnóstico de la red"
paso fase1 $PY 04_analisis/fase1/fase1.py
paso fase6_verificaciones $PY 04_analisis/fase6/verificaciones.py

if [[ $COMPLETO == 1 ]]; then
  echo "== Anexo E: variantes de la binomial negativa (~2 h)"
  paso fase2_corridas bash 04_analisis/fase2/correr.sh
  paso fase2 $PY 04_analisis/fase2/fase2.py
  paso fase2b_corridas bash 04_analisis/fase2b/correr.sh
  paso fase2b $PY 04_analisis/fase2b/fase2b.py
  paso fase2c_corridas bash 04_analisis/fase2c/correr.sh
fi

echo "== Cap. 7.3 y Anexo E: binomial negativa final"
paso fase6_version_final $PY 04_analisis/fase6/version_final.py
paso fase6_pvc_diametro $PY 04_analisis/fase6/pvc_diametro.py
paso fase6_pendiente_por_empresa $PY 04_analisis/fase6/pendiente_por_empresa.py

if [[ $COMPLETO == 1 ]]; then
  echo "== Cap. 7.4 y Anexo F: comparación de modelos (Weibull y Random Survival Forest: ~2 h por red)"
  paso fase3_corridas bash 04_analisis/fase3/correr.sh
  paso fase3 $PY 04_analisis/fase3/fase3.py
  mkdir -p resultados/analisis/fase4
  for red in AP AS; do
    paso "fase4_mapa_id_$red" Rscript 04_analisis/fase4/mapa_id.R $red "$(PANEL $red)" "resultados/analisis/fase4/mapa_id_$red.csv.gz"
  done
  paso fase4 $PY 04_analisis/fase4/fase4.py
  paso fase4_bootstrap $PY 04_analisis/fase4/fase4_bootstrap.py
  if ls datos/prediccion/opcionales/panel_AP_*.parquet >/dev/null 2>&1 && $PY -c "import xgboost" 2>/dev/null; then
    for red in AP AS; do
      N="resultados/analisis/fase2c/corridas/${red}_final/$red"; O="resultados/analisis/fase6/xgb/$red"; mkdir -p "$O"
      paso "fase6_xgb_$red" $PY 04_analisis/fase6/xgb_benchmark.py $red "$N" "$O"
      paso "fase6_xgb_sin_xy_$red" $PY 04_analisis/fase6/xgb_sin_xy.py $red "$N" "$O"
    done
    paso fase6_benchmark $PY 04_analisis/fase6/benchmark.py
    paso fase6_comparar_sin_xy $PY 04_analisis/fase6/comparar_sin_xy.py
    paso fase6_cifras_finales $PY 04_analisis/fase6/cifras_finales.py
  else
    echo "   (sin XGBoost o sin el panel con coordenadas en datos/prediccion/opcionales/: se omite el benchmark,"
    echo "    que produce la Tabla 7.3 y las Tablas F.1-F.4 y Figuras F.1-F.2; ver docs/10_mapa_informe.md)"
  fi
  paso fase5_exportar Rscript 04_analisis/fase5/fase5_exportar.R
fi

echo "== Cap. 7.5 y Anexo F: proyección sin reposición y piso de crecimiento"
paso fase5 $PY 04_analisis/fase5/fase5.py
paso fase6_sensibilidad_piso $PY 04_analisis/fase6/sensibilidad_piso.py

echo "== Cap. 7.6 en adelante y Anexo G: modelo de costos, colapso, teleinspección (~10 min)"
paso correr_todo bash correr_todo.sh

echo "== Tablas y figuras con la numeración del informe"
$PY 04_analisis/armar_informe.py

echo
echo "Tiempo total: $(( ($(date +%s) - inicio) / 60 )) min."
if (( ${#FALLOS[@]} )); then
  echo "Pasos que fallaron: ${FALLOS[*]}"; exit 1
fi
echo "Listo. Abre resultados/informe/LEEME.md para ver cada tabla y figura con su número."
