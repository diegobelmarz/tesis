"""
Paso 03.7 — Exportar los datos que leen los dashboards (local y web) a 05_dashboards/datos/.

Uso:     python 03_modelo_costos/07_exportar_dashboards.py
Los dashboards no recalculan la física: leen estas trayectorias y recalculan los costos al vuelo (calculo.py).

  prediccion_indicadores.csv  indicadores de Rodrigo por empresa (y total), red, escenario, curva y año:
                              fallas, fallas por 100 km, % de longitud con al menos una falla, edad promedio,
                              km repuestos y % de km sobre 75 años. Incluye lo observado 2017-2025.
  prediccion_material.csv     fallas y km por material (curva base), para el desglose.
  costos_datos.json           trayectorias físicas (escenarios fijos y grilla del costo mínimo) + base de costos oficial,
                              para que el dashboard de costos recalcule VP, OPEX, CAPEX, ROA y los criterios de colapso.
"""
import json

import numpy as np
import pandas as pd
from motor import C, leer_bd as bd
OUT = C.DASH / "datos"; OUT.mkdir(parents=True, exist_ok=True)
V = ["km", "fallas", "km_rep", "edad_km", "km_con_falla", "km_mayor75"]
fis = pd.read_parquet(C.RES_MODELO / "fisico_escenarios.parquet")
ca = pd.read_parquet(C.RES_MODELO / "costos_anuales.parquet")
cm = ca[(ca.escenario == "costo_minimo") & (ca.nivel_costo == "base") & (~ca.multas)][["empresa", "t", "anio", "red", "curva", "escenario"] + V]
obs = pd.read_parquet(C.RES_MODELO / "observado.parquet")

def indicadores(d, keys):
    g = d.groupby(keys, as_index=False)[[c for c in V if c in d.columns]].sum()
    tot = g.groupby([k for k in keys if k != "empresa"], as_index=False).sum(numeric_only=True); tot["empresa"] = "5 empresas"
    g = pd.concat([g, tot], ignore_index=True)
    g["fallas_100km"] = 100 * g.fallas / g.km; g["pct_km_con_falla"] = 100 * g.km_con_falla / g.km; g["edad_promedio"] = g.edad_km / g.km
    if "km_mayor75" in g: g["pct_km_mayor75"] = 100 * g.km_mayor75 / g.km
    return g

p = indicadores(pd.concat([fis, cm]), ["red", "curva", "escenario", "empresa", "anio"])
o = indicadores(obs, ["red", "empresa", "anio"]); o["escenario"] = "observado"; o["curva"] = "observado"; o["km_rep"] = np.nan   # sin dato observado comparable
cols = ["empresa", "red", "escenario", "curva", "anio", "km", "fallas", "fallas_100km", "pct_km_con_falla", "edad_promedio", "km_rep", "pct_km_mayor75"]
pr = pd.concat([o, p], ignore_index=True)[cols].sort_values(["empresa", "red", "escenario", "curva", "anio"])
pr.round({"km": 1, "fallas": 1, "fallas_100km": 2, "pct_km_con_falla": 2, "edad_promedio": 2, "km_rep": 2, "pct_km_mayor75": 2}).to_csv(OUT / "prediccion_indicadores.csv", index=False)

m = fis[fis.curva == "base"].groupby(["empresa", "red", "escenario", "material", "anio"], as_index=False)[["km", "fallas", "km_rep"]].sum()
om = obs.groupby(["empresa", "red", "material", "anio"], as_index=False)[["km", "fallas"]].sum(); om["escenario"] = "observado"
pd.concat([om, m], ignore_index=True).round(2).to_csv(OUT / "prediccion_material.csv", index=False)

# --- datos del dashboard de costos ---
def r4(x): return [float(f"{v:.5g}") for v in np.asarray(x, float)]
agg = fis.groupby(["curva", "red", "empresa", "escenario", "t"], as_index=False)[V].sum().sort_values("t")
F = {}
for (cu, red, e, esc), s in agg.groupby(["curva", "red", "empresa", "escenario"]):
    F.setdefault(cu, {}).setdefault(red, {}).setdefault(e, {})[esc] = {"fallas": r4(s.fallas), "km_rep": r4(s.km_rep), "km": r4(s.km),
                                                                       "edad": r4(s.edad_km / s.km), "km_mayor75": r4(s.km_mayor75)}
g = pd.read_parquet(C.RES_MODELO / "fisico_costo_minimo.parquet").groupby(["curva", "red", "empresa", "k", "t"], as_index=False)[V].sum().sort_values("t")
G = {}
for (cu, red, e, k), s in g.groupby(["curva", "red", "empresa", "k"]):
    G.setdefault(cu, {}).setdefault(red, {}).setdefault(e, {})[str(k)] = {"fallas": r4(s.fallas), "km_rep": r4(s.km_rep)}
def tabla(n): return json.loads(bd(n).to_json(orient="records", force_ascii=False))
datos = {"meta": {"empresas": C.EMPRESAS, "redes": ["AP", "AS"], "anio_inicial": C.ANIO_BASE + 1, "T": int(agg.t.max()),
                  "horizontes": C.HORIZONTES, "k_grid": sorted(int(k) for k in g.k.unique()), "r_costo_minimo": C.R_DESCUENTO,
                  "vida_contable": C.VIDA_CONTABLE, "curvas": sorted(F)},
         "escenarios": tabla("escenarios"), "fisico": F, "costo_minimo": G,
         "bd_oficial": {t: tabla(t) for t in ["parametros", "costo_reposicion", "costo_falla", "multas", "tasa_reposicion_promedio", "financiero_2025", "umbrales_colapso", "referencias_rentabilidad", "fuentes"]}}
(OUT / "costos_datos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
for f in sorted(OUT.iterdir()): print(f.name, f"{f.stat().st_size/1e6:.2f} MB")
