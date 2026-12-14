"""
Paso 03.5 — Criterios de colapso: ¿cuándo deja de ser sostenible seguir reponiendo como hoy?

No hay un umbral único de "colapso" en la literatura ni en la regulación chilena. Lo resolví con tres familias de
criterios que sí tienen respaldo, y propongo uno de cada una (el supervisor los aprobó el 04-12-2026: "me parecen bien
los criterios que tengan fundamento, ya sea teórico en la literatura o práctico por el uso de algún regulador"):

A. Económico (literatura de reposición óptima): primer año en que el valor presente acumulado de la estrategia
   inercial supera al de una preventiva. Es el "momento óptimo de reponer" de Shamir y Howard (1979) y Walski y
   Pelliccia (1982) llevado a toda la red. Lo calculo en valor presente; el cruce sin descontar queda como referencia.
B. Financiero (práctica regulatoria), sobre el ROA proyectado año a año (paso 03.4):
   B1  ROA < 7 %: la tasa mínima que la tarifa asegura a la empresa modelo (DFL 70, art. 5). Es una señal, no un colapso.
   B2  ROA después de impuestos < costo de capital del agua regulada en otros mercados (4,2 % real, CMA 2026; sensibilidad
       3,97 % Ofwat y 4,93 % EE.UU.). Es la idea del supervisor: la alternativa de un inversionista es invertir en agua en
       otro país; si aquí rinde menos, nadie compraría la empresa a su valor libro. Es el "colapso" en sentido económico.
   B3  ROA < 0 o tres años seguidos de margen de caja negativo: insolvencia operacional.
C. Estado de la red. Indicador principal: porcentaje de la red que supera la vida útil de 75 años, año a año y por
   escenario. No hay un umbral normativo, así que lo comparo con la trayectoria que deja la propia regla tarifaria
   (1,33 %): si la estrategia actual deja mucha más red sobre la vida útil que la que supone la tarifa, la diferencia
   es deterioro que el servicio hereda. Indicador complementario: reposición anual / (red / 75) (Asset Sustainability
   Ratio de los gobiernos locales de Australia, umbral 90 %). Lo dejé como secundario porque su denominador supone que
   la red se renueva desde el primer año de vida: marca igual a una red joven que a una vieja.

El criterio legal (caducidad de la concesión, DFL 382 art. 26) lo dejo como contexto en la discusión: depende de la
calidad de servicio y de juicio de la autoridad, no de un umbral que se pueda proyectar.

Uso:     python 03_modelo_costos/05_colapso.py
Salidas: resultados/modelo/colapso_A_costos.csv, colapso_B_rentabilidad.csv, colapso_C_sostenibilidad.csv, colapso_resumen.csv
"""
# %%
import numpy as np
import pandas as pd
from calculo import INERCIALES, PREVENTIVAS, cruce, primer_anio
from motor import C, leer_bd

