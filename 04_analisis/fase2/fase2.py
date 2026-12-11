"""Fase 2 — Tablas y figuras de la binomial negativa a partir de las corridas del Rmd."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import pandas as pd, numpy as np, matplotlib, os
matplotlib.use("Agg")
import matplotlib.pyplot as plt

C = str(C.RES_ANALISIS / "fase2/corridas/") + "/"
OUT = str(C.RES_ANALISIS / "fase2/") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
MAT = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
       "AS": ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]}
NOMBRE = {"AGUAS ANDINAS": "Aguas Andinas", "AGUAS DEL VALLE": "Aguas del Valle", "ESSBIO": "Essbio", "ESVAL": "Esval", "SURALIS": "Suralis"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
guardar = lambda df, n: df.to_csv(OUT + n, index=False, encoding="utf-8-sig")
leer = lambda corrida, red, archivo: pd.read_csv(f"{C}{corrida}/{red}/{archivo}")

ESPECS = [("e0_base", "Especificación de Jara + efecto empresa, sin corregir datos"),
          ("e1_dudoso", "+ exclusión de años de instalación dudosos"),
          ("final", "+ efecto empresa × año (especificación final)")]

# ---------------------------------------------- T2.1 Comparación de especificaciones
filas = []
for red in ["AP", "AS"]:
    for cod, desc in ESPECS + ([("desde2021", "Final, entrenada solo con 2021–2024")] if red == "AS" else []):
        corr = f"{red}_{cod}"
        if not os.path.exists(f"{C}{corr}/{red}"): continue
        m = leer(corr, red, "metricas_validacion.csv").set_index("modelo").loc["nb"]
        pe = leer(corr, red, "pendientes_por_material.csv").set_index("material_grupo")
        ce = leer(corr, red, "calibracion_empresa.csv").set_index("empresa").obs_pred
        fila = {"red": red, "especificacion": desc, "devianza_2025": m.devianza_media, "obs_pred_2025": m.obs_pred,
                "captura_top10_pct": 100 * m.captura_top10, "obs_pred_empresa_min": ce.min(), "obs_pred_empresa_max": ce.max()}
        for mat in MAT[red]:
            fila[f"pendiente_edad_pct_{mat}"] = pe.loc[mat, "cambio_pct_por_anio"]
        if red == "AP": fila["elasticidad_diametro_PVC"] = pe.loc["PVC", "beta_log_diam"]
        filas.append(fila)
t21 = pd.DataFrame(filas).round(3); guardar(t21, "T2_1_comparacion_especificaciones.csv")

# ---------------------------------------------- T2.2 Pendientes finales + T2.3 errores robustos
t22, t23 = [], []
for red in ["AP", "AS"]:
    pe = leer(f"{red}_final", red, "pendientes_por_material.csv"); pe["red"] = red; t22.append(pe)
    co = leer(f"{red}_final", red, "coeficientes_nb.csv")
    co = co[~co.termino.str.startswith("empresa_anio")]
    co["razon_se_robusto_modelo"] = co.error_std / co.error_std_modelo; co["red"] = red
    t23.append(co[["red", "termino", "estimador", "error_std_modelo", "error_std", "razon_se_robusto_modelo", "p_valor"]])
t22 = pd.concat(t22).round(4); guardar(t22, "T2_2_pendientes_edad_diametro_final.csv")
t23 = pd.concat(t23).round(5); guardar(t23, "T2_3_errores_estandar_modelo_vs_robustos.csv")

# ---------------------------------------------- T2.4 Ceros, T2.5 calibración, T2.6 forma, T2.7 táctico, T2.8 nivel empresa-año
junta = lambda archivo: pd.concat([leer(f"{r}_final", r, archivo).assign(red=r) for r in ["AP", "AS"]])
guardar(junta("prueba_exceso_ceros.csv"), "T2_4_prueba_exceso_ceros.csv")
cal = pd.concat([junta("calibracion_empresa.csv").rename(columns={"empresa": "grupo"}).assign(nivel="empresa"),
                 junta("calibracion_material.csv").rename(columns={"material_grupo": "grupo"}).assign(nivel="material")])
guardar(cal.round(3), "T2_5_calibracion_empresa_material_2025.csv")
guardar(junta("comparacion_forma_edad.csv").round(4), "T2_6_lineal_vs_spline.csv")
mt = junta("metricas_validacion.csv"); ma = junta("metricas_ajuste.csv")
mt = mt[mt.modelo.isin(["poisson", "nb", "nb_historial"])]
mt["modelo"] = mt.modelo.map({"poisson": "Poisson (estratégico)", "nb": "Binomial negativa (estratégico)", "nb_historial": "Binomial negativa con historial (táctico)"})
guardar(mt.round(4), "T2_7_estrategico_vs_tactico.csv")
guardar(ma.round(4), "T2_7b_aic_theta.csv")
ea = junta("efecto_empresa_anio.csv"); guardar(ea.round(3), "T2_8_nivel_empresa_anio.csv")

# ---------------------------------------------- Figuras
for red, fid in [("AP", "F2_1"), ("AS", "F2_2")]:
    cv = leer(f"{red}_final", red, "curva_edad_material.csv")
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    for m in MAT[red]:
        s = cv[cv.material_grupo == m]
        ax.plot(s.edad, s.fallas_km, lw=1.8, label=m)
    ax.set_xlabel("Edad del tubo (años)"); ax.set_ylabel("Fallas esperadas por km-año"); ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=7.5)
    fig.tight_layout(); fig.savefig(OUT + f"{fid}_curva_edad_{red}.png", dpi=220); plt.close(fig)

for red, fid in [("AP", "F2_3"), ("AS", "F2_4")]:
    cv = leer(f"{red}_final", red, "curva_edad_material.csv")
    if "fallas_km_spl" not in cv: continue
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    for i, m in enumerate(MAT[red]):
        s = cv[cv.material_grupo == m]; c = f"C{i}"
        ax.plot(s.edad, s.fallas_km_lin_chk, color=c, lw=1.8, label=f"{m}")
        ax.plot(s.edad, s.fallas_km_spl, color=c, lw=1.4, ls="--")
    ax.plot([], [], color="grey", lw=1.8, label="Lineal en el log (—)"); ax.plot([], [], color="grey", lw=1.4, ls="--", label="Spline natural, 4 g.l. (- -)")
    ax.set_xlabel("Edad del tubo (años)"); ax.set_ylabel("Fallas esperadas por km-año"); ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=7, ncol=2)
    fig.tight_layout(); fig.savefig(OUT + f"{fid}_lineal_vs_spline_{red}.png", dpi=220); plt.close(fig)

for red, fid in [("AP", "F2_5"), ("AS", "F2_6")]:
    d = leer(f"{red}_final", red, "calibracion_deciles.csv")
    dh = leer(f"{red}_final", red, "calibracion_deciles_historial.csv")
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    ax.plot(d.decil, d.fallas_km_obs, marker="o", color="#1f4e79", lw=1.6, label="Estratégico: observado")
    ax.plot(d.decil, d.fallas_km_pred, marker="o", mfc="white", color="#1f4e79", lw=1.2, ls="--", label="Estratégico: predicho")
    ax.plot(dh.decil, dh.fallas_km_obs, marker="s", color="#c55a11", lw=1.6, label="Táctico (con historial): observado")
    ax.plot(dh.decil, dh.fallas_km_pred, marker="s", mfc="white", color="#c55a11", lw=1.2, ls="--", label="Táctico (con historial): predicho")
    ax.set_xticks(range(1, 11)); ax.set_xlabel("Decil de riesgo predicho (10% de los km cada uno)"); ax.set_ylabel("Fallas por km en 2025")
    ax.set_ylim(bottom=0); ax.legend(frameon=False, fontsize=7)
    fig.tight_layout(); fig.savefig(OUT + f"{fid}_calibracion_deciles_{red}.png", dpi=220); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.2, 3.6))
e = ea[ea.red == "AS"].copy(); e["anio"] = e.anio.astype(int)
for emp, s in e.groupby("empresa"):
    ax.plot(s.anio, s.irr_vs_ref, marker="o", ms=3.5, label=NOMBRE.get(emp, emp))
ax.axvline(2020.5, color="grey", lw=0.8, ls="--")
ax.set_xlabel("Año"); ax.set_ylabel("Nivel de fallas relativo\n(Aguas Andinas 2024 = 1)"); ax.set_ylim(bottom=0)
ax.legend(frameon=False, fontsize=7.5, ncol=2)
fig.tight_layout(); fig.savefig(OUT + "F2_7_nivel_empresa_anio_AS.png", dpi=220); plt.close(fig)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(t21.T.to_string()); print(t22.to_string()); print(junta("prueba_exceso_ceros.csv").to_string())
print(mt.to_string()); print(junta("comparacion_forma_edad.csv").to_string())
print(t23[t23.termino.str.contains("edad")].to_string())
print(cal.round(3).to_string())
