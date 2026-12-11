"""Fase 6.2b — ¿Cuánto de la ventaja del XGBoost táctico viene de las coordenadas? Métricas y bootstrap por tramo."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import numpy as np, pandas as pd
from scipy.stats import rankdata
R = str(C.RES_PRED) + "/"; OUT = str(C.RES_ANALISIS / "fase6/") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
def auc(y, s):
    r = rankdata(s); n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
def captura(d, score, obj, frac=0.10):
    o = d.assign(_r=d[score] / d.longitud_m).sort_values("_r", ascending=False)
    return 100 * o.loc[o.longitud_m.cumsum() <= frac * o.longitud_m.sum(), obj].sum() / o[obj].sum()
def logloss(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12); return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
def dev_poisson(y, mu):
    mu = np.maximum(mu, 1e-12); t = np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0); return np.mean(2 * (t - (y - mu)))

MOD = {"Weibull PH": ("p_weibull", None), "Binomial negativa táctica": ("pb_nbh", "pred_nb_historial"),
       "XGBoost táctico (con x, y)": ("pb_xb", "mu_xgb_tactico"), "XGBoost táctico (sin x, y)": ("pb_xs", "mu_xgb_tactico_sin_xy")}
met, bs_rows, rng = [], [], np.random.default_rng(2025)
for r in ["AP", "AS"]:
    th = pd.read_csv(f"{R}nb/{r}/metricas_ajuste.csv").set_index("modelo").theta
    th_h = th[[i for i in th.index if i.startswith("nb_historial")][0]]
    d = pd.read_csv(f"{R}supervivencia/{r}/predicciones_2025.csv.gz", usecols=["id_tubo", "empresa", "longitud_m", "n_fallas", "y", "pred_weibull_p"]) \
          .merge(pd.read_csv(f"{R}nb/{r}/predicciones_validacion_nb.csv.gz", usecols=["id_tubo", "pred_nb_historial"]), on="id_tubo") \
          .merge(pd.read_csv(f"{OUT}xgb/{r}/xgb_predicciones_2025.csv.gz", usecols=["id_tubo", "mu_xgb_tactico"]), on="id_tubo") \
          .merge(pd.read_csv(f"{OUT}xgb/{r}/xgb_sin_xy_predicciones_2025.csv.gz"), on="id_tubo")
    d["p_weibull"] = d.pred_weibull_p; d["pb_nbh"] = 1 - (th_h / (th_h + d.pred_nb_historial)) ** th_h
    d["pb_xb"] = 1 - np.exp(-d.mu_xgb_tactico); d["pb_xs"] = 1 - np.exp(-d.mu_xgb_tactico_sin_xy)
    for m, (pb, mu) in MOD.items():
        met.append({"red": r, "modelo": m, "auc": auc(d.y.values, d[pb].values), "logloss_x1000": 1000 * logloss(d.y.values, d[pb].values),
                    "captura_tramos_pct": captura(d, pb, "y"), "obs_pred_prob": d.y.sum() / d[pb].sum(),
                    "captura_fallas_pct": captura(d, mu, "n_fallas") if mu else np.nan,
                    "obs_pred_fallas": d.n_fallas.sum() / d[mu].sum() if mu else np.nan,
                    "devianza_poisson": dev_poisson(d.n_fallas.values, d[mu].values) if mu else np.nan})
        if mu is None: continue
    peor = []
    for m, (pb, mu) in MOD.items():
        e = d.groupby("empresa").agg(o=("y", "sum"), p=(pb, "sum")); e["r"] = e.o / e.p
        peor.append(f"{m}: " + ", ".join(f"{k.title()} {v:.2f}" for k, v in e.r.items()))
    print(r, *peor, sep="\n  ")
    def dif(x):
        out = {}
        for nom, (pb, mu) in [("XGBoost con x, y", ("pb_xb", "mu_xgb_tactico")), ("Weibull PH", ("p_weibull", None)), ("Binomial negativa táctica", ("pb_nbh", "pred_nb_historial"))]:
            out[f"dif_auc sin_xy − {nom}"] = auc(x.y.values, x.pb_xs.values) - auc(x.y.values, x[pb].values)
            out[f"dif_captura_tramos_pp sin_xy − {nom}"] = captura(x, "pb_xs", "y") - captura(x, pb, "y")
            out[f"dif_logloss_x1000 sin_xy − {nom}"] = 1000 * (logloss(x.y.values, x.pb_xs.values) - logloss(x.y.values, x[pb].values))
            if mu: out[f"dif_captura_fallas_pp sin_xy − {nom}"] = captura(x, "mu_xgb_tactico_sin_xy", "n_fallas") - captura(x, mu, "n_fallas")
        return out
    k = d[["y", "n_fallas", "longitud_m", "pb_xs", "pb_xb", "p_weibull", "pb_nbh", "mu_xgb_tactico", "mu_xgb_tactico_sin_xy", "pred_nb_historial"]].reset_index(drop=True)
    est = dif(k); bs = pd.DataFrame([dif(k.iloc[rng.integers(0, len(k), len(k))]) for _ in range(200)])
    for c, v in est.items():
        bs_rows.append({"red": r, "diferencia": c, "estimado": v, "ic95_inf": bs[c].quantile(0.025), "ic95_sup": bs[c].quantile(0.975)})
met = pd.DataFrame(met); bs = pd.DataFrame(bs_rows)
met.round(4).to_csv(OUT + "T6_25_xgboost_tactico_con_sin_coordenadas.csv", index=False, encoding="utf-8-sig")
bs.round(4).to_csv(OUT + "T6_26_bootstrap_xgboost_sin_coordenadas.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 250); print(met.round(4).to_string()); print(bs.round(4).to_string())
