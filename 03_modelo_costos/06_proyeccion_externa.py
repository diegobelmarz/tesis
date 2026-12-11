"""
Paso 03.6 — Interfaz estándar entre cualquier modelo de predicción de fallas y el modelo de costos.

Para qué
  El modelo de costos no debería depender de un modelo de predicción en particular. Si la SISS mejora la predicción
  (otro modelo, más años de datos, otra técnica), basta con que entregue una tabla con este formato:

    red          AP o AS
    empresa      nombre de la empresa (acepta AGUAS ANDINAS, Aguas Andinas, ESSAL, ...)
    escenario    nombre libre del escenario de reposición (p. ej. "inercial", "1,33 %")
    anio         año calendario de la proyección
    fallas       fallas esperadas en el año (valor esperado, no un conteo)
    km_repuestos km de red repuestos ese año en el escenario
    (opcional) modelo, km_red

  Se aceptan también los nombres km_renovados (= km_repuestos) y km (= km_red).
  Cada CSV que se deje en datos/proyeccion_externa/ se valoriza con la misma base de costos y se compara con
  el modelo propio. Este paso también exporta mi propia proyección en ese formato
  (resultados/modelo/proyeccion_estandar.csv), que sirve de ejemplo y de punto de comparación.

Limitación
  Con una proyección externa solo se pueden valorizar los escenarios que esa proyección trae. El escenario de costo
  mínimo necesita las curvas λ(edad) por cohorte (lo que entrega 01_prediccion_fallas/04_insumos_lcc.R): un modelo
  externo que exporte esas curvas en el mismo formato puede reemplazar directamente a la binomial negativa.

Uso:     python 03_modelo_costos/06_proyeccion_externa.py
Salidas: resultados/modelo/proyeccion_estandar.csv; si hay externas: vp_proyecciones_externas.csv
"""
# %%
import sys

import numpy as np
import pandas as pd
from motor import C, emp_de, leer_bd

ALIAS = {"km_renovados": "km_repuestos", "km": "km_red", "año": "anio", "Empresa": "empresa"}
OBLIGATORIAS = ["red", "empresa", "escenario", "anio", "fallas", "km_repuestos"]


def leer_externa(ruta):
    d = pd.read_csv(ruta).rename(columns=ALIAS)
    faltan = [c for c in OBLIGATORIAS if c not in d]
    if faltan:
        raise ValueError(f"{ruta.name}: faltan las columnas {faltan} (formato en el encabezado de este script)")
    d["empresa"] = d.empresa.map(emp_de)
    d = d[d.empresa.notna()]
    d["modelo"] = d.get("modelo", ruta.stem)
    return d


def valorizar(d, multas=False):
    """OPEX, CAPEX y valor presente con la base de costos oficial (costos base)."""
    cr = leer_bd("costo_reposicion").set_index(["empresa", "red"]).uf_m
    cf = leer_bd("costo_falla").set_index(["red", "evento"]).uf_base
    p = leer_bd("parametros").set_index("parametro").valor["p_colapso_AS"]
    mu = leer_bd("multas").set_index("empresa")
    c_ev = {"AP": cf[("AP", "reparacion_falla")], "AS": (1 - p) * cf[("AS", "limpieza_obstruccion")] + p * cf[("AS", "colapso_colector")]}
    d = d.copy()
    d["t"] = d.anio - C.ANIO_BASE
    d["opex"] = d.fallas * [c_ev[r] + (mu.loc[e, "uf_por_falla_AP" if r == "AP" else "uf_por_obstruccion_AS"] if multas else 0)
                            for r, e in zip(d.red, d.empresa)]
    d["capex"] = d.km_repuestos * 1000 * [cr[(e, r)] for e, r in zip(d.empresa, d.red)]
    d["desc"] = (1 + C.R_DESCUENTO) ** -(d.t - 1)
    filas = []
    for H in C.HORIZONTES:
        b = d[(d.t >= 1) & (d.t <= H)]
        g = b.assign(vp_opex=b.opex * b.desc, vp_capex=b.capex * b.desc).groupby(["modelo", "red", "escenario", "empresa"], as_index=False)[["vp_opex", "vp_capex"]].sum()
        g["vp_total"], g["horizonte"], g["multas"] = g.vp_opex + g.vp_capex, H, multas
        filas.append(g)
    return pd.concat(filas, ignore_index=True)


# %%
if __name__ == "__main__":
    # 1. Mi proyección en formato estándar (curva base; costo mínimo con costos base, sin multas)
    fis = pd.read_parquet(C.RES_MODELO / "fisico_escenarios.parquet")
    fis = fis[fis.curva == "base"].groupby(["red", "escenario", "empresa", "anio"], as_index=False)[["fallas", "km_rep", "km"]].sum()
    ca = pd.read_parquet(C.RES_MODELO / "costos_anuales.parquet")
    cm = ca[(ca.escenario == "costo_minimo") & (ca.curva == "base") & (ca.nivel_costo == "base") & (~ca.multas)]
    cm = cm.groupby(["red", "escenario", "empresa", "anio"], as_index=False)[["fallas", "km_rep", "km"]].sum()
    propia = pd.concat([fis, cm]).rename(columns={"km_rep": "km_repuestos", "km": "km_red"})
    propia["modelo"] = "binomial_negativa_cohortes"
    propia[["modelo"] + OBLIGATORIAS + ["km_red"]].to_csv(C.RES_MODELO / "proyeccion_estandar.csv", index=False)
    print(f"Proyección propia en formato estándar: {len(propia):,} filas -> resultados/modelo/proyeccion_estandar.csv")

    # 2. Proyecciones externas, si las hay
    archivos = sorted(C.PROYECCION_EXTERNA.glob("*.csv"))
    if not archivos:
        print("No hay proyecciones externas en datos/proyeccion_externa/ (es opcional). Fin.")
        sys.exit(0)
    ext = pd.concat([leer_externa(f) for f in archivos], ignore_index=True)
    vp = pd.concat([valorizar(pd.concat([ext, propia]), m) for m in (False, True)], ignore_index=True)
    vp.to_csv(C.RES_MODELO / "vp_proyecciones_externas.csv", index=False)
    print(vp[(~vp.multas) & (vp.horizonte == 50)].groupby(["modelo", "escenario"])[["vp_opex", "vp_capex", "vp_total"]].sum().div(1e6).round(2).to_string())
