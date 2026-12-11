"""
Paso 02.5 — Base de datos completa del modelo de costos (db/bbdd_costos_v1.xlsx y .sqlite), la que se entrega a la SISS.

Tres capas, en el orden en que se alimentan:
  F  Fuentes     series SISS útiles y obras del PR032001, tal como entran al modelo
  C  Costos      parámetros que salen de las fuentes: costo por metro, por evento, multas, tasas, línea financiera,
                 umbrales de colapso y rentabilidades de referencia
  P  Predicción  insumos que entrega el modelo de predicción de fallas: cohortes, λ(edad), estado inicial
En el Excel, el costo por metro (C2) y la tasa observada (C6) son fórmulas sobre las hojas de fuentes: si alguien
corrige una obra o un valor de una serie, el parámetro se recalcula solo. Así la base se puede auditar sin Python.

v1 (10-12-2026) respecto de v0 (04-12-2026): número total de sanciones del Formato Original (error del Formato Actual
en Essbio y Suralis), ROA después de impuestos, horizonte de 35 años, umbrales de colapso y referencias internacionales.

Uso:     python 02_base_costos/05_bbdd_completa.py   (requiere 02.2-02.4 y 03_modelo_costos/00_observado.py)
"""
# %%
import datetime
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from comun import emp_de  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

OUT_X, OUT_S = C.BBDD_COMPLETA.with_suffix(".xlsx"), C.BBDD_COMPLETA.with_suffix(".sqlite")
TABLAS_BD = ["parametros", "costo_reposicion", "costo_reposicion_obs", "costo_falla", "multas", "tasa_reposicion",
             "tasa_reposicion_promedio", "financiero_2025", "series_financieras", "escenarios", "umbrales_colapso", "referencias_rentabilidad"]
with sqlite3.connect(C.BD_COSTOS) as con:
    B = {t: pd.read_sql(f"select * from {t}", con) for t in TABLAS_BD}
s = pd.read_parquet(C.RES_COSTOS / "series_siss_largo.parquet")
ob = pd.read_parquet(C.RES_COSTOS / "obras_pr032.parquet")
ULT3 = list(range(C.ANIO_FIN_PANEL - 2, C.ANIO_FIN_PANEL + 1))

# ---------------- F: fuentes ----------------
USO = {
    "0103": "Clientes por empresa: escala y contexto.", "0113": "Km de red AP y AS: contraste con el catastro.",
    "0204": "Inversión por etapa: contraste con el CAPEX que propone el modelo.", "0209": "Porcentaje de reposición AP y AS: tasa observada del escenario inercial.",
    "0301": "Facturación AP: crecimiento del volumen (tendencia de ingresos).", "0305": "Ingresos operacionales: línea base financiera.",
    "0306": "Costos de operación: línea base financiera.", "0307": "Resultado de explotación: línea base del ROA.",
    "0308": "EBITDA y utilidad: margen de caja.", "0309": "Activos: denominador del ROA.", "0310": "Patrimonio: tamaño de la empresa frente al pasivo de reposición.",
    "0312": "ROA y ROE históricos: contraste de la rentabilidad proyectada.", "0313": "Tarifa media: ingresos = tarifa × volumen.",
    "0403": "Cortes no programados AP, clientes y duración: eventos AP y reparto de multas.", "0406": "Continuidad AS: contexto.",
    "0424": "Obstrucciones en colectores y uniones: eventos AS y reparto de multas.", "0801": "Sanciones (UTA y número por calidad de servicio): multas.",
    "0802": "Multas por cada mil clientes: contraste de las multas.", "1101": "Cuentas tipo: contexto tarifario."}
HOJAS_MODELO = {"0209": ["Porc. Reposición AP", "Porc. Reposición AS"], "0801": ["Valor Total Sanciones", "Total Sanciones (Formato Original)", "Calidad Servicio"],
                "0403": ["CortesNoProgramados AP", "ClientesPorInterrupcionesNoProg", "DuraciónPorCorteNoProgramado"],
                "0424": ["Obs. No Prog. CP AS", "Clientes Obs. No Prog. CP", "Dur. Obs. No Prog. CP", "Obs. No Prog. UD AS", "Clientes Obs. No Prog. UD", "Dur. Obs. No Prog. UD"],
                "0305": ["Ingresos Operacionales"], "0306": ["Costos Operacionales"], "0307": ["Resultado de Explotación"], "0308": ["EBITDA", "Utilidad"],
                "0309": ["Activos"], "0310": ["Patrimonio"], "0312": ["ResultadoOperacionalSobreActivo", "ResultadoOperacionalSobreActDIM", "UtilidadSobrePatrimonio"], "0313": ["Tarifa Media Anual"],
                "0301": ["Facturación AP"], "0113": ["Red Distribución", "Red Recolección"]}
