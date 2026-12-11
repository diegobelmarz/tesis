"""
Paso 02.4 — Construir la base de datos de costos (db/costos.sqlite y su copia db/costos.xlsx).

Es la base que lee el modelo de costos (paso 03) y la que edita el dashboard local. Cada tabla dice de dónde sale
en la tabla `fuentes`; el detalle de cada supuesto está en docs/03_bd_costos.md y docs/05_supuestos.md.

Tablas
  parametros               tasa de descuento, horizontes, vida útil, conversiones, fracción de colapsos AS
  costo_reposicion         UF por metro por empresa y red (PR032, paso 02.2)
  costo_reposicion_obs     obras con diámetro leído de la glosa (base para una futura curva por diámetro)
  costo_falla              costo por evento: reparación AP; limpieza y colapso en AS (bajo / base / alto)
  multas                   multa esperada por evento, por empresa
  tasa_reposicion          % de la red repuesto cada año (serie 0209) y su promedio 2023-2025
  escenarios               los escenarios de reposición que simula el modelo
  financiero_2025          línea base financiera por empresa (ingresos, resultado, activos, ROA antes y después de impuestos)
  series_financieras       series 2010-2025 por empresa, para contrastar la proyección con la historia
  umbrales_colapso         umbrales de los criterios de colapso B y C con su fuente
  referencias_rentabilidad rentabilidades y costos de capital de referencia (Chile y el extranjero)
  fuentes                  de dónde sale cada tabla

Uso:     python 02_base_costos/04_construir_bd.py      (requiere 02.2 y 02.3)
"""
# %%
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ob = pd.read_parquet(C.RES_COSTOS / "obras_pr032.parquet")
s = pd.read_parquet(C.RES_COSTOS / "series_siss_largo.parquet")
s5 = s[s.empresa != "Total"]
ANIOS = list(range(C.ANIO_INICIO_PANEL, C.ANIO_FIN_PANEL + 1))
ULT3 = ANIOS[-3:]  # 2023-2025: los tres años más recientes, para no depender de un año atípico


def serie(cod, hoja):
    """Tabla empresa x año de una hoja de una serie SISS."""
    return s5[(s5.codigo == cod) & (s5.hoja == hoja)].pivot_table(index="empresa", columns="anio", values="valor")


# %% ------------------------------------------------------------------------------------------------------------------
# Costo de reposición (UF/m): promedio ponderado por metros = suma de montos / suma de longitudes.
# Ponderar por metros (y no promediar el UF/m de cada obra) evita que una obra chica de costo raro pese lo mismo que
# una de varios km. Guardo también la mediana y los percentiles por obra para mostrar la dispersión.
v = ob[ob.valida_costo]


def resumen_obras(g):
    return pd.Series({"n_obras": len(g), "km": g.longitud_m.sum() / 1000, "uf_m": g.monto_uf.sum() / g.longitud_m.sum(),
                      "uf_m_mediana": g.uf_m.median(), "uf_m_p25": g.uf_m.quantile(.25), "uf_m_p75": g.uf_m.quantile(.75)})


costo_rep = v.groupby(["empresa", "red"]).apply(resumen_obras, include_groups=False).reset_index()
costo_rep["fuente"] = f"PR032001 {C.VENTANA}; obras de reposición terminadas >= 48 m; monto / longitud ponderado por metros"
costo_rep_obs = v[v.diametro_mm.notna()][["empresa", "red", "anio", "diametro_mm", "material_nuevo", "longitud_m", "monto_uf", "uf_m", "desc"]]

# %% ------------------------------------------------------------------------------------------------------------------
# Costo por evento (OPEX). No hay una serie pública; uso lo que me entregó la SISS y lo trato como rango.
#  - AP: reparación de una rotura de matriz. P. Fuentes (SISS): 25-30 UF con abrazadera, 70-80 UF si hay que cambiar
#    6-12 m de tubo. Uso 27,5 / 50 / 75 UF como bajo / base / alto.
#  - AS: el 98 % de los eventos son obstrucciones que se resuelven limpiando; P. Fuentes (27-11-2026) sugiere una
#    fracción del costo de reparación. El bajo (2,6 UF) sale de Esval 2017: M$ 2.466.923 / 35.906 eventos.
#    Una fracción de los eventos son colapsos de colector, que se excavan y reparan como una rotura AP pero
#    cuestan 50 % a 100 % más (P. Fuentes): 75 / 100 / 150 UF.
#  Pendiente: la SISS está extrayendo el PR020001 (costos de operación) para reemplazar el costo de limpieza.
costo_falla = pd.DataFrame([
    ("AP", "reparacion_falla", 27.5, 50.0, 75.0, "P. Fuentes (SISS), correo 02-04-2026: 25-30 UF (abrazadera) a 70-80 UF (cambio de 6-12 m)"),
    ("AS", "limpieza_obstruccion", 2.6, 5.0, 10.0, "Bajo: Esval 2017 (M$2.466.923 / 35.906 eventos); P. Fuentes 27-11-2026: fracción del costo de reparación"),
    ("AS", "colapso_colector", 75.0, 100.0, 150.0, "P. Fuentes 27-11-2026: 1,5 a 2 veces una reparación AP equivalente"),
], columns=["red", "evento", "uf_bajo", "uf_base", "uf_alto", "fuente"])
# Fracción de colapsos entre los eventos AS: 852 eventos estructurales (código 2 del PR013) sobre ~163.500
# obstrucciones de 2021-2024. La teleinspección (04_analisis/teleinspeccion) permite contrastarla.
P_COLAPSO = 0.005

