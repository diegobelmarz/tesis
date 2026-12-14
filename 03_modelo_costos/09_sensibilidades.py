"""
Paso 03.9 — Sensibilidades del resultado económico: qué supuesto mueve la conclusión y cuál no.

1. Penalidad por vida remanente (ρ). Es una regla heredada de Jara; en rigor es un costo hundido. Vuelvo a resolver el
   costo mínimo sin ρ y calculo el costo de equilibrio.
2. Tasa de descuento de 4,2 % (costo de capital del agua regulada en el Reino Unido) en vez de 7 %.
3. Valor residual. Los valores presentes a 35, 50 y 75 años no reconocen la vida útil que le queda a lo repuesto al
   final del horizonte, lo que castiga a las estrategias preventivas. Resto el valor residual lineal:
      VR_H = Σ_{t ≤ H} CAPEX_t · máx(0, 1 − (H − t)/75), descontado al final del año H.
4. Compensación de la Ley del Consumidor (Ley 19.496, art. 25 A): ante una suspensión injustificada de un servicio
   básico, la empresa descuenta 10 veces el valor diario de la cuenta por cada día sin suministro (proporcional a las
   horas si dura menos de 4 horas continuas). Por corte no programado de agua potable:
      inferior = clientes × 10 × cuenta diaria × horas/24      superior = clientes × 10 × cuenta diaria
   No se sabe qué parte de los cortes por roturas se considera injustificada; por eso va como sensibilidad.
5. Gráfico de tornado: brecha = k de equilibrio / k efectivo (cuántas veces tendría que subir el costo por falla para
   que el óptimo repusiera lo que hoy reponen las empresas), mediana de las cinco empresas, agua potable, 50 años.
6. Escenario combinado: todos los supuestos a la vez en su valor más favorable a reponer (rotura de 75 UF, multa
   media, compensación de día completo, reponer 30 % más barato, curva alta, r = 4,2 % y sin ρ), con y sin agua perdida.
   El tornado mueve un supuesto a la vez; este escenario responde qué pasa si todos se equivocan en la misma dirección.
7. Brecha según el horizonte: el horizonte no cambia la estrategia óptima, solo el periodo en que se promedia su
   reposición. Guardo la brecha por empresa y horizonte, y cuánto repone el óptimo en cada periodo con el k de la
   grilla más cercano al de equilibrio, para explicar por qué la brecha no varía en forma monótona con el horizonte.
8. Reposición correctiva cargada a la falla (cota): si toda la reposición actual se decidiera después de una rotura,
   cada falla de agua potable llevaría km repuestos/fallas metros de tubo nuevo y k subiría en esa cantidad.

Uso:     python 03_modelo_costos/09_sensibilidades.py      (~2 minutos)
Salidas: resultados/modelo/sens_equilibrio_rho_tasa.csv, sens_valor_residual.csv, sens_compensacion.csv,
         sens_tornado.csv, sens_combinado.csv, sens_horizonte.csv, sens_correctiva.csv y resultados/analisis/fase7/F7_4_tornado.png
"""
# %%
import time

import numpy as np
import pandas as pd
from motor import C, Red, costo_minimo, leer_bd, simular

K_GRID = [1, 3, 7, 15, 30, 50, 75, 100, 150, 200, 300, 500, 750, 1000, 1500, 2000, 3000]
H = 50


def k_equilibrio(tasas_k, meta):
    """k con que el óptimo alcanza la tasa meta (interpolación en log k), como en el paso 03.3."""
    ks = np.array(sorted(tasas_k))
    y = np.array([tasas_k[k] for k in ks])
    ok = np.where(y >= meta)[0]
    if len(ok) == 0:
        return np.nan
    if ok[0] == 0:
        return float(ks[0])
    i = ok[0]
    return float(np.exp(np.log(ks[i - 1]) + (meta - y[i - 1]) / (y[i] - y[i - 1]) * (np.log(ks[i]) - np.log(ks[i - 1]))))