F1 = s[["codigo", "hoja", "empresa", "anio", "valor"]].copy()
F1["usada_por_modelo"] = [h in HOJAS_MODELO.get(c, []) for c, h in zip(F1.codigo, F1.hoja)]
F1 = F1.sort_values(["codigo", "hoja", "empresa", "anio"]).reset_index(drop=True)
cat = s.groupby("codigo").agg(archivo=("archivo", "first"), hojas=("hoja", lambda h: len(set(h))), desde=("anio", "min"), hasta=("anio", "max")).reset_index()
cat["hojas_que_usa_el_modelo"] = cat.codigo.map(lambda c: "; ".join(HOJAS_MODELO.get(c, [])) or "ninguna (contexto)")
cat["uso"] = cat.codigo.map(USO)
cat["formato"] = np.where(cat.codigo == "0801", "Formato Actual; n.º total de sanciones del Formato Original (ver docs/series_siss.md)", "Formato Actual (historia consolidada en la concesionaria vigente)")
F2 = cat

F3 = ob[["empresa", "red", "anio", "periodo", "cod_glosa", "obra_tipo", "desc", "obs", "avance", "longitud_m", "monto_uf", "uf_m", "diametro_mm", "material_nuevo", "valida_costo", "motivo_exclusion"]].copy()
assert (F3.valida_costo == (F3.motivo_exclusion == "")).all()
F3 = F3.sort_values(["empresa", "red", "anio", "cod_glosa"]).reset_index(drop=True)

# ---------------- C: costos ----------------
C2 = B["costo_reposicion"].sort_values(["red", "empresa"]).reset_index(drop=True)
C6 = B["tasa_reposicion_promedio"].sort_values(["red", "empresa"]).reset_index(drop=True)
C10 = B["costo_reposicion_obs"]

# ---------------- P: predicción ----------------
P1, P2, P3, P6 = [], [], [], []
for red in ("AP", "AS"):
    ci = pd.read_csv(C.insumos("base") / red / "cohortes_info.csv"); ci.insert(0, "red", red); ci["empresa"] = ci.empresa.map(emp_de); P1.append(ci)
    lam = pd.read_csv(C.insumos("base") / red / "lambda_age.csv")[["cohorte_id", "edad", "lambda_per_km"]].rename(columns={"lambda_per_km": "lambda_base"})
    for nom, path in [("lambda_alto", C.insumos("base") / red / "lambda_age_escenario_alto.csv"),
                      ("lambda_piso_0_5", C.insumos("piso0.5") / red / "lambda_age.csv"), ("lambda_piso_1_4", C.insumos("piso1.4") / red / "lambda_age.csv")]:
        x = pd.read_csv(path)[["cohorte_id", "edad", "lambda_per_km"]].rename(columns={"lambda_per_km": nom}); lam = lam.merge(x, on=["cohorte_id", "edad"])
    lam.insert(0, "red", red); P2.append(lam)
    ei = pd.read_csv(C.insumos("base") / red / "edad_inicial.csv"); ei = ei[ei.long_block_m > 0]; ei.insert(0, "red", red); P3.append(ei)
P1, P2, P3 = (pd.concat(x, ignore_index=True) for x in (P1, P2, P3))
P4 = pd.DataFrame([(red, o, d[0], d[1]) for red, m in {"AP": {"Asbesto Cemento": ["HDPE", "PVC"], "Fierro Fundido": ["HDPE", "PVC"]},
                    "AS": {"Cemento Comprimido": ["PVC", "HDPE"], "Hormigón Simple": ["PVC", "HDPE"], "Hormigón Armado": ["PVC", "HDPE"]}}.items() for o, d in m.items()],
                  columns=["red", "material_retirado", "material_nuevo", "si_no_existe_usar"])