# %% ------------------------------------------------------------------------------------------------------------------
# Multas (multa esperada por evento). Las sanciones no se aplican por falla sino por expediente, así que estimo un
# promedio: UTA de sanciones por calidad de servicio de cada empresa, repartidas entre AP y AS según los
# clientes-hora afectados (cortes AP vs obstrucciones), y divididas por los eventos de cada red.
#   UTA calidad = UTA totales x (n.º sanciones por calidad / n.º sanciones totales)
# El n.º total viene del Formato Original (ver 02.1): con el Formato Actual Essbio quedaba con razón > 1.
uta = serie("0801", "Valor Total Sanciones").reindex(columns=ANIOS).fillna(0)
hoja_total = "Total Sanciones (Formato Original)" if (s5.hoja == "Total Sanciones (Formato Original)").any() else "Total Sanciones"
n_tot = serie("0801", hoja_total).reindex(columns=ANIOS).fillna(0)
n_cal = serie("0801", "Calidad Servicio").reindex(columns=ANIOS).fillna(0)
razon = (n_cal / n_tot.replace(0, np.nan))
assert (razon.fillna(0) <= 1 + 1e-9).all().all(), "hay empresa-año con más sanciones por calidad que totales"
uta_cal = uta * razon.fillna(0)

cortes = serie("0403", "CortesNoProgramados AP")[ULT3]
cl_ap, du_ap = serie("0403", "ClientesPorInterrupcionesNoProg")[ULT3], serie("0403", "DuraciónPorCorteNoProgramado")[ULT3]
ocp, cl_cp, du_cp = serie("0424", "Obs. No Prog. CP AS")[ULT3], serie("0424", "Clientes Obs. No Prog. CP")[ULT3], serie("0424", "Dur. Obs. No Prog. CP")[ULT3]
oud, cl_ud, du_ud = serie("0424", "Obs. No Prog. UD AS")[ULT3], serie("0424", "Clientes Obs. No Prog. UD")[ULT3], serie("0424", "Dur. Obs. No Prog. UD")[ULT3]
ch_ap = (cortes * cl_ap * du_ap).mean(axis=1)      # clientes-hora por cortes AP
ch_cp = (ocp * cl_cp * du_cp).mean(axis=1)         # ... por obstrucciones en colectores públicos
ch_ud = (oud * cl_ud * du_ud).mean(axis=1)         # ... por obstrucciones en uniones domiciliarias (no son de la red)
multas = pd.DataFrame({
    "uta_calidad_prom": uta_cal.mean(axis=1), "uf_calidad_anual": uta_cal.mean(axis=1) * C.UF_POR_UTA,
    "fraccion_clientehoras_AP": ch_ap / (ch_ap + ch_cp + ch_ud), "fraccion_clientehoras_AS_colector": ch_cp / (ch_ap + ch_cp + ch_ud),
    "cortes_no_prog_AP_ult3": cortes.mean(axis=1), "obstrucciones_colector_ult3": ocp.mean(axis=1)})
multas["uf_por_falla_AP"] = multas.uf_calidad_anual * multas.fraccion_clientehoras_AP / multas.cortes_no_prog_AP_ult3
multas["uf_por_obstruccion_AS"] = multas.uf_calidad_anual * multas.fraccion_clientehoras_AS_colector / multas.obstrucciones_colector_ult3
multas = multas.reset_index().rename(columns={"index": "empresa"})

