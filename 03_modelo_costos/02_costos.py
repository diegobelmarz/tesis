"""
Paso 03.2 — Costos anuales (OPEX y CAPEX) y valor presente por empresa, red y escenario.

  OPEX_t  = fallas_t × costo por evento   (+ multa esperada por evento, en el caso "con multas")
  CAPEX_t = km repuestos_t × 1.000 × costo de reposición (UF/m) de la empresa (PR032)
  VP_H    = Σ_{t ≤ H} (OPEX_t + CAPEX_t) / 1,07^(t−1),   H = 35, 50 y 75 años

Casos que corro: costo por evento bajo / base / alto; con y sin multas (en la memoria muestro ambos: la profesora
guía pidió excluirlas y el supervisor incluirlas); las cuatro curvas de falla. El costo mínimo se recalcula con los
costos reales de cada empresa (programación dinámica con horizonte interno de 150 años).

Por qué la tasa de 7 %: es la tasa mínima de costo de capital del DFL 70 (art. 5), la que el regulador usa para la
empresa modelo; descontar a una tasa menor (p. ej. una tasa social) haría más atractivo reponer antes. Queda como
sensibilidad en el dashboard.

Uso:     python 03_modelo_costos/02_costos.py      (~5 minutos)
Salidas: resultados/modelo/costos_anuales.parquet, vp_escenarios.parquet
"""
# %%
import numpy as np
import pandas as pd
from motor import C, CURVAS, Red, costo_minimo, simular, leer_bd

T = C.T_PROYECCION
VARS = ["km", "fallas", "km_rep", "edad_km", "km_con_falla", "km_mayor75"]
cr = leer_bd("costo_reposicion").set_index(["empresa", "red"]).uf_m
cf = leer_bd("costo_falla").set_index(["red", "evento"])
mu = leer_bd("multas").set_index("empresa")
p_col = leer_bd("parametros").set_index("parametro").valor["p_colapso_AS"]


def c_evento(red, nivel):
    if red == "AP":
        return cf.loc[("AP", "reparacion_falla"), f"uf_{nivel}"]
    return (1 - p_col) * cf.loc[("AS", "limpieza_obstruccion"), f"uf_{nivel}"] + p_col * cf.loc[("AS", "colapso_colector"), f"uf_{nivel}"]


def multa(emp, red):
    return mu.loc[emp, "uf_por_falla_AP" if red == "AP" else "uf_por_obstruccion_AS"]


# %%
if __name__ == "__main__":
    fis = pd.read_parquet(C.RES_MODELO / "fisico_escenarios.parquet")
    fis = fis.groupby(["red", "curva", "escenario", "empresa", "t", "anio"], as_index=False)[VARS].sum()
    filas = []
    for nivel in ["bajo", "base", "alto"]:
        for con_multas in [False, True]:
            f = fis.copy()
            f["nivel_costo"], f["multas"] = nivel, con_multas
            f["c_evento"] = [c_evento(r, nivel) for r in f.red]
            f["c_multa"] = [multa(e, r) if con_multas else 0.0 for e, r in zip(f.empresa, f.red)]
            filas.append(f)
            for red_n in C.REDES:
                for curva in CURVAS:
                    red = Red(red_n, curva)
                    cF = np.array([c_evento(red_n, nivel) + (multa(e, red_n) if con_multas else 0) for e in red.emp])
                    cR = np.array([cr[(e, red_n)] for e in red.emp])      # UF por metro
                    o = simular(red, {"regla": "optimo"}, T, D=costo_minimo(red, cF, cR))
                    o = o.groupby(["empresa", "t", "anio"], as_index=False)[VARS].sum()
                    o["red"], o["curva"], o["escenario"], o["nivel_costo"], o["multas"] = red_n, curva, "costo_minimo", nivel, con_multas
                    o["c_evento"] = c_evento(red_n, nivel)
                    o["c_multa"] = [multa(e, red_n) if con_multas else 0.0 for e in o.empresa]
                    filas.append(o)
    a = pd.concat(filas, ignore_index=True)
    a["c_rep_uf_m"] = [cr[(e, r)] for e, r in zip(a.empresa, a.red)]
    a["opex_reparacion"] = a.fallas * a.c_evento
    a["opex_multas"] = a.fallas * a.c_multa
    a["capex"] = a.km_rep * 1000 * a.c_rep_uf_m
    a["desc"] = (1 + C.R_DESCUENTO) ** -(a.t - 1)
    a.to_parquet(C.RES_MODELO / "costos_anuales.parquet", index=False)

    vp = []
    for H in C.HORIZONTES:
        b = a[a.t <= H].assign(vp_opex=lambda x: (x.opex_reparacion + x.opex_multas) * x.desc, vp_capex=lambda x: x.capex * x.desc)
        g = b.groupby(["red", "curva", "escenario", "nivel_costo", "multas", "empresa"], as_index=False).agg(
            vp_opex=("vp_opex", "sum"), vp_capex=("vp_capex", "sum"), km_repuestos=("km_rep", "sum"), fallas_total=("fallas", "sum"))
        g["horizonte"] = H
        g["vp_total"] = g.vp_opex + g.vp_capex
        vp.append(g)
    vp = pd.concat(vp)
    vp.to_parquet(C.RES_MODELO / "vp_escenarios.parquet", index=False)
    s = vp[(vp.curva == "base") & (vp.nivel_costo == "base")].groupby(["horizonte", "multas", "escenario"])[["vp_opex", "vp_capex", "vp_total"]].sum() / 1e6
    print("Valor presente, 5 empresas, AP + AS, curva y costos base (MM UF):")
    print(s.round(2).to_string())
