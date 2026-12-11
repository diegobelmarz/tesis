"""
Paso 03.0 — Lo observado 2017-2025 y dos insumos del indicador "% de la red con al menos una falla".

1. Indicadores observados por empresa, red, material y año (km, fallas, km de tramos con ≥1 falla, edad promedio).
   Son el tramo histórico de los gráficos y el punto de contraste de la proyección (el año 1 de la proyección debe
   parecerse a lo observado en el último año; si no, algo está mal en los insumos).
2. Largo de los tramos por cohorte: 10 cuantiles de la distribución del largo, ponderados por km.
3. θ de la binomial negativa de cada red (dispersión).

Por qué 2 y 3: el supervisor pidió proyectar el % de la longitud de la red que tiene al menos una falla en el año.
Ese % depende de cómo cada empresa divide su red en tramos (un tramo que falla cuenta entero) y de que las fallas se
concentran en pocos tramos. Con el largo medio y Poisson la proyección daba la mitad de lo observado; con los cuantiles
y la binomial negativa calza (AP: 1,51 % observado en 2025 vs 1,52 % proyectado en 2026).

Uso:     python 03_modelo_costos/00_observado.py
Salidas: resultados/modelo/observado.parquet, largo_tramos_cohorte.csv, theta_nb.csv
"""
# %%
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from comun import emp_de  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

C.RES_MODELO.mkdir(parents=True, exist_ok=True)

# %% 1. Observado
partes = []
for r in C.REDES:
    d = pq.read_table(C.PANEL[r], columns=["empresa", "anio", "material_grupo", "n_fallas", "longitud_m", "edad"]).to_pandas()
    d["empresa"] = d.empresa.astype(str).map(emp_de)
    d["material_grupo"] = d.material_grupo.astype(str)
    d["km"] = d.longitud_m.astype("float64") / 1000
    d["km_con_falla"] = d.km * (d.n_fallas > 0)
    d["edad_km"] = d.edad.astype("float64") * d.km
    d["n_fallas"] = d.n_fallas.astype("int64")
    g = d.groupby(["empresa", "material_grupo", "anio"], as_index=False, observed=True)[["km", "n_fallas", "km_con_falla", "edad_km"]].sum()
    g = g.rename(columns={"n_fallas": "fallas", "material_grupo": "material"})
    g["red"] = r
    partes.append(g)
    del d
obs = pd.concat(partes, ignore_index=True)
obs.to_parquet(C.RES_MODELO / "observado.parquet", index=False)
t = obs.groupby(["red", "empresa", "anio"])[["km", "fallas", "km_con_falla"]].sum()
t["fallas_100km"] = 100 * t.fallas / t.km
t["pct_km_con_falla"] = 100 * t.km_con_falla / t.km
print(t.loc[(slice(None), slice(None), [C.ANIO_INICIO_PANEL, C.ANIO_FIN_PANEL]), ["km", "fallas", "fallas_100km", "pct_km_con_falla"]].round(2).to_string())

# %% 2. Largo de tramos por cohorte (red vigente en el año base)
Q = np.arange(0.05, 1, 0.1)    # cada cuantil representa el 10 % de los km de la cohorte
filas = []
for r in C.REDES:
    ci = pd.read_csv(C.insumos("base") / r / "cohortes_info.csv")
    d = pq.read_table(C.PANEL[r], columns=["empresa", "anio", "material_grupo", "diametro_mm", "longitud_m"]).to_pandas()
    d = d[d.anio == C.ANIO_BASE]
    d["empresa"], d["material_grupo"] = d.empresa.astype(str), d.material_grupo.astype(str)
    d = d.merge(ci[["cohorte_id", "empresa", "material_grupo", "diametro_mm"]], on=["empresa", "material_grupo", "diametro_mm"])
    for c, s in d.groupby("cohorte_id"):
        largo = np.sort(s.longitud_m.values.astype(float))
        peso_acum = np.cumsum(largo) / largo.sum()
        filas.append([r, c] + list(np.interp(Q, peso_acum, largo)))
pd.DataFrame(filas, columns=["red", "cohorte_id"] + [f"q{i}" for i in range(10)]).to_csv(C.RES_MODELO / "largo_tramos_cohorte.csv", index=False)

# %% 3. θ de la binomial negativa (de la corrida en R; si no se corrió, del respaldo)
th = []
for r in C.REDES:
    m = pd.read_csv(C.metricas_nb(r))
    th.append({"red": r, "theta": float(m.loc[m.modelo == "nb", "theta"].iloc[0])})
pd.DataFrame(th).to_csv(C.RES_MODELO / "theta_nb.csv", index=False)
print(pd.DataFrame(th).to_string(index=False))
