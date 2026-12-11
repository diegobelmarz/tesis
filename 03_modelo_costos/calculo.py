"""
calculo.py — Costos, rentabilidad, equilibrio y criterios de colapso a partir de trayectorias físicas ya simuladas.

Lo separé del motor para que el dashboard pueda recalcular todo al instante cuando alguien cambia un costo: la física
(fallas y km repuestos por año) no depende de los costos, salvo en el escenario de costo mínimo, y ese depende solo
de la razón k = costo por evento / costo por metro (ver motor.costo_minimo). Así basta precalcular la física una vez.

Ecuaciones (todo en UF de 2025, términos reales)
  OPEX_t  = fallas_t × (costo por evento + multa esperada por evento, si se incluyen)
  CAPEX_t = km repuestos_t × 1.000 × costo de reposición (UF/m) de la empresa
  VP_H    = Σ_{t ≤ H} (OPEX_t + CAPEX_t) / (1 + r)^(t-1)

Criterios de colapso (justificación en docs/07_modelo_costos.md)
  A  económico:      primer año en que el valor presente acumulado de seguir como hoy supera al de una estrategia
                     preventiva (Shamir y Howard, 1979; Walski y Pelliccia, 1982). En valor presente, no sin descontar.
  B  financiero:     B1 ROA < 7 % (piso legal del DFL 70: señal regulatoria);
                     B2 ROA después de impuestos < costo de capital del agua regulada en otros mercados (≈ 4,2 % real):
                        desde ahí un inversionista prefiere invertir afuera y la empresa vale menos que su valor libro
                        (nadie la compraría a ese precio);
                     B3 ROA < 0 o tres años seguidos de margen de caja negativo (insolvencia operacional).
  C  sostenibilidad: reposición anual / (red / 75) < 90 % (Asset Sustainability Ratio).
"""
import json
import math

import numpy as np
import pandas as pd

ESC_FIJOS = ["sin_reposicion", "bajo_05", "promedio_riesgo", "promedio_edad", "uno_pct", "tarifario", "necesidad_75", "necesidad_suavizada"]
INERCIALES = ["sin_reposicion", "bajo_05", "promedio_riesgo", "promedio_edad"]
PREVENTIVAS = ["necesidad_75", "necesidad_suavizada", "uno_pct", "tarifario", "costo_minimo"]


