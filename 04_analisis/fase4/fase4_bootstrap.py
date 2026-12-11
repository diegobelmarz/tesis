"""Fase 4 — IC95% bootstrap (por tramo, 200 réplicas) de las diferencias Weibull PH − binomial negativa táctica."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import runpy, sys, numpy as np, pandas as pd
sys.argv = ["fase4.py"]; import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): g = runpy.run_path(str(pathlib.Path(__file__).with_name("fase4.py")))
datos, auc, captura, logloss = g["datos"], g["auc"], g["captura"], g["logloss"]
rng = np.random.default_rng(2025); out = []
for r, d in datos.items():
    d = d[["y", "n_fallas", "longitud_m", "p_weibull", "pb_nb_historial", "pb_nb"]].reset_index(drop=True)
    def met(x):
        return {"dif_auc": auc(x.y.values, x.p_weibull.values) - auc(x.y.values, x.pb_nb_historial.values),
                "dif_captura_tramos_pp": captura(x, "p_weibull", "y") - captura(x, "pb_nb_historial", "y"),
                "dif_logloss_x1000": 1000 * (logloss(x.y.values, x.p_weibull.values) - logloss(x.y.values, x.pb_nb_historial.values)),
                "dif_auc_tactica_vs_cohortes": auc(x.y.values, x.pb_nb_historial.values) - auc(x.y.values, x.pb_nb.values)}
    est = met(d); bs = pd.DataFrame([met(d.iloc[rng.integers(0, len(d), len(d))]) for _ in range(200)])
    for k, v in est.items():
        out.append({"red": r, "diferencia": k, "estimado": v, "ic95_inf": bs[k].quantile(0.025), "ic95_sup": bs[k].quantile(0.975)})
t = pd.DataFrame(out).round(4); t.to_csv(str(C.RES_ANALISIS / "fase4/T4_7_bootstrap_diferencias.csv"), index=False, encoding="utf-8-sig"); print(t.to_string())
