"""Fase 6.5e — ¿Por qué el PVC de agua potable tiene elasticidad al diámetro positiva? Composición y especificaciones alternativas.

Por memoria, se ajusta una cuasi-Poisson sobre celdas agregadas (empresa-año × edad × diámetro × dudoso): la estimación
puntual de una Poisson con offset es idéntica con datos agregados o por tramo-año, y la escala de Pearson corrige la
sobredispersión de los errores. No hay errores robustos por tubo (se pierden al agregar), así que los IC son aproximados.
Mismo entrenamiento que la binomial negativa final (2017–2024, sin empresa-año excluidos).
"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as CFG
import pathlib
import numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
OUT = str(CFG.RES_ANALISIS / "fase6/") + "/"; NB = str(CFG.pred() / "nb" / "AP") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
guardar = lambda df, n: df.to_csv(OUT + n, index=False, encoding="utf-8-sig")
theta = pd.read_csv(NB + "metricas_ajuste.csv").set_index("modelo").theta["nb"]
p = pd.read_csv(str(CFG.PANEL_CSV["AP"]), dtype={"ID_Tramo": str},
                usecols=["empresa", "ID_Tramo", "orden_generacion", "anio", "particion", "n_fallas", "edad", "anio_instalacion",
                         "material_grupo", "diametro_mm", "longitud_m", "anio_instalacion_sospechoso"])
p = p[(p.material_grupo == "PVC") & p.particion.isin(["entrenamiento", "validacion"])].copy()
rel = pd.read_csv(NB + "anios_instalacion_relleno.csv")[["empresa", "anio_instalacion"]].assign(relleno=True)
p = p.merge(rel, on=["empresa", "anio_instalacion"], how="left")
p["dudoso"] = (p.relleno.fillna(False).astype(bool) | p.anio_instalacion_sospechoso.astype(str).str.lower().eq("true")).astype(int)
p["edad_m"] = np.where(p.dudoso == 1, 0, p.edad)            # misma convención que el modelo final
p["log_diam"] = np.log(p.diametro_mm); p["log_long"] = np.log(p.longitud_m)
p["empresa_anio"] = p.empresa + " " + np.minimum(p.anio, 2024).astype(str)
p["banda_diam"] = pd.cut(p.diametro_mm, [0, 75, 110, 160, 250, 2000], labels=["≤75", "90–110", "125–160", "200–250", "≥315"])
p["banda_edad"] = pd.cut(p.edad, [-1, 10, 20, 30, 40, 200], labels=["0–10", "11–20", "21–30", "31–40", ">40"])

# composición diámetro × edad × empresa (red 2017–2024, sin dudosos)
c = p[(p.particion == "entrenamiento") & (p.dudoso == 0)].groupby(["empresa", "banda_diam", "banda_edad"], observed=True) \
     .agg(km_anio=("longitud_m", lambda x: x.sum() / 1000), fallas=("n_fallas", "sum"), edad_media=("edad", "mean")).reset_index()
c["fallas_km_anio"] = np.where(c.km_anio >= 20, c.fallas / c.km_anio, np.nan)
guardar(c.round(4), "T6_19_pvc_AP_composicion_diametro_edad_empresa.csv")
c2 = p[(p.particion == "entrenamiento") & (p.dudoso == 0)].groupby(["empresa", "banda_diam"], observed=True) \
      .agg(km_anio=("longitud_m", lambda x: x.sum() / 1000), fallas=("n_fallas", "sum"), edad_media=("edad", "mean")).reset_index()
c2["fallas_km_anio"] = c2.fallas / c2.km_anio; c2["pct_km_empresa"] = 100 * c2.km_anio / c2.groupby("empresa").km_anio.transform("sum")
guardar(c2.round(4), "T6_19b_pvc_AP_diametro_por_empresa.csv")

tr = p[p.particion == "entrenamiento"]
claves = ["empresa", "empresa_anio", "anio", "edad_m", "diametro_mm", "banda_diam", "dudoso"]
agg = tr.groupby(claves, observed=True).agg(n_fallas=("n_fallas", "sum"), L=("longitud_m", "sum")).reset_index()
agg = agg[agg.L > 0]; agg["log_diam"] = np.log(agg.diametro_mm); agg["log_long"] = np.log(agg.L)
print("celdas", len(agg), flush=True)
def ajustar(formula, d, nombre):
    m = smf.glm(formula, data=d, family=sm.families.Poisson(), offset=d.log_long).fit(scale="X2")
    r = pd.DataFrame({"termino": m.params.index, "estimador": m.params.values, "error_std": m.bse.values, "p_valor": m.pvalues.values})
    print(nombre, "listo; escala", round(m.scale, 2), flush=True); return r.assign(especificacion=nombre, escala_pearson=m.scale)
res = [ajustar("n_fallas ~ edad_m + log_diam + C(empresa_anio) + dudoso", agg, "1. Como el modelo final (solo PVC)"),
       ajustar("n_fallas ~ edad_m + log_diam + log_diam:C(empresa) + C(empresa_anio) + dudoso", agg, "2. + interacción empresa × log(diámetro)"),
       ajustar("n_fallas ~ edad_m + C(banda_diam) + C(empresa_anio) + dudoso", agg, "3. Diámetro por rango"),
       ajustar("n_fallas ~ edad_m + log_diam + C(empresa_anio)", agg[agg.dudoso == 0], "4. Como el final, sin tubos dudosos")]
for e, d in agg.groupby("empresa"):
    res.append(ajustar("n_fallas ~ edad_m + log_diam + C(anio)" + (" + dudoso" if d.dudoso.nunique() > 1 else ""), d, f"5. Solo {e}"))
res = pd.concat(res)
res = res[res.termino.str.contains("diam") | (res.termino == "edad_m")]
res["ic95_inf"] = res.estimador - 1.96 * res.error_std; res["ic95_sup"] = res.estimador + 1.96 * res.error_std
guardar(res.round(4), "T6_20_pvc_AP_elasticidad_diametro_especificaciones.csv")
pd.set_option("display.width", 250); print(c2.round(3).to_string()); print(res.round(3).to_string())
