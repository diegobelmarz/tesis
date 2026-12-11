"""
Paso 03.3 — Costo de equilibrio y reposición óptima según la razón de costos k.

La pregunta: ¿cuánto tendría que costar una falla para que lo óptimo fuera reponer lo que hoy reponen las empresas
(o el 1,33 % tarifario)? Como la decisión de costo mínimo depende solo de k = costo por evento / costo por metro,
la respuesta sale de la grilla de k del paso 03.1, sin volver a optimizar:

  1. para cada k de la grilla calculo la tasa de reposición promedio que elige el óptimo en el horizonte;
  2. busco el k que da la tasa meta (interpolación en escala log);
  3. costo de equilibrio = k × costo por metro de la empresa, y lo comparo con el costo actual por evento.

Salida adicional pedida por el profesor co-guía: la tabla tasa óptima vs k ("reposicion_optima_vs_k.csv"), que
permite leer el resultado con valores de referencia de k sin depender de los costos unitarios de cada empresa.

Uso:     python 03_modelo_costos/03_equilibrio.py
Salidas: resultados/modelo/equilibrio.parquet / .csv, reposicion_optima_vs_k.csv
"""
# %%
import numpy as np
import pandas as pd
from motor import C, leer_bd

g = pd.read_parquet(C.RES_MODELO / "fisico_costo_minimo.parquet")
cr = leer_bd("costo_reposicion").set_index(["empresa", "red"]).uf_m
prom = leer_bd("tasa_reposicion_promedio").set_index(["empresa", "red"]).pct
cf = leer_bd("costo_falla").set_index(["red", "evento"]).uf_base
p = leer_bd("parametros").set_index("parametro").valor["p_colapso_AS"]
actual = {"AP": cf[("AP", "reparacion_falla")], "AS": (1 - p) * cf[("AS", "limpieza_obstruccion")] + p * cf[("AS", "colapso_colector")]}

# %%
if __name__ == "__main__":
    filas, curva_k = [], []
    for H in C.HORIZONTES:
        x = g[g.t <= H].groupby(["red", "curva", "empresa", "k", "t"], as_index=False)[["km_rep", "km"]].sum()  # suma materiales
        x = x.groupby(["red", "curva", "empresa", "k"]).agg(km_rep=("km_rep", "sum"), km=("km", "first")).reset_index()
        x["tasa_pct"] = 100 * x.km_rep / H / x.km
        x["horizonte"] = H
        curva_k.append(x)
        for (red, curva, emp), s in x.groupby(["red", "curva", "empresa"]):
            s = s.sort_values("k")
            for meta_n, meta in [("tasa_observada", prom[(emp, red)]), ("tarifaria_1_33", 4 / 3)]:
                ok = np.where(s.tasa_pct.values >= meta)[0]
                if len(ok) == 0:
                    k_eq = np.nan                         # ni con k = 3.000 el óptimo llega a esa tasa
                elif ok[0] == 0:
                    k_eq = s.k.values[0]
                else:
                    i = ok[0]
                    k0, k1, y0, y1 = s.k.values[i - 1], s.k.values[i], s.tasa_pct.values[i - 1], s.tasa_pct.values[i]
                    k_eq = float(np.exp(np.log(k0) + (meta - y0) / (y1 - y0) * (np.log(k1) - np.log(k0))))
                uf = k_eq * cr[(emp, red)]
                filas.append({"horizonte": H, "red": red, "curva": curva, "empresa": emp, "meta": meta_n, "tasa_meta_pct": meta,
                              "k_equilibrio_m": k_eq, "k_actual_m": actual[red] / cr[(emp, red)], "costo_evento_equilibrio_uf": uf,
                              "costo_evento_actual_uf": actual[red], "veces_actual": uf / actual[red]})
    o = pd.DataFrame(filas)
    o.to_parquet(C.RES_MODELO / "equilibrio.parquet", index=False)
    o.to_csv(C.RES_MODELO / "equilibrio.csv", index=False)
    pd.concat(curva_k).to_csv(C.RES_MODELO / "reposicion_optima_vs_k.csv", index=False)
    pd.set_option("display.width", 200)
    print(o[(o.curva == "base") & (o.horizonte == 50)].pivot_table(index=["red", "empresa"], columns="meta",
          values=["costo_evento_equilibrio_uf", "veces_actual", "k_actual_m"]).round(1).to_string())
