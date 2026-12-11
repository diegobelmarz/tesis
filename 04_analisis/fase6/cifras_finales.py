"""Fase 6.8 — cifras_finales.csv: cada número que irá al informe, con su red, versión del modelo y archivo de origen."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import numpy as np, pandas as pd
F = str(C.RES_ANALISIS) + "/"; R = str(C.RES_PRED) + "/"; OUT = F + "fase6/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
V = "final (Fase 6, resultados/prediccion)"
c = []
def add(cifra, valor, red, archivo, version=V): c.append({"cifra": cifra, "valor": valor, "red": red, "version_modelo": version, "archivo_origen": archivo})

# Datos
for _, x in pd.read_csv(F + "fase0/T0_1_embudo_fallas.csv").iterrows():
    add(f"Embudo: {x.paso}", x.fallas, x.red, "fase0/T0_1_embudo_fallas.csv", "datos (no depende del modelo)")
for _, x in pd.read_csv(F + "fase1/T1_4_renovacion_promedio_2018_2025.csv").query("empresa == 'TOTAL'").iterrows():
    add("Renovación detectada en el panel, % anual 2018–2025", x.pct_renovacion_detectada, x.red, "fase1/T1_4_renovacion_promedio_2018_2025.csv", "datos (no depende del modelo)")

for r in ["AP", "AS"]:
    ma = pd.read_csv(f"{R}nb/{r}/metricas_ajuste.csv").set_index("modelo")
    add("θ binomial negativa (cohortes)", ma.theta["nb"], r, f"resultados/prediccion/nb/{r}/metricas_ajuste.csv")
    add("AIC binomial negativa (cohortes)", ma.aic["nb"], r, f"resultados/prediccion/nb/{r}/metricas_ajuste.csv")
    add("AIC Poisson", ma.aic["poisson"], r, f"resultados/prediccion/nb/{r}/metricas_ajuste.csv")
    h = [i for i in ma.index if i.startswith("nb_historial")][0]
    add("θ binomial negativa táctica", ma.theta[h], r, f"resultados/prediccion/nb/{r}/metricas_ajuste.csv")
    b = pd.read_csv(f"{R}nb/{r}/bitacora_muestra.csv").iloc[-1]
    add("Filas del panel en el ajuste (entrenamiento + validación)", b.filas, r, f"resultados/prediccion/nb/{r}/bitacora_muestra.csv")
    for _, x in pd.read_csv(f"{R}supervivencia/{r}/weibull_forma.csv").iterrows():
        add(f"Forma Weibull k, {x.material_grupo}, estado {x.estado}", x.k, r, f"resultados/prediccion/supervivencia/{r}/weibull_forma.csv")

for _, x in pd.read_csv(OUT + "T6_2_pendientes_edad_elasticidad_diametro.csv").iterrows():
    add(f"Pendiente de edad, % anual, {x.material_grupo}", x.cambio_pct_por_anio, x.red, "fase6/T6_2_pendientes_edad_elasticidad_diametro.csv")
    add(f"Pendiente de edad IC95% inf, {x.material_grupo}", x.ic95_inf_pct, x.red, "fase6/T6_2_pendientes_edad_elasticidad_diametro.csv")
    add(f"Pendiente de edad IC95% sup, {x.material_grupo}", x.ic95_sup_pct, x.red, "fase6/T6_2_pendientes_edad_elasticidad_diametro.csv")
    add(f"Elasticidad al diámetro, {x.material_grupo}", x.beta_log_diam, x.red, "fase6/T6_2_pendientes_edad_elasticidad_diametro.csv")

for _, x in pd.read_csv(OUT + "T6_4_benchmark_probabilidad_falla.csv").iterrows():
    for k, n in [("auc_indice_c", "AUC"), ("logloss_x1000", "Pérdida logarítmica ×1000"), ("brier_x1000", "Brier ×1000"),
                 ("captura_top10_km_pct", "Captura 10% km (tramos con falla), %"), ("obs_pred", "Obs/pred (tramos con falla)")]:
        add(f"{n}, {x.modelo}", x[k], x.red, "fase6/T6_4_benchmark_probabilidad_falla.csv")
for _, x in pd.read_csv(OUT + "T6_5_benchmark_numero_fallas.csv").iterrows():
    for k, n in [("obs_pred", "Obs/pred (número de fallas)"), ("devianza_poisson_media", "Devianza de Poisson media"),
                 ("captura_top10_km_pct", "Captura 10% km (fallas), %")]:
        add(f"{n}, {x.modelo}", x[k], x.red, "fase6/T6_5_benchmark_numero_fallas.csv")
for _, x in pd.read_csv(OUT + "T6_7_bootstrap_xgboost_tactico.csv").iterrows():
    add(f"XGBoost táctico − {x.diferencia.split(' vs ')[1]}: {x.diferencia.split(' vs ')[0]} [IC95% {x.ic95_inf:.4f}; {x.ic95_sup:.4f}]", x.estimado, x.red, "fase6/T6_7_bootstrap_xgboost_tactico.csv")
for _, x in pd.read_csv(F + "fase4/T4_7_bootstrap_diferencias.csv").iterrows():
    add(f"{x.diferencia} (Weibull − NB táctica salvo indicación) [IC95% {x.ic95_inf}; {x.ic95_sup}]", x.estimado, x.red, "fase4/T4_7_bootstrap_diferencias.csv", "final (Fase 4; mismas predicciones, ver T6_3)")

for _, x in pd.read_csv(OUT + "T6_13_sensibilidad_piso.csv").query("material_grupo == 'TOTAL'").iterrows():
    add(f"Multiplicador de fallas a 30 años sin reposición, piso {x.piso_pct}%, curva {x.curva}", x.mult_30, x.red, "fase6/T6_13_sensibilidad_piso.csv")
    add(f"Fallas esperadas 2055 sin reposición, piso {x.piso_pct}%, curva {x.curva}", x.fallas_2055, x.red, "fase6/T6_13_sensibilidad_piso.csv")
    add(f"% de los km en materiales cuya curva es el piso, piso {x.piso_pct}%", x.pct_km_en_materiales_con_piso, x.red, "fase6/T6_13_sensibilidad_piso.csv")
for r in ["AP", "AS"]:
    t = pd.read_csv(OUT + "T6_13_sensibilidad_piso.csv").query("material_grupo == 'TOTAL' and red == @r").iloc[0]
    add("% de los km-año de la trayectoria a 30 años fuera del rango de edad observado (p99)", t.pct_km_anio_fuera_rango_observado, r, "fase6/T6_13_sensibilidad_piso.csv")
for _, x in pd.read_csv(F + "fase4/T4_5_efecto_acotamiento_red_30_anios.csv").query("material_grupo == 'TOTAL'").iterrows():
    add("% de los km que en 30 años supera la edad máxima observada", x.pct_km_fuera_rango_en_30, x.red, "fase4/T4_5_efecto_acotamiento_red_30_anios.csv", "final (Fase 4; mismas curvas, ver T6_3)")
co = pd.read_csv(OUT + "T6_3_coincidencia_version_final.csv").query("cifra == 'mult_30'")
for _, x in co.iterrows():
    add(f"Multiplicador a 30 años, {x.modelo}", x.version_final, x.red, "fase6/T6_3_coincidencia_version_final.csv")
for _, x in pd.read_csv(OUT + "T6_10_xgboost_km_anio_fuera_rango.csv").query("material_grupo == 'TOTAL'").iterrows():
    add("XGBoost cohortes: % km-año a 30 años sobre la edad máxima de entrenamiento", x.pct_km_anio_sobre_max_entrenamiento, x.red, "fase6/T6_10_xgboost_km_anio_fuera_rango.csv")
for _, x in pd.read_csv(OUT + "T6_14_fallas_anteriores_al_tramo_vigente.csv").query("empresa == 'TOTAL'").iterrows():
    add("Fallas reasignadas a una generación anterior del tubo", x.reasignadas_panel, x.red, "fase6/T6_14_fallas_anteriores_al_tramo_vigente.csv", "datos (no depende del modelo)")
    add("Fallas excluidas por ser anteriores al tramo vigente sin catastro previo", x.excluidas_auditoria, x.red, "fase6/T6_14_fallas_anteriores_al_tramo_vigente.csv", "datos (no depende del modelo)")
pd.DataFrame(c).to_csv(OUT + "cifras_finales.csv", index=False, encoding="utf-8-sig"); print(len(c), "cifras")
