"""
Prueba: ¿la pendiente de edad es la misma en las cinco empresas?

La binomial negativa del paso 01 estima una pendiente de edad por material, común a las cinco empresas (cada empresa
tiene su propio nivel por año). Esta prueba revisa ese supuesto con un modelo más simple y rápido: una regresión de
Poisson sobre celdas agregadas (empresa × material × año × edad), con la longitud como exposición, sin los tubos con
año de instalación dudoso y con 2017-2024 (los mismos años de ajuste).

  M0: nivel por empresa × material + nivel por empresa × año + pendiente de edad por material (supuesto actual)
  M1: igual, pero con pendiente de edad por empresa × material

La diferencia de devianza, corregida por sobredispersión (devianza de Pearson / gl de M1), da una prueba F.
No reemplaza al modelo del paso 01: sirve para dimensionar cuánto cambia la pendiente entre empresas.

Uso:     python 04_analisis/fase6/pendiente_por_empresa.py
Salida:  resultados/analisis/fase6/T6_14_pendiente_por_empresa.csv
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config as cfg  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
import statsmodels.formula.api as smf  # noqa: E402
from scipy.stats import f as dist_f  # noqa: E402

MATERIALES = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
              "AS": ["Hormigón Simple", "Cemento Comprimido", "PVC", "HDPE"]}
ANIOS = {"AP": (2017, 2024), "AS": (2021, 2024)}

filas = []
for red in cfg.REDES:
    p = pd.read_parquet(cfg.PANEL[red], columns=["empresa", "anio", "n_fallas", "edad", "material_grupo", "longitud_m",
                                                "anio_instalacion_sospechoso"])
    a0, a1 = ANIOS[red]
    p = p[p.anio.between(a0, a1) & ~p.anio_instalacion_sospechoso.astype(bool) & p.material_grupo.isin(MATERIALES[red])]
    p["edad_c"] = p.edad.clip(0, 90)
    g = p.groupby(["empresa", "material_grupo", "anio", "edad_c"], observed=True).agg(
        f=("n_fallas", "sum"), km=("longitud_m", lambda x: x.sum() / 1000)).reset_index()
    g = g[g.km > 0].assign(emp=lambda x: x.empresa.astype(str), mat=lambda x: x.material_grupo.astype(str))
    # Combinaciones empresa × material con pocas fallas no permiten estimar una pendiente propia: se excluyen de ambos
    # modelos para que la comparación sea sobre los mismos datos.
    n = g.groupby(["emp", "mat"]).f.transform("sum")
    g = g[n >= 30]
    off = np.log(g.km)
    m0 = smf.glm("f ~ C(emp):C(mat) + C(emp):C(anio) + C(mat):edad_c", data=g, family=sm.families.Poisson(), offset=off).fit()
    m1 = smf.glm("f ~ C(emp):C(mat) + C(emp):C(anio) + C(emp):C(mat):edad_c", data=g, family=sm.families.Poisson(), offset=off).fit()
    phi = m1.pearson_chi2 / m1.df_resid
    gl = m0.df_resid - m1.df_resid
    F = (m0.deviance - m1.deviance) / gl / phi
    p_valor = dist_f.sf(F, gl, m1.df_resid)
    print(f"{red}: F = {F:.1f} con {gl:.0f} gl, p = {p_valor:.2g}, sobredispersión {phi:.2f}")
    for k, v in m0.params.items():
        if ":edad_c" in k:
            mat = k.split("[")[1].split("]")[0]
            filas.append({"red": red, "material": mat, "empresa": "Común (M0)", "pendiente_pct_anual": 100 * (np.exp(v) - 1),
                          "F": F, "gl": gl, "p_valor": p_valor})
    for k, v in m1.params.items():
        if ":edad_c" in k:
            emp = k.split("[")[1].split("]")[0]
            mat = k.split("[")[2].split("]")[0]
            filas.append({"red": red, "material": mat, "empresa": emp, "pendiente_pct_anual": 100 * (np.exp(v) - 1),
                          "F": F, "gl": gl, "p_valor": p_valor})

o = pd.DataFrame(filas)
out = cfg.RES_ANALISIS / "fase6"
out.mkdir(parents=True, exist_ok=True)
o.to_csv(out / "T6_14_pendiente_por_empresa.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 200)
print(o.pivot_table(index=["red", "material"], columns="empresa", values="pendiente_pct_anual").round(2).to_string())