# %% ------------------------------------------------------------------------------------------------------------------
# Tasa de reposición observada (serie 0209, % de la red repuesto en el año). El escenario inercial usa el promedio
# de los tres últimos años de cada empresa y red.
tasas = []
for red, h in [("AP", "Porc. Reposición AP"), ("AS", "Porc. Reposición AS")]:
    x = serie("0209", h).stack().reset_index()
    x.columns = ["empresa", "anio", "pct"]
    x["red"], x["pct"] = red, x.pct * 100
    tasas.append(x)
tasa_rep = pd.concat(tasas)[["empresa", "red", "anio", "pct"]]
tasa_prom = tasa_rep[tasa_rep.anio.isin(ULT3)].groupby(["empresa", "red"]).pct.mean().reset_index()

# %% ------------------------------------------------------------------------------------------------------------------
# Escenarios de reposición. "regla" = qué se repone primero cuando la tasa es fija:
#   riesgo: la cohorte-edad con más fallas por km (lo que el supervisor describe que hacen las empresas, por multas);
#   edad:   lo más antiguo primero. Son los dos extremos razonables.
escenarios = pd.DataFrame([
    ("sin_reposicion", "Sin reposición", "tasa", 0.0, "riesgo", "Referencia: no se repone nada; solo se reparan fallas."),
    ("bajo_05", "Bajo (0,5 %)", "tasa", 0.5, "riesgo", "Escenario bajo de la formulación de Jara (2025)."),
    ("promedio_riesgo", f"Inercial {ULT3[0]}-{ULT3[-1]} (riesgo)", "tasa_empresa", np.nan, "riesgo", "Tasa real de cada empresa (serie 0209); repone primero lo que más falla por km."),
    ("promedio_edad", f"Inercial {ULT3[0]}-{ULT3[-1]} (edad)", "tasa_empresa", np.nan, "edad", "Tasa real de cada empresa; repone primero lo más antiguo."),
    ("uno_pct", "1 % anual", "tasa", 1.0, "riesgo", "Escenario intermedio de la formulación de Jara (2025)."),
    ("tarifario", "Tarifario (1,33 %)", "tasa", 4 / 3, "riesgo", "Tasa implícita en la vida útil de 75 años del modelo de empresa eficiente."),
    ("necesidad_75", "Necesidad por edad (75 años)", "edad", np.nan, "edad", "Repone cada año todo lo que cumple 75 años."),
    ("necesidad_suavizada", "Necesidad por edad suavizada", "suavizado", np.nan, "edad", "Misma reposición total que la necesidad por edad, a tasa constante (restricción de suavizar el CAPEX)."),
    ("costo_minimo", "Costo mínimo", "optimo", np.nan, "optimo", "Reposición que minimiza el valor presente de reparar + reponer (programación dinámica por cohorte)."),
], columns=["id", "nombre", "tipo", "tasa_pct", "regla", "descripcion"])

# %% ------------------------------------------------------------------------------------------------------------------
# Línea base financiera 2025 (millones de UF). Las series vienen en miles de pesos.
A = C.ANIO_FIN_PANEL
conv = 1000 / C.UF_2025 / 1e6
fin = pd.DataFrame({
    "ingresos": serie("0305", "Ingresos Operacionales")[A] * conv, "costos_operacionales": serie("0306", "Costos Operacionales")[A] * conv,
    "resultado_explotacion": serie("0307", "Resultado de Explotación")[A] * conv, "ebitda": serie("0308", "EBITDA")[A] * conv,
    "utilidad": serie("0308", "Utilidad")[A] * conv, "activos": serie("0309", "Activos")[A] * conv, "patrimonio": serie("0310", "Patrimonio")[A] * conv,
    "roa": serie("0312", "ResultadoOperacionalSobreActivo")[A], "roa_despues_impuestos": serie("0312", "ResultadoOperacionalSobreActDIM")[A],
    "roe": serie("0312", "UtilidadSobrePatrimonio")[A]})
# Para pasar el ROA proyectado (antes de impuestos) a después de impuestos uso la razón observada de cada empresa,
# que refleja su carga tributaria efectiva; si faltara, el impuesto de primera categoría.
fin["factor_impuesto"] = (fin.roa_despues_impuestos / fin.roa).fillna(1 - C.TASA_IMPUESTO)
fac = serie("0301", "Facturación AP")
fin["crec_volumen"] = (fac[A] / fac[A - 10]) ** (1 / 10) - 1     # tendencia de 10 años del volumen facturado
fin = fin.reset_index().rename(columns={"index": "empresa"})