def equilibrio_variante(curva="base", redes=None, **kw):
    filas = []
    obs = leer_bd("tasa_reposicion_promedio").set_index(["empresa", "red"]).pct
    for red_n in (redes or C.REDES):
        red = Red(red_n, curva)
        km0 = {e: red.L_emp[e] / 1000 for e in C.EMPRESAS}
        tasas = {e: {} for e in C.EMPRESAS}
        for k in K_GRID:
            D = costo_minimo(red, np.full(len(red.ci), float(k)), np.ones(len(red.ci)), **kw)
            o = simular(red, {"regla": "optimo"}, H, D=D[:H])
            rep = o.groupby("empresa").km_rep.sum()
            for e in C.EMPRESAS:
                tasas[e][k] = 100 * rep.get(e, 0) / H / km0[e]
        for e in C.EMPRESAS:
            for meta_n, meta in [("tasa_observada", float(obs[(e, red_n)])), ("tarifaria_1_33", 4 / 3)]:
                filas.append({"red": red_n, "empresa": e, "meta": meta_n, "k_equilibrio_m": k_equilibrio(tasas[e], meta)})
    return pd.DataFrame(filas)


# %%
if __name__ == "__main__":
    t0 = time.time()
    par = leer_bd("parametros").set_index("parametro").valor
    uf, r = float(par["uf_2025"]), float(par["r_descuento"])
    cr = leer_bd("costo_reposicion").set_index(["empresa", "red"]).uf_m
    multas = leer_bd("multas").set_index("empresa")

    # ---------------- 1 y 2: costo de equilibrio sin ρ y con r = 4,2 % ----------------
    base = pd.read_parquet(C.RES_MODELO / "equilibrio.parquet")
    base = base[base.horizonte == H]
    sin_rho = equilibrio_variante(penalidad=False).rename(columns={"k_equilibrio_m": "k_eq_sin_rho"})
    r042 = equilibrio_variante(r=C.COSTO_CAPITAL_INTERNACIONAL).rename(columns={"k_equilibrio_m": "k_eq_r042"})
    eq = (base[base.curva == "base"][["red", "empresa", "meta", "k_equilibrio_m", "k_actual_m"]]
          .merge(sin_rho, on=["red", "empresa", "meta"]).merge(r042, on=["red", "empresa", "meta"]))
    eq.to_csv(C.RES_MODELO / "sens_equilibrio_rho_tasa.csv", index=False)
    print(f"equilibrio sin ρ y con 4,2 %: {time.time() - t0:.0f} s")

    # ---------------- 3: valor residual ----------------
    a = pd.read_parquet(C.RES_MODELO / "costos_anuales.parquet")
    a = a[(a.curva == "base") & (a.nivel_costo == "base") & (~a.multas)]
    filas = []
    for Hh in C.HORIZONTES:
        b = a[a.t <= Hh].copy()
        b["vr"] = b.capex * np.maximum(0, 1 - (Hh - b.t) / C.VIDA_UTIL) * (1 + r) ** -Hh
        b["vp"] = (b.opex_reparacion + b.opex_multas + b.capex) * b.desc
        g = b.groupby("escenario")[["vp", "vr"]].sum() / 1e6
        g["vp_con_vr"] = g.vp - g.vr
        g["cambio_pct"] = 100 * (g.vp_con_vr / g.vp - 1)
        g["horizonte"] = Hh
        filas.append(g.reset_index())
    vr = pd.concat(filas)
    vr.to_csv(C.RES_MODELO / "sens_valor_residual.csv", index=False)

    # ---------------- 4: compensación de la Ley 19.496 ----------------
    s = pd.read_parquet(C.RES / "costos" / "series_siss_largo.parquet")

    def serie(cod, hoja, anios):
        x = s[(s.codigo == cod) & (s.hoja == hoja) & (s.anio.isin(anios)) & (s.empresa.isin(C.EMPRESAS))]
        return x.pivot_table(index="empresa", columns="anio", values="valor")

    cli_corte = serie("0403", "ClientesPorInterrupcionesNoProg", range(2021, 2026)).mean(axis=1)
    dur = serie("0403", "DuraciónPorCorteNoProgramado", range(2021, 2026)).mean(axis=1)
    clientes = serie("0103", "Total Clientes Regulados", [2025])[2025]
    fact = serie("0301", "Facturación AP", [2025])[2025] * 1000            # m³
    tarifa = serie("0313", "Tarifa Media Anual", [2024])[2024]             # $/m³
    cuenta_dia = fact / clientes / 365 * tarifa                            # $ por cliente y día
    comp = pd.DataFrame({"clientes_por_corte": cli_corte, "horas_por_corte": dur, "cuenta_diaria_clp": cuenta_dia})
    comp["uf_superior"] = comp.clientes_por_corte * 10 * comp.cuenta_diaria_clp / uf
    comp["uf_inferior"] = comp.uf_superior * np.minimum(1, comp.horas_por_corte / 24)
    comp.to_csv(C.RES_MODELO / "sens_compensacion.csv")

    # ---------------- 5: tornado (AP, tasa observada, 50 años) ----------------
    ce = pd.read_csv(C.RES_MODELO / "costos_evitados_equilibrio.csv")
    ins = pd.read_csv(C.RES_MODELO / "costos_evitados_insumos.csv", index_col=0)
    bb = base[(base.red == "AP") & (base.meta == "tasa_observada")]
    keq = {cv: bb[bb.curva == cv].set_index("empresa").k_equilibrio_m for cv in ["base", "piso0.5", "piso1.4", "alto"]}
    eqH = pd.read_parquet(C.RES_MODELO / "equilibrio.parquet")
    eqH = eqH[(eqH.red == "AP") & (eqH.meta == "tasa_observada") & (eqH.curva == "base")]
    keqH = {h: eqH[eqH.horizonte == h].set_index("empresa").k_equilibrio_m for h in C.HORIZONTES}
    e_ap = eq[(eq.red == "AP") & (eq.meta == "tasa_observada")].set_index("empresa")
    cF0 = 50.0
    lam = ins.lambda_ap_fallas_km / 1000
    agua = lambda f: tarifa / uf * ins.q_m3_m_sub5 / lam * f       # UF por falla, agua valorada a la tarifa media

    def brecha(keq_e=None, cF=None, cRm=1.0):
        keq_e = keq["base"] if keq_e is None else keq_e
        cF = pd.Series(cF0, index=C.EMPRESAS) if cF is None else cF
        k_ef = cF / (cr.xs("AP", level="red") * cRm)
        return float((keq_e / k_ef).median())

    m_ap = multas.uf_por_falla_AP.reindex(C.EMPRESAS)
    filas = [
        ("Costo de reparar una rotura (27,5 a 75 UF)", brecha(cF=pd.Series(75.0, index=C.EMPRESAS)), brecha(cF=pd.Series(27.5, index=C.EMPRESAS))),
        ("Costo de reponer un metro (±30%)", brecha(cRm=0.7), brecha(cRm=1.3)),
        ("Multas (sin / con multa media)", brecha(cF=cF0 + m_ap), brecha()),
        ("Compensación Ley 19.496 (sin / día completo)", brecha(cF=cF0 + comp.uf_superior), brecha()),
        ("Agua perdida a tarifa (f = 1 / f = 0,1)", brecha(cF=cF0 + agua(1.0)), brecha(cF=cF0 + agua(0.1))),
        ("Piso de crecimiento (1,4% / 0,5%)", brecha(keq_e=keq["piso1.4"]), brecha(keq_e=keq["piso0.5"])),
        ("Curva alta (sin acotar)", brecha(keq_e=keq["alto"]), brecha()),
        ("Horizonte (35 / 75 años)", min(brecha(keq_e=keqH[35]), brecha(keq_e=keqH[75])), max(brecha(keq_e=keqH[35]), brecha(keq_e=keqH[75]))),
        ("Sin penalidad ρ", brecha(keq_e=e_ap.k_eq_sin_rho), brecha()),
        ("Tasa de descuento 4,2%", brecha(keq_e=e_ap.k_eq_r042), brecha()),
    ]
    # ---------------- 6: escenario combinado (todos los supuestos a la vez) ----------------
    comb = equilibrio_variante(curva="alto", redes=["AP"], r=C.COSTO_CAPITAL_INTERNACIONAL, penalidad=False)
    keq_comb = comb[comb.meta == "tasa_observada"].set_index("empresa").k_equilibrio_m.reindex(C.EMPRESAS)
    cF_comb = 75.0 + m_ap + comp.uf_superior.reindex(C.EMPRESAS)
    cr_ap = cr.xs("AP", level="red").reindex(C.EMPRESAS)
    sc = pd.DataFrame({"k_eq": keq_comb, "costo_falla_uf": cF_comb, "k_efectivo": cF_comb / (cr_ap * 0.7)})
    sc["brecha_sin_agua"] = sc.k_eq / sc.k_efectivo
    for f in (0.1, 0.3):
        sc[f"brecha_agua_f{f}"] = sc.k_eq / ((cF_comb + agua(f).reindex(C.EMPRESAS)) / (cr_ap * 0.7))
    sc.to_csv(C.RES_MODELO / "sens_combinado.csv")
    filas.append(("Todos los supuestos a la vez (sin agua)", float(sc.brecha_sin_agua.median()), brecha()))

    # ---------------- 7: brecha según el horizonte ----------------
    gk = pd.read_parquet(C.RES_MODELO / "fisico_costo_minimo.parquet")
    gk = gk[(gk.red == "AP") & (gk.curva == "base")].groupby(["empresa", "k", "t"], as_index=False)[["km_rep", "km"]].sum()
    ks = np.array(sorted(gk.k.unique()))
    periodos = [(1, 10, "2026-2035"), (11, 20, "2036-2045"), (21, 35, "2046-2060"), (36, 50, "2061-2075"), (51, 75, "2076-2100")]
    filas_h = []
    for e in C.EMPRESAS:
        k50 = float(keqH[50][e]); kg = ks[np.argmin(np.abs(np.log(ks) - np.log(k50)))]
        x = gk[(gk.empresa == e) & (gk.k == kg)].sort_values("t")
        tasa = 100 * x.km_rep.values / x.km.iloc[0]
        fila = {"empresa": e, "k_grilla": kg}
        fila.update({f"brecha_{h}": float(keqH[h][e] / (cF0 / cr.xs("AP", level="red")[e])) for h in C.HORIZONTES})
        fila.update({f"tasa_{lab}": float(tasa[(x.t.values >= a) & (x.t.values <= b)].mean()) for a, b, lab in periodos})
        filas_h.append(fila)
    pd.DataFrame(filas_h).to_csv(C.RES_MODELO / "sens_horizonte.csv", index=False)

    # ---------------- 8: reposición correctiva cargada a la falla ----------------
    # Cota: toda la reposición actual (tasa observada) se decide después de una rotura y su costo se suma al de las
    # fallas de agua potable. Metros por falla = km repuestos al año / fallas al año; k sube a k + metros por falla.
    # Es pesimista para la conclusión: el PR032 registra obras de los Planes de Desarrollo, planificadas, y el tramo
    # repuesto deja de fallar, beneficio que aquí no se le reconoce.
    tasa_obs = leer_bd("tasa_reposicion_promedio").set_index(["empresa", "red"]).pct
    redAP = Red("AP", "base")
    ob = pd.read_parquet(C.RES_MODELO / "observado.parquet")
    fallas_anio = ob[ob.red == "AP"].groupby(["empresa", "anio"]).fallas.sum().groupby("empresa").mean()
    filas_c = []
    for e in C.EMPRESAS:
        km_rep = redAP.L_emp[e] / 1000 * float(tasa_obs[(e, "AP")]) / 100
        m_falla = 1000 * km_rep / float(fallas_anio[e])
        k0 = cF0 / float(cr[(e, "AP")])
        filas_c.append({"empresa": e, "km_repuestos_anio": km_rep, "fallas_anio": float(fallas_anio[e]),
                        "m_tubo_por_falla": m_falla, "k_actual": k0, "k_con_correctiva": k0 + m_falla,
                        "k_equilibrio": float(keqH[H][e]), "brecha_actual": float(keqH[H][e]) / k0,
                        "brecha_con_correctiva": float(keqH[H][e]) / (k0 + m_falla)})
    pd.DataFrame(filas_c).to_csv(C.RES_MODELO / "sens_correctiva.csv", index=False)

    tor = pd.DataFrame(filas, columns=["parametro", "brecha_baja", "brecha_alta"])
    tor["base"] = brecha()
    tor.to_csv(C.RES_MODELO / "sens_tornado.csv", index=False)

    # Figura
    from comun import estilo_figuras
    from matplotlib.ticker import FuncFormatter
    plt = estilo_figuras()
    coma = lambda v: f"{v:.1f}".replace(".", ",")
    t = tor.assign(rango=lambda x: np.log(x.brecha_alta / x.brecha_baja)).sort_values("rango").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    b0 = t.base.iloc[0]
    for i, rw in enumerate(t.itertuples()):
        es_agua = rw.parametro.startswith("Agua")
        es_todos = rw.parametro.startswith("Todos")
        # El agua no está en el caso base: su barra va de f = 1 a f = 0,1, sin anclarse al caso base
        lo, hi = (rw.brecha_baja, rw.brecha_alta) if es_agua else (min(rw.brecha_baja, b0), max(rw.brecha_alta, b0))
        ax.barh(i, hi - lo, left=lo, color="#9bb7d4" if es_agua else ("#1f3f66" if es_todos else "#3b6ea5"), height=0.55,
                hatch="///" if es_agua else None, edgecolor="#3b6ea5" if es_agua else None, lw=0)
        txt = f"{coma(rw.brecha_baja)} – {coma(rw.brecha_alta)}"
        ax.text(max(hi, b0) * 1.08, i, txt, va="center", fontsize=7.5, color="#333333")
    ax.axvline(b0, color="#222222", lw=1)
    ax.axvline(1, color="#b03a2e", lw=1, ls="--")
    ax.text(0.92, -0.85, "bajo 1: conviene\nreponer como hoy", color="#b03a2e", fontsize=7, ha="right", va="center")
    ax.text(b0 * 0.93, -0.9, f"caso base: {coma(b0)}", fontsize=7.5, ha="right", va="center")
    ax.set_yticks(range(len(t)), t.parametro, fontsize=8)
    ax.set_xscale("log")
    ax.set_xlim(0.2, 400)
    ax.set_ylim(-1.4, len(t) - 0.5)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
    ax.set_xlabel("Veces que tendría que subir el costo por falla (mediana de las cinco empresas, escala logarítmica)", fontsize=8)
    fig.tight_layout()
    out = C.RES_ANALISIS / "fase7"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "F7_4_tornado.png", dpi=200)

    pd.set_option("display.width", 220)
    print(eq.round(1).to_string(index=False))
    print(vr[vr.escenario.isin(["sin_reposicion", "promedio_riesgo", "tarifario", "necesidad_75", "necesidad_suavizada"])].round(2).to_string(index=False))
    print(comp.round(1).to_string())
    print(tor.round(2).to_string(index=False))
    print(sc.round(2).to_string())
    print(pd.read_csv(C.RES_MODELO / "sens_horizonte.csv").round(2).to_string(index=False))
    print(pd.read_csv(C.RES_MODELO / "sens_correctiva.csv").round(1).to_string(index=False))
    print(f"listo en {time.time() - t0:.0f} s")