P4["regla"] = "Lo repuesto entra con edad 0 a la cohorte de igual empresa y diámetro del material nuevo; los demás materiales se reponen por sí mismos."
P5 = pd.read_csv(C.RES_MODELO / "theta_nb.csv"); P5["uso"] = "P(≥1 falla en un tramo de largo l) = 1 − (1 + λ·l/θ)^(−θ)"
P6 = pd.read_csv(C.RES_MODELO / "largo_tramos_cohorte.csv")

# ---------------- diccionario ----------------
T = {  # hoja: (capa, tabla, descripción, df)
    "F1_series_siss": ("F", "Series SISS en formato largo, 19 series, 5 empresas y total del sector.", F1),
    "F2_catalogo_series": ("F", "Qué serie se usa, qué hojas y para qué.", F2),
    "F3_pr032_obras": ("F", "Obras de reposición del PR032001, una fila por obra, con el motivo si queda fuera del costo.", F3),
    "C1_parametros": ("C", "Parámetros generales del modelo.", B["parametros"]),
    "C2_costo_reposicion": ("C", "Costo de reposición por metro, por empresa y red (fórmulas sobre F3).", C2),
    "C3_costo_falla": ("C", "Costo por evento: reparación AP, limpieza y colapso AS.", B["costo_falla"]),
    "C4_multas": ("C", "Multa esperada por evento, por empresa.", B["multas"]),
    "C5_tasa_reposicion": ("C", "Porcentaje de red repuesta cada año (serie 0209).", B["tasa_reposicion"]),
    "C6_tasa_observada": ("C", "Tasa de reposición observada 2023-2025 (fórmula sobre F1).", C6),
    "C7_financiero_2025": ("C", "Línea base financiera 2025 por empresa.", B["financiero_2025"]),
    "C8_series_financieras": ("C", "Indicadores financieros y operacionales 2010-2025.", B["series_financieras"]),
    "C9_escenarios": ("C", "Escenarios de reposición que simula el modelo.", B["escenarios"]),
    "C10_costo_rep_diametro": ("C", "Obras válidas con diámetro leído de la glosa (para una curva por diámetro).", C10),
    "C11_umbrales_colapso": ("C", "Umbrales de los criterios de colapso B y C, con su fuente.", B["umbrales_colapso"]),
    "C12_referencias_rentab": ("C", "Rentabilidades y costos de capital de referencia, Chile y extranjero.", B["referencias_rentabilidad"]),
    "P1_cohortes": ("P", "Cohortes del modelo de predicción: empresa × material × diámetro.", P1),
    "P2_lambda_edad": ("P", "Tasa de falla por km y año según edad, cuatro curvas.", P2),
    "P3_estado_inicial": ("P", f"Metros de red por cohorte y edad en {C.ANIO_BASE} (punto de partida).", P3),
    "P4_regla_destino": ("P", "A qué material pasa lo repuesto.", P4),
    "P5_dispersion_nb": ("P", "Dispersión θ de la binomial negativa por red.", P5),
    "P6_largo_tramos": ("P", "Diez cuantiles del largo de tramo por cohorte, ponderados por km.", P6),
}
DESC = {
    "codigo": "Código de la serie SISS", "hoja": "Hoja del Excel de la serie", "empresa": "Concesionaria (nombre vigente)", "anio": "Año",
    "valor": "Valor tal como lo publica la SISS (unidad de la hoja)", "usada_por_modelo": "VERDADERO si el modelo usa esa hoja",
    "archivo": "Nombre del archivo de la serie", "hojas": "Número de hojas extraídas", "desde": "Primer año", "hasta": "Último año",
    "hojas_que_usa_el_modelo": "Hojas que entran al modelo", "uso": "Para qué se usa", "formato": "Formato de la serie",
    "red": "AP = agua potable, AS = aguas servidas", "periodo": "Periodo informado (AAAAMM, último reporte de la obra)", "cod_glosa": "Código de glosa del Plan de Desarrollo",
    "obra_tipo": "Obra tipo (803 y 802 redes AP, 903 redes AS)", "desc": "Descripción de la glosa", "obs": "Observación", "avance": "Avance físico informado (%)",
    "longitud_m": "Longitud de la obra (m)", "monto_uf": "Monto efectivo (UF)", "uf_m": "Costo unitario (UF/m)", "diametro_mm": "Diámetro leído de la glosa (mm)",
    "material_nuevo": "Material instalado leído de la glosa", "valida_costo": "VERDADERO si entra al costo por metro", "motivo_exclusion": "Por qué no entra al costo (vacío si entra)",
    "parametro": "Nombre del parámetro", "unidad": "Unidad", "descripcion": "Descripción", "n_obras": "Obras válidas", "km": "Km de obras válidas",
    "uf_m_mediana": "Mediana por obra (UF/m)", "uf_m_p25": "Percentil 25 por obra (UF/m)", "uf_m_p75": "Percentil 75 por obra (UF/m)", "fuente": "Fuente",
    "evento": "Tipo de evento", "uf_bajo": "Costo bajo (UF por evento)", "uf_base": "Costo base (UF por evento)", "uf_alto": "Costo alto (UF por evento)",
    "uta_calidad_prom_2017_2025": "UTA de sanciones por calidad de servicio, promedio anual 2017-2025", "uf_calidad_anual": "Lo anterior en UF (× 21 UF/UTA)",
    "fraccion_clientehoras_AP": "Parte de los clientes-hora afectados que son cortes AP", "fraccion_clientehoras_AS_colector": "Parte que son obstrucciones en colectores",
    "cortes_no_prog_AP_2023_2025": "Cortes no programados AP por año, promedio 2023-2025", "obstrucciones_colector_2023_2025": "Obstrucciones en colectores por año, promedio 2023-2025",
    "uf_por_falla_AP": "Multa esperada por falla AP (UF)", "uf_por_obstruccion_AS": "Multa esperada por obstrucción AS (UF)",
    "pct": "Porcentaje de la red repuesto en el año (%)", "ingresos": "Ingresos operacionales 2025 (MM UF)", "costos_operacionales": "Costos operacionales 2025 (MM UF)",
    "resultado_explotacion": "Resultado de explotación 2025 (MM UF)", "ebitda": "EBITDA 2025 (MM UF)", "utilidad": "Utilidad 2025 (MM UF)", "activos": "Activos 2025 (MM UF)",
    "patrimonio": "Patrimonio 2025 (MM UF)", "roa": "Resultado operacional / activos 2025", "roe": "Utilidad / patrimonio 2025",
    "crec_volumen": "Crecimiento anual de la facturación AP 2015-2025", "indicador": "Indicador", "id": "Identificador del escenario", "nombre": "Nombre",
    "tipo": "Cómo se fija la reposición", "tasa_pct": "Tasa anual (% de la red)", "regla": "Qué se repone primero",
    "cohorte_id": "Identificador de cohorte (único dentro de cada red)", "material_grupo": "Material", "n_tramos": "Tramos en el catastro",
    "long_total_m": "Longitud total (m)", "edad_prom": "Edad promedio ponderada (años)", "pct_km_edad_dudosa": "Parte de los km con año de instalación dudoso (imputado)",
    "edad": "Edad (años)", "lambda_base": "Fallas por km y año, curva base (piso 0,87 %, acotada)", "lambda_alto": "Curva alta (solo piso)",
    "lambda_piso_0_5": "Curva con piso de crecimiento 0,5 %", "lambda_piso_1_4": "Curva con piso de crecimiento 1,4 %", "long_block_m": "Metros con esa edad en 2025",
    "material_retirado": "Material que se repone", "si_no_existe_usar": "Material si la empresa no tiene cohorte del primero en ese diámetro",
    "theta": "Dispersión de la binomial negativa",
    "uta_calidad_prom": "UTA de sanciones por calidad de servicio, promedio anual de la ventana", "cortes_no_prog_AP_ult3": "Cortes no programados AP por año, promedio últimos 3 años",
    "obstrucciones_colector_ult3": "Obstrucciones en colectores por año, promedio últimos 3 años", "roa_despues_impuestos": "ROA después de impuestos 2025 (serie 0312)",
    "factor_impuesto": "ROA después / antes de impuestos (carga tributaria efectiva)", "criterio": "Criterio de colapso", "variable": "Variable que se compara con el umbral",
    "umbral": "Umbral (fracción)", "mercado": "País o mercado", "base": "Base del indicador (real, nominal, contable)", **{f"q{i}": f"Largo de tramo (m) en el cuantil {5 + 10 * i} % de los km" for i in range(10)},
}
dic = []
for hoja, (capa, d, df) in T.items():
    for c in df.columns: dic.append((hoja, {"F": "Fuentes", "C": "Costos", "P": "Predicción"}[capa], c, DESC.get(c, c)))