IND = [("0305", "Ingresos Operacionales", "ingresos", "MM UF", conv), ("0306", "Costos Operacionales", "costos_operacionales", "MM UF", conv),
       ("0307", "Resultado de Explotación", "resultado_explotacion", "MM UF", conv), ("0308", "EBITDA", "ebitda", "MM UF", conv),
       ("0308", "Utilidad", "utilidad", "MM UF", conv), ("0309", "Activos", "activos", "MM UF", conv), ("0310", "Patrimonio", "patrimonio", "MM UF", conv),
       ("0312", "ResultadoOperacionalSobreActivo", "roa", "fracción", 1), ("0312", "ResultadoOperacionalSobreActDIM", "roa_despues_impuestos", "fracción", 1),
       ("0312", "UtilidadSobrePatrimonio", "roe", "fracción", 1), ("0313", "Tarifa Media Anual", "tarifa_media", "$/m3 nominal", 1),
       ("0301", "Facturación AP", "facturacion_ap", "miles m3", 1), ("0113", "Red Distribución", "km_red_AP", "km", 1 / 1000),
       ("0113", "Red Recolección", "km_red_AS", "km", 1 / 1000), ("0403", "CortesNoProgramados AP", "cortes_no_prog_AP", "n.º", 1),
       ("0424", "Obs. No Prog. CP AS", "obstrucciones_colector", "n.º", 1), ("0801", "Valor Total Sanciones", "sanciones_UTA", "UTA", 1),
       ("0801", "Calidad Servicio", "sanciones_calidad_n", "n.º", 1), ("0801", hoja_total, "sanciones_total_n", "n.º", 1)]
sf = []
for cod, h, ind, u, k in IND:
    x = s[(s.codigo == cod) & (s.hoja == h) & (s.anio >= 2010)][["empresa", "anio", "valor"]].copy()
    x["valor"] *= k
    x["indicador"], x["unidad"] = ind, u
    sf.append(x)
series_fin = pd.concat(sf)[["empresa", "indicador", "unidad", "anio", "valor"]]

# %% ------------------------------------------------------------------------------------------------------------------
# Criterios de colapso (docs/07_modelo_costos.md). A no necesita umbral: compara valores presentes.
umbrales = pd.DataFrame([
    ("B1", "roa", C.ROA_PISO_LEGAL, "Señal regulatoria: ROA bajo la tasa mínima de costo de capital que la tarifa asegura a la empresa modelo",
     "DFL MOP 70/1988, art. 5"),
    ("B2", "roa_despues_impuestos", C.COSTO_CAPITAL_INTERNACIONAL,
     "Sin comprador: el retorno cae bajo el costo de capital del agua regulada en otros mercados (la alternativa del inversionista)",
     "CMA (2026), PR24 Final Determinations, vol. 4: WACC 4,20 % real; sensibilidad 3,97 % (Ofwat PR24) y 4,93 % (Damodaran, agua EE.UU., ene-2026)"),
    ("B3", "roa", 0.0, "Insolvencia operacional: resultado operacional negativo, o tres años seguidos de margen de caja negativo", "Criterio contable"),
    ("C", "razon_sostenibilidad", C.UMBRAL_SOSTENIBILIDAD,
     "Sostenibilidad del activo: reposición anual bajo 90 % de la que exige la vida útil (1/75 de la red)",
     "Asset Sustainability Ratio, gobiernos locales de Australia (Western Australia, Local Government Regulations 1996)"),
], columns=["criterio", "variable", "umbral", "descripcion", "fuente"])

referencias = pd.DataFrame([
    ("Chile", "Tasa mínima de costo de capital (piso legal)", 0.070, "real", "DFL MOP 70/1988, art. 5"),
    ("Chile", "Tasa de costo de capital calculada en los estudios tarifarios 2006-2019 (promedio)", 0.0538, "real", "El Mercurio, 08-08-2019 (vía vLex)"),
    ("Chile", f"ROA promedio del sector sanitario {A} (resultado operacional / activos)", np.nan, "contable", "Serie SISS 0312, fila Promedio"),
    ("Reino Unido", "WACC agua y alcantarillado 2025-2030, Ofwat PR24 (determinación final)", 0.0397, "real (CPIH)", "Oxera (2026), resumen de la CMA PR24"),
    ("Reino Unido", "WACC agua y alcantarillado 2025-2030, CMA (redeterminación)", 0.0420, "real (CPIH)", "Oxera (2026), resumen de la CMA PR24"),
    ("EE.UU.", "Costo de capital, empresas de agua (14 empresas)", 0.0493, "nominal USD", "Damodaran, Cost of Capital by Sector (US), enero 2026"),
    ("EE.UU.", "Retorno sobre el capital después de impuestos, empresas de agua", 0.0730, "nominal USD", "Damodaran, Return on Capital by Sector (US), enero 2026"),
], columns=["mercado", "indicador", "valor", "base", "fuente"])


