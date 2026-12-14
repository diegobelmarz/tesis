"""Fase 6.6 — Alcantarillado estructural (falla de colector, código 2; opcional cámaras, código 15).

NO SE PUEDE CORRER CON LOS ARCHIVOS DISPONIBLES: el panel AS trae n_fallas ya agregado (falla OBJETIVO, que incluye
obstrucciones) y el archivo de asignación espacial (asignacion_AS.parquet) trae id_evento → ID_Tramo pero no el motivo.
Este script queda listo para cuando llegue el PR013 AS a nivel de evento con su Clasificación Motivo.

Entrada extra: CSV con columnas id_evento, codigo_motivo (el mismo id_evento de asignacion_AS.parquet).
Uso: python3 as_estructural.py <motivos.csv> <dir_salida> [codigos=2]   (p. ej. codigos=2,15)
Salida: conteo por empresa, material y año con km expuestos; binomial negativa agrupada; λ(edad); validación 2025.
"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as CFG
import sys, glob, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
mot_path, OUT = sys.argv[1], sys.argv[2]
COD = [int(c) for c in (sys.argv[3] if len(sys.argv) > 3 else "2").split(",")]
MAT = ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]
asig = pd.read_parquet(glob.glob(str(CFG.ASIGNACION["AS"]))[0],
                       columns=["id_evento", "empresa", "anio", "ID_Tramo", "metodo"])
mot = pd.read_csv(mot_path)
ev = asig.merge(mot, on="id_evento", how="inner")
ev = ev[ev.codigo_motivo.isin(COD) & (ev.metodo != "sin_asignar")]
ev["ID_Tramo"] = ev.ID_Tramo.astype(str)
n_ev = ev.groupby(["empresa", "ID_Tramo", "anio"]).size().rename("n_estr").reset_index()

p = pd.read_csv(str(CFG.PANEL_CSV["AS"]), dtype={"ID_Tramo": str},
                usecols=["empresa", "ID_Tramo", "orden_generacion", "anio", "particion", "edad", "material_grupo", "diametro_mm", "longitud_m"])
p = p[(p.orden_generacion == 0) & p.particion.isin(["entrenamiento", "validacion"]) & p.material_grupo.isin(MAT)]
p = p.merge(n_ev, on=["empresa", "ID_Tramo", "anio"], how="left").fillna({"n_estr": 0})
# nota: la falla se asigna a la generación vigente del tramo; las de generaciones anteriores quedan fuera (minoría, ver T6_14)

c = p.groupby(["empresa", "material_grupo", "anio"]).agg(km=("longitud_m", lambda x: x.sum() / 1000), fallas=("n_estr", "sum")).reset_index()
c["fallas_km_anio"] = c.fallas / c.km; c.to_csv(f"{OUT}/T6_21_as_estructural_conteos.csv", index=False, encoding="utf-8-sig")

tr = p[(p.particion == "entrenamiento") & (p.anio >= 2021)].copy(); va = p[p.particion == "validacion"].copy()
for d in (tr, va): d["log_diam"] = np.log(d.diametro_mm); d["log_long"] = np.log(d.longitud_m)
f = "n_estr ~ C(material_grupo) + C(material_grupo):edad + log_diam + C(empresa)"
pois = smf.glm(f, data=tr, family=sm.families.Poisson(), offset=tr.log_long).fit()
mu = pois.fittedvalues; alpha = max(1e-6, ((tr.n_estr - mu) ** 2 - tr.n_estr).sum() / (mu ** 2).sum())  # momentos
nb = smf.glm(f, data=tr, family=sm.families.NegativeBinomial(alpha=alpha), offset=tr.log_long).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(tr.empresa + tr.ID_Tramo)[0]})
co = pd.DataFrame({"termino": nb.params.index, "estimador": nb.params, "error_std": nb.bse, "irr": np.exp(nb.params),
                   "irr_ic95_inf": np.exp(nb.params - 1.96 * nb.bse), "irr_ic95_sup": np.exp(nb.params + 1.96 * nb.bse)})
co.to_csv(f"{OUT}/T6_22_as_estructural_coeficientes.csv", index=False, encoding="utf-8-sig")
cur = pd.DataFrame([(m, e) for m in MAT for e in range(101)], columns=["material_grupo", "edad"])
cur["empresa"] = "AGUAS ANDINAS"; cur["log_diam"] = cur.material_grupo.map(tr.groupby("material_grupo").log_diam.median())
cur["lambda_km"] = nb.predict(cur, offset=np.full(len(cur), np.log(1000.0)))
cur.to_csv(f"{OUT}/T6_24_as_estructural_lambda_edad.csv", index=False, encoding="utf-8-sig")
va["pred"] = nb.predict(va, offset=va.log_long)
val = va.groupby("material_grupo").agg(obs=("n_estr", "sum"), pred=("pred", "sum")).reset_index()
val.loc[len(val)] = ["TOTAL", va.n_estr.sum(), va.pred.sum()]; val["obs_pred"] = val.obs / val.pred
val.to_csv(f"{OUT}/T6_23_as_estructural_validacion_2025.csv", index=False, encoding="utf-8-sig")
print(co.round(3).to_string()); print(val.round(3).to_string()); print("alfa (1/θ) =", round(alpha, 3), "| fallas de entrenamiento =", int(tr.n_estr.sum()))