# %%
if __name__ == "__main__":
    a = pd.read_parquet(C.RES_MODELO / "costos_anuales.parquet")
    a = a[(a.curva == "base") & (a.nivel_costo == "base")].copy()
    a["costo"] = a.opex_reparacion + a.opex_multas + a.capex

    # ---------------- A: cruce de valor presente acumulado ----------------
    g = a.groupby(["multas", "escenario", "empresa", "t", "anio"], as_index=False).agg(costo=("costo", "sum"), desc=("desc", "first"))
    filas = []
    for (m, e), s in g.groupby(["multas", "empresa"]):
        p = s.pivot_table(index="anio", columns="escenario", values="costo").sort_index()
        d = s.groupby("anio").desc.first().loc[p.index]
        for ine in INERCIALES:
            for pre in PREVENTIVAS:
                dif_vp = ((p[ine] - p[pre]) * d).cumsum()
                dif_nom = (p[ine] - p[pre]).cumsum()
                fila = {"multas": m, "empresa": e, "inercial": ine, "preventiva": pre,
                        "A_anio_cruce_vp": cruce(dif_vp.values, p.index.values),
                        "anio_cruce_sin_descontar": cruce(dif_nom.values, p.index.values)}
                for H in C.HORIZONTES:
                    fila[f"brecha_vp_{H}_MUF"] = dif_vp.iloc[H - 1] / 1e6   # > 0: la inercial cuesta más que la preventiva
                filas.append(fila)
    A = pd.DataFrame(filas)

    # ---------------- B: umbrales de rentabilidad ----------------
    r = pd.read_parquet(C.RES_MODELO / "rentabilidad.parquet")
    filas = []
    for (m, esc, e), s in r.groupby(["multas", "escenario", "empresa"]):
        s = s.sort_values("anio")
        neg = (s.margen_caja.values < 0).astype(int)
        tres = np.convolve(neg, np.ones(3, int), "valid") == 3
        fila = {"multas": m, "escenario": esc, "empresa": e,
                "roa_inicial": s.roa.iloc[0], "roa_final": s.roa.iloc[-1], "roa_min": s.roa.min(),
                "roa_dt_inicial": s.roa_despues_impuestos.iloc[0], "valor_libro_inicial": s.valor_sobre_libro.iloc[0],
                "B1_anio_roa_bajo_7pct": primer_anio(s.roa.values < C.ROA_PISO_LEGAL, s.anio.values),
                "B2_anio_bajo_costo_capital_int": primer_anio(s.roa_despues_impuestos.values < C.COSTO_CAPITAL_INTERNACIONAL, s.anio.values),
                "B3_anio_roa_negativo": primer_anio(s.roa.values < 0, s.anio.values),
                "B3_anio_3_anios_caja_negativa": int(s.anio.values[np.where(tres)[0][0]]) if tres.any() else None}
        for k in C.COSTO_CAPITAL_INTERNACIONAL_SENS:
            fila[f"B2_sens_{k:.4f}"] = primer_anio(s.roa_despues_impuestos.values < k, s.anio.values)
        filas.append(fila)
    B = pd.DataFrame(filas)

    # ---------------- C: sostenibilidad del activo ----------------
    obs = leer_bd("tasa_reposicion_promedio").set_index(["empresa", "red"]).pct
    km0 = a[(a.t == 1) & (a.escenario == "sin_reposicion") & (~a.multas)].groupby(["red", "empresa"]).km.sum()
    filas = []
    for H in C.HORIZONTES:
        x = a[(~a.multas) & (a.t <= H)].groupby(["red", "escenario", "empresa"], as_index=False).km_rep.mean()
        for _, f in x.iterrows():
            exigida = km0[(f.red, f.empresa)] / C.VIDA_UTIL
            filas.append({"horizonte": H, "red": f.red, "escenario": f.escenario, "empresa": f.empresa,
                          "km_rep_anual": f.km_rep, "km_exigidos_vida_util": exigida, "razon_sostenibilidad": f.km_rep / exigida,
                          "C_bajo_90pct": f.km_rep / exigida < C.UMBRAL_SOSTENIBILIDAD})
    Cs = pd.DataFrame(filas)
    # La razón con la tasa realmente observada (serie 0209), independiente de la simulación
    Cobs = obs.reset_index().rename(columns={"pct": "tasa_observada_pct"})
    Cobs["razon_sostenibilidad_observada"] = Cobs.tasa_observada_pct / (100 / C.VIDA_UTIL)

    # ---------------- C principal: % de la red sobre la vida útil, por escenario y año ----------------
    fis = pd.read_parquet(C.RES_MODELO / "fisico_escenarios.parquet")
    fis = fis[fis.curva == "base"]
    v = fis.groupby(["red", "escenario", "empresa", "anio"], as_index=False)[["km", "km_mayor75"]].sum()
    tot = fis.groupby(["red", "escenario", "anio"], as_index=False)[["km", "km_mayor75"]].sum().assign(empresa="Cinco empresas")
    v = pd.concat([v, tot], ignore_index=True)
    v["pct_red_sobre_vida_util"] = 100 * v.km_mayor75 / v.km
    v.to_csv(C.RES_MODELO / "colapso_C_red_sobre_vida_util.csv", index=False)
    cortes = v[v.anio.isin([2050, 2075, 2100]) & v.escenario.isin(["promedio_riesgo", "tarifario", "sin_reposicion"])]
    print(cortes.pivot_table(index=["red", "empresa"], columns=["escenario", "anio"], values="pct_red_sobre_vida_util").round(1).to_string())

    # ---------------- Resumen por empresa para el informe (inercial por riesgo, sin multas) ----------------
    res = []
    for e in C.EMPRESAS:
        b = B[(~B.multas) & (B.escenario == "promedio_riesgo") & (B.empresa == e)].iloc[0]
        aa = A[(~A.multas) & (A.inercial == "promedio_riesgo") & (A.empresa == e)].set_index("preventiva")
        co = Cobs[Cobs.empresa == e].set_index("red").razon_sostenibilidad_observada
        res.append({"empresa": e, "A_vs_tarifario": aa.loc["tarifario", "A_anio_cruce_vp"], "A_vs_necesidad_75": aa.loc["necesidad_75", "A_anio_cruce_vp"],
                    "A_vs_costo_minimo": aa.loc["costo_minimo", "A_anio_cruce_vp"], "roa_2026": b.roa_inicial, "roa_dt_2026": b.roa_dt_inicial,
                    "B1": b.B1_anio_roa_bajo_7pct, "B2": b.B2_anio_bajo_costo_capital_int, "B3": b.B3_anio_roa_negativo or b.B3_anio_3_anios_caja_negativa,
                    "C_razon_AP": co.get("AP"), "C_razon_AS": co.get("AS"),
                    **{f"C_pct_sobre75_{rd}_{an}": float(v[(v.red == rd) & (v.escenario == "promedio_riesgo") & (v.empresa == e) & (v.anio == an)].pct_red_sobre_vida_util.iloc[0])
                       for rd in C.REDES for an in (2050, 2075)}})
    R = pd.DataFrame(res)

    A.to_csv(C.RES_MODELO / "colapso_A_costos.csv", index=False)
    B.to_csv(C.RES_MODELO / "colapso_B_rentabilidad.csv", index=False)
    Cs.to_csv(C.RES_MODELO / "colapso_C_sostenibilidad.csv", index=False)
    Cobs.to_csv(C.RES_MODELO / "colapso_C_observado.csv", index=False)
    R.to_csv(C.RES_MODELO / "colapso_resumen.csv", index=False)
    pd.set_option("display.width", 220)
    print(R.round(3).to_string(index=False))
