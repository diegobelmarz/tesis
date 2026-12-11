"""Fase 6.2b — XGBoost táctico SIN coordenadas (misma preparación que xgb_benchmark.py).

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
XGBoost Poisson con exposición (base_margin = log longitud), dos variantes.

(a) cohortes: edad, material, diámetro, empresa, año (+ marca de año dudoso, la misma información que la binomial negativa)
(b) táctico:  (a) + fallas del tubo en los 3 años previos + años desde la última falla + coordenadas x, y

Mismo entrenamiento y validación que la binomial negativa (02_binomial_negativa.Rmd):
particion entrenamiento/validacion, materiales del modelo, AS desde 2021; el táctico desde 2020 (ventana de 3 años completa).
Uso: python3 xgb_benchmark.py <red> <dir_nb_final> <dir_salida>
"""
import sys, time, glob, numpy as np, pandas as pd, xgboost as xgb

red, NB, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
MAT = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
       "AS": ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]}[red]
PANEL = str(C.PANEL_CSV[red])
RAW = glob.glob(str(C.PANEL_SIN_IMPUTAR[red]))
RAW = [f for f in RAW if "ML" not in f][0]
anio_min = 2021 if red == "AS" else 2017
anio_hist = max(anio_min, 2020)
SEMILLA = 2025
t_ini = time.time()

cols = ["empresa", "ID_Tramo", "orden_generacion", "anio", "particion", "n_fallas", "edad", "anio_instalacion",
        "material_grupo", "diametro_mm", "longitud_m", "anio_instalacion_sospechoso"]
p = pd.read_csv(PANEL, usecols=cols, dtype={"ID_Tramo": str, "empresa": "category", "material_grupo": "category", "particion": "category",
                                             "anio": "int16", "n_fallas": "int16", "edad": "int16", "orden_generacion": "int8"})
p["tid"] = p.groupby(["empresa", "ID_Tramo", "orden_generacion"], sort=False, observed=True).ngroup()  # llave entera (ahorra memoria)
p = p.sort_values(["tid", "anio"]).reset_index(drop=True)

# historial (sobre el panel completo, como f_prev3 en la binomial negativa)
g = p.groupby("tid", sort=False)
p["f_prev3"] = 0
for k in (1, 2, 3):
    lag_f, lag_a = g.n_fallas.shift(k), g.anio.shift(k)
    p["f_prev3"] += np.where(lag_a >= p.anio - 3, lag_f.fillna(0), 0).astype(int)
ult = p.anio.where(p.n_fallas > 0)
p["anio_ult_falla"] = ult.groupby(p.tid).shift(1)
p["anio_ult_falla"] = p.groupby("tid").anio_ult_falla.ffill()
p["anios_desde_ult_falla"] = p.anio - p.anio_ult_falla          # NaN si no ha fallado en la ventana
p.drop(columns=["anio_ult_falla"], inplace=True)

# filtros de la binomial negativa
p = p[p.particion.isin(["entrenamiento", "validacion"]) & p.material_grupo.isin(MAT)]
p = p[(p.particion == "validacion") | (p.anio >= anio_min)].copy()
p["material_grupo"] = p.material_grupo.cat.remove_unused_categories(); p["empresa"] = p.empresa.cat.remove_unused_categories()

# marca de año dudoso (misma regla que la binomial negativa)
rel = pd.read_csv(f"{NB}/anios_instalacion_relleno.csv")[["empresa", "anio_instalacion"]].assign(relleno=True)
p = p.merge(rel, on=["empresa", "anio_instalacion"], how="left")
p["anio_dudoso"] = (p.relleno.fillna(False).astype(bool) | p.anio_instalacion_sospechoso.astype(str).str.lower().eq("true")
                    | ((p.material_grupo == "Asbesto Cemento") & (p.anio_instalacion >= 2001))).astype(int)

