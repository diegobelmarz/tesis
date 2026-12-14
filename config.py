"""
config.py — Rutas y parámetros de todo el proyecto.

Es el único archivo que hay que tocar para correr el proyecto en otro computador o con datos de un año nuevo.
Todos los scripts (Python y los .sh que lanzan R) leen de aquí; ninguno tiene rutas absolutas.

Para actualizar con un año nuevo de datos (ver docs/04_actualizacion_anual.md):
  1. dejar el panel nuevo en datos/prediccion/ con el mismo formato (docs/02_bd_prediccion.md);
  2. cambiar ANIO_FIN_PANEL (y, si cambió, ANIO_INICIO_PANEL);
  3. dejar el PR032001 y las series SISS nuevas en datos/costos/;
  4. correr los pasos en orden (README.md).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# =====================================================================================================================
# 1. Ventana de datos
# =====================================================================================================================
ANIO_INICIO_PANEL = 2017          # primer año del registro de fallas PR013 que uso
ANIO_FIN_PANEL = 2025             # último año con fallas observadas; es también el año de validación del modelo
ANIO_BASE = ANIO_FIN_PANEL        # la red de partida de la proyección es la vigente al cierre de este año
VENTANA = f"{ANIO_INICIO_PANEL}-{ANIO_FIN_PANEL}"
EMPRESAS = ["Aguas Andinas", "Essbio", "Esval", "Suralis", "Aguas del Valle"]
REDES = ["AP", "AS"]              # AP = agua potable (redes de distribución); AS = aguas servidas (redes de recolección)

# =====================================================================================================================
# 2. Base de datos de predicción (entrada del paso 01)
# =====================================================================================================================
DATOS = ROOT / "datos"
D_PRED = DATOS / "prediccion"
PANEL = {r: D_PRED / f"panel_{r}_{VENTANA}_imputado.parquet" for r in REDES}       # una fila por tubo y año
AUDITORIA = {r: D_PRED / f"auditoria_fallas_{r}_imputado.csv" for r in REDES}       # qué fallas entraron al panel y por qué no
PANEL_CSV = {r: D_PRED / "csv" / f"panel_{r}_{VENTANA}_imputado.csv.gz" for r in REDES}  # copia que lee R (la genera 01_preparar_panel.py)
# Opcionales: solo los usan análisis puntuales del capítulo de datos (04_analisis). Si no están, esos análisis se saltan.
ASIGNACION = {r: D_PRED / "opcionales" / f"asignacion_{r}.parquet" for r in REDES}  # cruce falla-tramo con su método
PANEL_SIN_IMPUTAR = {r: D_PRED / "opcionales" / f"panel_{r}_{VENTANA}.parquet" for r in REDES}  # con coordenadas, para XGBoost

# =====================================================================================================================
# 3. Base de datos de costos (entrada del paso 02)
# =====================================================================================================================
D_COSTOS = DATOS / "costos"
PR032 = D_COSTOS / f"PR032001_{VENTANA}.xlsx"           # autocontrol de planes de desarrollo: obras ejecutadas (CAPEX)
SERIES_SISS = D_COSTOS / "series_siss"                   # series de datos SISS, "Formato Actual" (una fila por concesionaria vigente)
SERIES_SISS_ORIGINAL = D_COSTOS / "series_siss_original"  # las mismas series en "Formato Original" (una fila por razón social)
TELEINSPECCION = DATOS / "complementarios" / "teleinspeccion" / "Compilado_final_ITV_Ano3.xlsx"
PROYECCION_EXTERNA = DATOS / "proyeccion_externa"         # proyecciones de fallas de otros modelos (formato estándar)

# =====================================================================================================================
# 4. Salidas
# =====================================================================================================================
RES = ROOT / "resultados"
RES_PRED = RES / "prediccion"          # salida de 01_prediccion_fallas (modelos en R)
RES_COSTOS = RES / "costos"            # salidas intermedias de 02_base_costos
RES_MODELO = RES / "modelo"            # salidas de 03_modelo_costos
RES_ANALISIS = RES / "analisis"        # tablas y figuras de las fases del informe (04_analisis)
DB = ROOT / "db"
BD_COSTOS = DB / "costos.sqlite"       # base de costos que lee el modelo (y edita el dashboard local)
BD_COSTOS_XLSX = DB / "costos.xlsx"
BBDD_COMPLETA = DB / "bbdd_costos_v1"  # base completa en tres capas (.xlsx y .sqlite), la que se entrega a la SISS
DASH = ROOT / "05_dashboards"

# Insumos del modelo de costos que entrega la predicción. Si no se corrió R en este computador,
# el modelo usa la copia de respaldo de datos/respaldo_prediccion (idéntica a la última corrida completa).
INSUMOS = {"base": RES_PRED / "insumos_lcc", "piso0.5": RES_PRED / "insumos_lcc_piso0.5", "piso1.4": RES_PRED / "insumos_lcc_piso1.4"}
RESPALDO = DATOS / "respaldo_prediccion"


def insumos(curva="base"):
    """Carpeta con lambda_age.csv, edad_inicial.csv y cohortes_info.csv de una curva de falla."""
    p = INSUMOS[curva]
    return p if (p / "AP" / "lambda_age.csv").exists() else RESPALDO / p.name


def pred():
    """Carpeta de la predicción en R (nb/, supervivencia/, insumos_lcc*/). Si la predicción no se ha corrido en este
    equipo, la copia de respaldo de datos/respaldo_prediccion, que trae los archivos chicos que usan los análisis."""
    return RES_PRED if (RES_PRED / "nb" / "AP" / "coeficientes_nb.csv").exists() else RESPALDO


def metricas_nb(red):
    """metricas_ajuste.csv de la binomial negativa (de ahí sale θ). Misma lógica de respaldo."""
    p = RES_PRED / "nb" / red / "metricas_ajuste.csv"
    return p if p.exists() else RESPALDO / "nb" / red / "metricas_ajuste.csv"


# =====================================================================================================================
# 5. Parámetros del modelo de costos (justificación en docs/05_supuestos.md)
# =====================================================================================================================
R_DESCUENTO = 0.07     # tasa real; es el piso de la tasa de costo de capital del DFL MOP 70/88, art. 5
HORIZONTES = [35, 50, 75]  # 35: horizonte mínimo del costo total de largo plazo de la empresa modelo (DFL 70, art. 4);
                           # 50 y 75: para ver el colapso, que con 35 años todavía no aparece
T_PROYECCION = max(HORIZONTES)
H_DP = 150             # horizonte interno de la optimización (evita el "efecto fin de horizonte": no reponer al final)
VIDA_UTIL = 75         # vida útil de redes del modelo tarifario (1/75 = 1,33 % anual)
VIDA_CONTABLE = 75     # depreciación lineal de la reposición adicional en la rentabilidad proyectada
UF_2025 = 39269.69     # $ por UF al 1-7-2025 (SII)
UF_POR_UTA = 21.0      # UTA de diciembre de 2025 ($834.504) expresada en UF

# Umbrales del criterio de colapso B (financiero). Fuentes en docs/07_modelo_costos.md.
ROA_PISO_LEGAL = 0.07          # tasa mínima de costo de capital del DFL 70 (art. 5): lo que la tarifa promete a la empresa modelo
COSTO_CAPITAL_INTERNACIONAL = 0.042  # WACC real del agua regulada en el Reino Unido (CMA, PR24, marzo 2026): alternativa del inversionista
COSTO_CAPITAL_INTERNACIONAL_SENS = [0.0397, 0.0493]  # Ofwat PR24 (real) y Damodaran, agua EE.UU. ene-2026 (nominal USD)
TASA_IMPUESTO = 0.27           # impuesto de primera categoría (Chile), solo si falta el ROA después de impuestos
UMBRAL_SOSTENIBILIDAD = 0.90   # criterio C: reposición bajo 90 % de lo que exige la vida útil (Asset Sustainability Ratio)