def roa_promedio_sector(anio):
    """ROA promedio del sector: fila "Promedio" de la hoja de ROA de la serie 0312 (03 no la extrae como empresa)."""
    import openpyxl
    ws = openpyxl.load_workbook(next(C.SERIES_SISS.glob("0312*.xlsx")), read_only=True, data_only=True)["ResultadoOperacionalSobreActivo"]
    filas = [list(r) for r in ws.iter_rows(values_only=True)]
    i = next(k for k, r in enumerate(filas[:15]) if anio in r)
    j = filas[i].index(anio)
    return next((float(r[j]) for r in filas[i + 1:] if any(isinstance(v, str) and v.strip() == "Promedio" for v in r)), np.nan)


referencias.loc[referencias.indicador.str.startswith("ROA promedio"), "valor"] = roa_promedio_sector(A)

# %% ------------------------------------------------------------------------------------------------------------------
parametros = pd.DataFrame([
    ("r_descuento", C.R_DESCUENTO, "fracción", "Tasa de descuento real (piso de la tasa de costo de capital, DFL MOP 70/88, art. 5)"),
    *[(f"horizonte_{i + 1}", h, "años", f"Horizonte {i + 1} ({C.ANIO_BASE + 1}-{C.ANIO_BASE + h})") for i, h in enumerate(C.HORIZONTES)],
    ("vida_util", C.VIDA_UTIL, "años", "Vida útil de redes del modelo tarifario"),
    ("vida_contable", C.VIDA_CONTABLE, "años", "Depreciación lineal de la reposición adicional"),
    ("uf_2025", C.UF_2025, "$/UF", "UF al 1-7-2025 (SII)"), ("uf_por_uta", C.UF_POR_UTA, "UF", "UTA dic-2025 / UF (SII)"),
    ("p_colapso_AS", P_COLAPSO, "fracción", "Fracción de eventos AS que son colapso estructural"),
], columns=["parametro", "valor", "unidad", "descripcion"])
fuentes = pd.DataFrame([
    ("costo_reposicion", f"PR032001 (autocontrol de planes de desarrollo), SISS, {C.VENTANA}"),
    ("costo_falla", "Comunicaciones de P. Fuentes (SISS, 02-04-2026 y 27-11-2026) y datos de Esval 2017; pendiente PR020001"),
    ("multas", "Series SISS 0801 (sanciones; n.º total del Formato Original), 0403 (cortes no programados) y 0424 (obstrucciones)"),
    ("tasa_reposicion", "Serie SISS 0209 (reposición de redes)"),
    ("financiero_2025 / series_financieras", "Series SISS 0301, 0305-0313, 0113"),
    ("umbrales_colapso / referencias_rentabilidad", "DFL 70; CMA y Ofwat (PR24); Damodaran (2026); estándar australiano de sostenibilidad del activo"),
], columns=["tabla", "fuente"])

TABLAS = {"parametros": parametros, "costo_reposicion": costo_rep, "costo_reposicion_obs": costo_rep_obs, "costo_falla": costo_falla,
          "multas": multas, "tasa_reposicion": tasa_rep, "tasa_reposicion_promedio": tasa_prom, "escenarios": escenarios,
          "financiero_2025": fin, "series_financieras": series_fin, "umbrales_colapso": umbrales,
          "referencias_rentabilidad": referencias, "fuentes": fuentes}

# %%
if __name__ == "__main__":
    C.DB.mkdir(parents=True, exist_ok=True)
    if C.BD_COSTOS.exists():
        C.BD_COSTOS.unlink()
    with sqlite3.connect(C.BD_COSTOS) as con:
        for k, t in TABLAS.items():
            t.to_sql(k, con, index=False)
    with pd.ExcelWriter(C.BD_COSTOS_XLSX, engine="openpyxl") as w:
        for k, t in TABLAS.items():
            t.to_excel(w, sheet_name=k[:31], index=False)
    print("Base de costos:", C.BD_COSTOS, {k: len(t) for k, t in TABLAS.items()})
    print(costo_rep.round(2).to_string())
    print(multas[["empresa", "uta_calidad_prom", "uf_por_falla_AP", "uf_por_obstruccion_AS"]].round(2).to_string())
    print(tasa_prom.pivot(index="empresa", columns="red", values="pct").round(3).to_string())
    print(fin[["empresa", "roa", "roa_despues_impuestos", "factor_impuesto", "roe"]].round(3).to_string())