SALIDAS = [("costos_anuales", "empresa, red, escenario, curva, nivel de costo, multas, año: fallas, km repuestos, OPEX reparación, OPEX multas, CAPEX (UF)"),
           ("vp_escenarios", "valor presente de OPEX, CAPEX y total por empresa, red, escenario, horizonte 35, 50 y 75 años, con y sin multas (UF)"),
           ("equilibrio", "costo por evento con que el costo mínimo alcanza la tasa observada y 1,33 % (UF) y cuántas veces el actual"),
           ("rentabilidad", "ROA, ROA después de impuestos, valor/libro, margen operacional y margen de caja por empresa, escenario y año"),
           ("colapso", "criterio A (cruce de valor presente), B1-B3 (umbrales de ROA) y C (razón de sostenibilidad)")]
for t, d in SALIDAS: dic.append((t, "Salida (la genera 03_modelo_costos; está en resultados/modelo)", "", d))
DIC = pd.DataFrame(dic, columns=["hoja", "capa", "columna", "descripcion"])

# ---------------- SQLite ----------------
if OUT_S.exists(): OUT_S.unlink()
with sqlite3.connect(OUT_S) as con:
    for hoja, (_, _, df) in T.items(): df.to_sql(hoja.lower(), con, index=False)
    DIC.to_sql("diccionario", con, index=False)