def cargar(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def tablas_oficiales(datos):
    return {k: pd.DataFrame(v) for k, v in datos["bd_oficial"].items()}


def costos_unitarios(tablas, nivel="base", multas=False):
    """Costo por evento, multa por evento y costo por metro de cada (empresa, red), y su razón k."""
    par = tablas["parametros"].set_index("parametro").valor
    cf = tablas["costo_falla"].set_index(["red", "evento"])[f"uf_{nivel}"]
    p = float(par["p_colapso_AS"])
    c_ev = {"AP": float(cf[("AP", "reparacion_falla")]),
            # Un evento AS es limpieza con probabilidad 1-p y colapso con probabilidad p: costo esperado por evento
            "AS": (1 - p) * float(cf[("AS", "limpieza_obstruccion")]) + p * float(cf[("AS", "colapso_colector")])}
    mu = tablas["multas"].set_index("empresa")
    cr = tablas["costo_reposicion"].set_index(["empresa", "red"]).uf_m
    out = {}
    for (e, r), uf_m in cr.items():
        m = float(mu.loc[e, "uf_por_falla_AP" if r == "AP" else "uf_por_obstruccion_AS"]) if multas else 0.0
        out[(e, r)] = {"c_evento": c_ev[r], "c_multa": m, "c_rep": float(uf_m), "k": (c_ev[r] + m) / float(uf_m)}
    return out


def interpolar_k(grilla, k):
    """Trayectoria del costo mínimo para una razón k cualquiera: interpolación lineal en log k entre la grilla."""
    ks = sorted(grilla, key=float)
    kv = np.array([float(x) for x in ks])
    if k <= kv[0]:
        return {c: np.array(v) for c, v in grilla[ks[0]].items()}
    if k >= kv[-1]:
        return {c: np.array(v) for c, v in grilla[ks[-1]].items()}
    i = int(np.searchsorted(kv, k))
    w = (math.log(k) - math.log(kv[i - 1])) / (math.log(kv[i]) - math.log(kv[i - 1]))
    a, b = grilla[ks[i - 1]], grilla[ks[i]]
    return {c: (1 - w) * np.array(a[c]) + w * np.array(b[c]) for c in a}


def anual(datos, tablas, curva="base", nivel="base", multas=False, r=None):
    """Tabla anual por empresa, red y escenario: fallas, km repuestos, OPEX, CAPEX y factor de descuento."""
    par = tablas["parametros"].set_index("parametro").valor
    r = float(par["r_descuento"]) if r is None else r
    cu = costos_unitarios(tablas, nivel, multas)
    F = datos["fisico"][curva]
    G = datos["costo_minimo"].get(curva)
    T = datos["meta"]["T"]
    t = np.arange(1, T + 1)
    anio = datos["meta"]["anio_inicial"] + t - 1
    filas = []
    for red in datos["meta"]["redes"]:
        for e in datos["meta"]["empresas"]:
            u = cu[(e, red)]
            trays = {esc: {c: np.array(F[red][e][esc][c]) for c in ("fallas", "km_rep")} for esc in ESC_FIJOS}
            if G is not None:
                trays["costo_minimo"] = interpolar_k(G[red][e], u["k"])
            for esc, tr in trays.items():
                filas.append(pd.DataFrame({"red": red, "empresa": e, "escenario": esc, "t": t, "anio": anio,
                                           "fallas": tr["fallas"], "km_rep": tr["km_rep"],
                                           "opex_reparacion": tr["fallas"] * u["c_evento"], "opex_multas": tr["fallas"] * u["c_multa"],
                                           "capex": tr["km_rep"] * 1000 * u["c_rep"], "desc": (1 + r) ** -(t - 1)}))
    a = pd.concat(filas, ignore_index=True)
    a["costo"] = a.opex_reparacion + a.opex_multas + a.capex
    return a


def valor_presente(a, H):
    b = a[a.t <= H].assign(vp_opex=lambda x: (x.opex_reparacion + x.opex_multas) * x.desc, vp_capex=lambda x: x.capex * x.desc)
    g = b.groupby(["red", "escenario", "empresa"], as_index=False).agg(
        vp_opex=("vp_opex", "sum"), vp_capex=("vp_capex", "sum"), km_repuestos=("km_rep", "sum"), fallas=("fallas", "sum"))
    g["vp_total"] = g.vp_opex + g.vp_capex
    return g


def proyectar_rentabilidad(fin, s, vida, ref_capex, k_internacional):
    """Rentabilidad proyectada de una empresa en un escenario, con "tendencia + delta" (acuerdo con el supervisor).

    Tendencia: ingresos, resultado, EBITDA y activos de 2025 crecen con el volumen facturado (tarifa real constante).
    Delta: lo que cambia por las tuberías respecto del año 1 del escenario:
      ΔOPEX_t  = (reparaciones + multas)_t − (reparaciones + multas)_1     -> baja el resultado
      ΔCAPEX_t = reposición_t − reposición actual (inercial, año 1)        -> entra a activos y se deprecia en 75 años
    Indicadores: ROA = resultado operacional / activos; ROA después de impuestos = ROA × factor de impuesto observado;
    margen de caja = (EBITDA − reposición) / ingresos; valor/libro ≈ ROA después de impuestos / costo de capital
    (en régimen sin crecimiento, una empresa que rinde menos que el costo de capital vale menos que su valor libro).
    """
    s = s.sort_values("t").copy()
    G = (1 + fin.crec_volumen) ** s.t.values
    op = (s.opex_reparacion + s.opex_multas).values
    dOP = (op - op[0]) / 1e6
    dCX = (s.capex.values - ref_capex) / 1e6
    ddep = np.cumsum(dCX) / vida
    activos = fin.activos * G + np.cumsum(dCX) - np.cumsum(ddep)
    resultado = fin.resultado_explotacion * G - dOP - ddep
    ingresos = fin.ingresos * G
    s["ingresos_MUF"], s["resultado_MUF"], s["activos_MUF"] = ingresos, resultado, activos
    s["roa"] = resultado / activos
    s["roa_despues_impuestos"] = s.roa * fin.factor_impuesto
    s["valor_sobre_libro"] = s.roa_despues_impuestos / k_internacional
    s["margen_operacional"] = resultado / ingresos
    s["margen_caja"] = (fin.ebitda * G - dOP - s.capex.values / 1e6) / ingresos
    return s


def rentabilidad(datos, tablas, a, k_internacional=0.042):
    """Rentabilidad por empresa (AP + AS) y escenario, con la lógica de proyectar_rentabilidad."""
    vida = float(tablas["parametros"].set_index("parametro").valor.get("vida_contable", 75))
    fin = tablas["financiero_2025"].set_index("empresa")
    if "factor_impuesto" not in fin:
        fin["factor_impuesto"] = 0.73
    s = a.groupby(["escenario", "empresa", "t", "anio"], as_index=False)[["opex_reparacion", "opex_multas", "capex"]].sum()
    ref = s[(s.t == 1) & (s.escenario == "promedio_riesgo")].set_index("empresa").capex
    return pd.concat([proyectar_rentabilidad(fin.loc[e], g, vida, ref[e], k_internacional)
                      for (_, e), g in s.groupby(["escenario", "empresa"])], ignore_index=True)


def equilibrio(datos, tablas, nivel="base", multas=False, curva="base", H=50):
    """Costo por evento con el que el costo mínimo alcanzaría la tasa observada y la tarifaria (1,33 %)."""
    G = datos["costo_minimo"].get(curva)
    if G is None:
        return pd.DataFrame()
    cu = costos_unitarios(tablas, nivel, multas)
    obs = tablas["tasa_reposicion_promedio"].set_index(["empresa", "red"]).pct
    rows = []
    for red in datos["meta"]["redes"]:
        for e in datos["meta"]["empresas"]:
            km = datos["fisico"][curva][red][e]["sin_reposicion"]["km"][0]
            ks = sorted(G[red][e], key=float)
            kv = np.array([float(x) for x in ks])
            tasa = np.array([100 * sum(G[red][e][k]["km_rep"][:H]) / H / km for k in ks])
            for meta_n, meta in [("tasa_observada", float(obs[(e, red)])), ("tarifaria_1_33", 4 / 3)]:
                ok = np.where(tasa >= meta)[0]
                if len(ok) == 0:
                    k_eq = np.nan
                elif ok[0] == 0:
                    k_eq = kv[0]
                else:
                    i = ok[0]
                    k_eq = math.exp(math.log(kv[i - 1]) + (meta - tasa[i - 1]) / (tasa[i] - tasa[i - 1]) * (math.log(kv[i]) - math.log(kv[i - 1])))
                u = cu[(e, red)]
                actual = u["c_evento"] + u["c_multa"]
                rows.append({"red": red, "empresa": e, "meta": meta_n, "tasa_meta_pct": meta, "k_equilibrio_m": k_eq,
                             "costo_evento_equilibrio_uf": k_eq * u["c_rep"], "costo_evento_actual_uf": actual,
                             "veces_actual": k_eq * u["c_rep"] / actual})
    return pd.DataFrame(rows)


def cruce(dif, anios):
    """Año en que la diferencia acumulada (inercial − preventiva) pasa a ser positiva."""
    if dif[0] > 0:
        return "desde el inicio"
    i = np.where(dif > 0)[0]
    return str(int(anios[i[0]])) if len(i) else "no ocurre"


def colapso_costos(a, inercial="promedio_riesgo", descontado=True):
    """Criterio A por empresa (AP + AS) contra cada estrategia preventiva. Por defecto en valor presente."""
    s = a.groupby(["escenario", "empresa", "anio"], as_index=False).agg(costo=("costo", "sum"), desc=("desc", "first"))
    rows = []
    for e, g in s.groupby("empresa"):
        p = g.pivot_table(index="anio", columns="escenario", values="costo").sort_index()
        d = g.groupby("anio").desc.first().loc[p.index] if descontado else 1.0
        for pre in [x for x in PREVENTIVAS if x in p]:
            dif = ((p[inercial] - p[pre]) * d).cumsum().values
            rows.append({"empresa": e, "preventiva": pre, "anio_cruce": cruce(dif, p.index.values), "brecha_final_MUF": dif[-1] / 1e6})
    return pd.DataFrame(rows)


def primer_anio(mask, anios):
    i = np.where(mask)[0]
    return int(anios[i[0]]) if len(i) else None


def colapso_rentabilidad(rent, roa_legal=0.07, k_internacional=0.042):
    """Criterio B por empresa y escenario: primer año bajo cada umbral."""
    rows = []
    for (esc, e), s in rent.groupby(["escenario", "empresa"]):
        s = s.sort_values("anio")
        neg = (s.margen_caja.values < 0).astype(int)
        tres = np.convolve(neg, np.ones(3, int), "valid") == 3
        rows.append({"escenario": esc, "empresa": e, "roa_inicial": s.roa.iloc[0], "roa_final": s.roa.iloc[-1],
                     "B1_anio_roa_bajo_legal": primer_anio(s.roa.values < roa_legal, s.anio.values),
                     "B2_anio_bajo_costo_capital_int": primer_anio(s.roa_despues_impuestos.values < k_internacional, s.anio.values),
                     "B3_anio_roa_negativo": primer_anio(s.roa.values < 0, s.anio.values),
                     "B3_anio_3_anios_caja_negativa": int(s.anio.values[np.where(tres)[0][0]]) if tres.any() else None})
    return pd.DataFrame(rows)


def sostenibilidad(a, km_red, umbral=0.90, vida=75):
    """Criterio C: razón entre la reposición del escenario y la que exige la vida útil (red / 75), promedio del horizonte."""
    s = a.groupby(["red", "escenario", "empresa"], as_index=False).km_rep.mean()
    s["km_red"] = [km_red[(r, e)] for r, e in zip(s.red, s.empresa)]
    s["razon_sostenibilidad"] = s.km_rep / (s.km_red / vida)
    s["bajo_umbral"] = s.razon_sostenibilidad < umbral
    return s