# coordenadas del tramo (panel espacial del equipo de datos)
xy = pd.read_parquet(RAW, columns=["empresa", "ID_Tramo", "x_centroide", "y_centroide"]).drop_duplicates(["empresa", "ID_Tramo"])
xy["ID_Tramo"] = xy.ID_Tramo.astype(str)
p = p.merge(xy, on=["empresa", "ID_Tramo"], how="left")
pct_sin_xy = 100 * p.x_centroide.isna().mean()

for c in ["material_grupo", "empresa"]:
    p[c] = p[c].astype(str).astype("category")   # los merge devuelven object
p["log_long"] = np.log(p.longitud_m)
FA = ["edad", "material_grupo", "diametro_mm", "empresa", "anio", "anio_dudoso"]
FB = FA + ["f_prev3", "anios_desde_ult_falla"]   # sin x, y
PAR = dict(objective="count:poisson", eta=0.08, max_depth=6, min_child_weight=20, subsample=0.8,
           colsample_bytree=0.8, tree_method="hist", nthread=2, seed=SEMILLA, max_cat_to_onehot=1)

def ajustar(d, feats, nombre):
    """Rondas por parada temprana con 2024 como validación interna; luego reajuste en todo el entrenamiento."""
    t0 = time.time()
    a, b = d[d.anio < 2024], d[d.anio == 2024]
    da = xgb.DMatrix(a[feats], label=a.n_fallas, base_margin=a.log_long, enable_categorical=True)
    db = xgb.DMatrix(b[feats], label=b.n_fallas, base_margin=b.log_long, enable_categorical=True)
    m0 = xgb.train(PAR, da, num_boost_round=1500, evals=[(db, "v2024")], early_stopping_rounds=50, verbose_eval=False)
    n = m0.best_iteration + 1
    dall = xgb.DMatrix(d[feats], label=d.n_fallas, base_margin=d.log_long, enable_categorical=True)
    m = xgb.train(PAR, dall, num_boost_round=n)
    mins = (time.time() - t0) / 60
    print(red, nombre, "rondas", n, "min", round(mins, 1), flush=True)
    return m, n, mins

tr = p[p.particion == "entrenamiento"]; va = p[p.particion == "validacion"].copy()
va["id_tubo"] = va.empresa.astype(str) + "|" + va.ID_Tramo + "|" + va.orden_generacion.astype(str)
mb, nb_, tb = ajustar(tr[tr.anio >= anio_hist], FB, "tactico_sin_xy")
va_pred = va.assign(anio=2024)
va["mu_xgb_tactico_sin_xy"] = mb.predict(xgb.DMatrix(va_pred[FB], base_margin=va_pred.log_long, enable_categorical=True))
va[["id_tubo", "mu_xgb_tactico_sin_xy"]].to_csv(f"{OUT}/xgb_sin_xy_predicciones_2025.csv.gz", index=False)
d = tr[tr.anio >= anio_hist]; gain = mb.get_score(importance_type="total_gain"); s = d.sample(min(100000, len(d)), random_state=1)
sh = mb.predict(xgb.DMatrix(s[FB], base_margin=s.log_long, enable_categorical=True), pred_contribs=True)[:, :-1]
imp = pd.DataFrame([{"red": red, "variante": "tactico_sin_xy", "variable": v, "gain_total": gain.get(v, 0.0), "shap_medio_abs": np.abs(sh[:, i]).mean()} for i, v in enumerate(FB)])
imp["pct_gain"] = 100 * imp.gain_total / imp.gain_total.sum(); imp.to_csv(f"{OUT}/xgb_sin_xy_importancia.csv", index=False)
pd.DataFrame([{"red": red, "variante": "tactico_sin_xy", "rondas": nb_, "minutos": tb}]).to_csv(f"{OUT}/xgb_sin_xy_costo.csv", index=False)
print(red, "FIN", round((time.time() - t_ini) / 60, 1), "min")