# ---------------- Excel ----------------
AR = "Arial"; HF = Font(name=AR, bold=True, size=10); NF = Font(name=AR, size=10); FILL = PatternFill("solid", fgColor="E8EEF4")
TF = Font(name=AR, bold=True, size=14); SF = Font(name=AR, bold=True, size=11)
FMT = {"uf_m": "0.00", "uf_m_mediana": "0.00", "uf_m_p25": "0.00", "uf_m_p75": "0.00", "km": "#,##0.0", "longitud_m": "#,##0", "monto_uf": "#,##0",
       "pct": "0.000", "uf_por_falla_AP": "0.00", "uf_por_obstruccion_AS": "0.00", "lambda_base": "0.0000", "lambda_alto": "0.0000",
       "lambda_piso_0_5": "0.0000", "lambda_piso_1_4": "0.0000", "long_block_m": "#,##0.0", "long_total_m": "#,##0", "valor": "#,##0.####"}
wb = Workbook(); ws = wb.active; ws.title = "0_LEEME"
lee = [("Base de datos del modelo de costos v1", TF), (f"Memoria SISS · versión {datetime.date.today():%d-%m-%Y}", NF), ("", NF),
       ("Cómo se lee", SF),
       ("Tres capas en el orden en que se alimentan: F (fuentes) → C (parámetros de costo) → P (insumos del modelo de predicción de fallas).", NF),
       ("El modelo de costos toma C y P; sus salidas están descritas al final del diccionario y se generan con 03_modelo_costos.", NF),
       ("C2 (costo por metro) y C6 (tasa observada) son fórmulas sobre F3 y F1: cambiar una obra o un valor de serie las recalcula.", NF), ("", NF),
       ("Fuentes", SF),
       ("Series de datos SISS, Formato Actual (19 de las 171 series; ver F2); n.º total de sanciones del Formato Original.", NF),
       (f"PR032001 {C.VENTANA}, autocontrol de planes de desarrollo (obras de reposición, Tipo de Inversión 2; obra tipo 802, 803 y 903).", NF),
       ("Costo por evento: comunicaciones de P. Fuentes (SISS, 02-04-2026 y 27-11-2026) y datos de Esval 2017.", NF),
       (f"Predicción: binomial negativa por cohorte, con el catastro NBI (PR012) y las fallas PR013 {C.VENTANA} depuradas.", NF),
       ("Umbrales y referencias de rentabilidad: DFL 70, CMA/Ofwat PR24, Damodaran (2026), estándar australiano (ver C11 y C12).", NF), ("", NF),
       ("Hojas", SF)]
for i, (t, f) in enumerate(lee, 1): ws.cell(i, 1, t).font = f
r0 = len(lee) + 1
for j, h in enumerate(["Hoja", "Capa", "Contenido", "Filas"], 1): c = ws.cell(r0, j, h); c.font = HF; c.fill = FILL
for i, (hoja, (capa, d, df)) in enumerate(T.items(), r0 + 1):
    for j, v in enumerate([hoja, {"F": "Fuentes", "C": "Costos", "P": "Predicción"}[capa], d, len(df)], 1): ws.cell(i, j, v).font = NF
for col, w in zip("ABCD", [26, 12, 90, 10]): ws.column_dimensions[col].width = w

def hoja(nombre, df, nota=None):
    w = wb.create_sheet(nombre); cols = list(df.columns)
    for j, c in enumerate(cols, 1): x = w.cell(1, j, c); x.font = HF; x.fill = FILL; x.alignment = Alignment(wrap_text=True, vertical="top")
    vals = df.astype(object).where(df.notna(), None).values.tolist()
    for i, fila in enumerate(vals, 2):
        for j, v in enumerate(fila, 1):
            if isinstance(v, (np.bool_,)): v = bool(v)
            elif isinstance(v, (np.integer,)): v = int(v)
            elif isinstance(v, (np.floating,)): v = float(v)
            x = w.cell(i, j, v); x.font = NF
            if cols[j - 1] in FMT: x.number_format = FMT[cols[j - 1]]
    for j, c in enumerate(cols, 1):
        m = max([len(str(c))] + [len(str(v[j - 1])) for v in vals[:300] if v[j - 1] is not None]); w.column_dimensions[get_column_letter(j)].width = min(max(9, m + 2), 60)
    w.freeze_panes = "A2"; w.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(df) + 1}"
    if nota: c = w.cell(1, len(cols) + 2, nota); c.font = Font(name=AR, italic=True, size=9, color="555555")
    return w

wd = hoja("0_diccionario", DIC); wd.column_dimensions["D"].width = 110
for nombre, (capa, d, df) in T.items():
    w = hoja(nombre, df)
    if nombre == "C2_costo_reposicion":
        n = len(F3) + 1; Fc = {c: get_column_letter(list(F3.columns).index(c) + 1) for c in ["empresa", "red", "longitud_m", "monto_uf", "valida_costo"]}
        rng = lambda c: f"F3_pr032_obras!${Fc[c]}$2:${Fc[c]}${n}"
        cond = lambda r: f'{rng("empresa")},$A{r},{rng("red")},$B{r},{rng("valida_costo")},TRUE'
        for r in range(2, len(df) + 2):
            w[f"C{r}"] = f"=COUNTIFS({cond(r)})"; w[f"D{r}"] = f"=SUMIFS({rng('longitud_m')},{cond(r)})/1000"
            w[f"E{r}"] = f"=SUMIFS({rng('monto_uf')},{cond(r)})/SUMIFS({rng('longitud_m')},{cond(r)})"
            for col in "CDE": w[f"{col}{r}"].font = NF
        assert list(df.columns[:5]) == ["empresa", "red", "n_obras", "km", "uf_m"]
    if nombre == "C6_tasa_observada":
        n = len(F1) + 1; Fc = {c: get_column_letter(list(F1.columns).index(c) + 1) for c in ["hoja", "empresa", "anio", "valor"]}
        rng = lambda c: f"F1_series_siss!${Fc[c]}$2:${Fc[c]}${n}"
        for r in range(2, len(df) + 2):
            w[f"C{r}"] = (f'=AVERAGEIFS({rng("valor")},{rng("hoja")},"Porc. Reposición "&$B{r},{rng("empresa")},$A{r},'
                          f'{rng("anio")},">={ULT3[0]}",{rng("anio")},"<={ULT3[-1]}")*100'); w[f"C{r}"].font = NF; w[f"C{r}"].number_format = "0.000"
        assert list(df.columns) == ["empresa", "red", "pct"]
wb.move_sheet("0_diccionario", offset=-(wb.sheetnames.index("0_diccionario") - 1))
wb.save(OUT_X)
print("Excel:", OUT_X, "| SQLite:", OUT_S); print({k: len(v[2]) for k, v in T.items()})
