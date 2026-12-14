"""
Paso 03.8 — Agua perdida y cortes de servicio: ¿cuánto tendrían que valer para que reponer conviniera?

El costo mínimo del paso 03.1 solo considera lo que la empresa paga por cada falla (reparación y, en una variante,
multas). Reponer también evita otras dos cosas que no tienen un precio observado:
  1. agua perdida en fugas de la red de distribución (parte del agua no facturada, ANF);
  2. horas de servicio interrumpido para los clientes (cortes de agua potable y obstrucciones de alcantarillado).

Como no se conoce su valor, no lo supongo: calculo el valor de equilibrio. Del paso 03.3 sale el costo por falla con
el que el óptimo repondría lo que hoy reponen las empresas (o el 1,33 %). La diferencia con el costo de reparar es lo
que tendrían que aportar el agua o los cortes:

  Δ        = costo por falla de equilibrio − costo de reparar                         (UF por falla)
  agua:    v*  = Δ · λ̄ / (q · f)     precio del m³ con el que el agua cubre toda la brecha
  cortes:  v_ch* = Δ / ch            valor de una hora sin servicio para un cliente que cubre toda la brecha

  q   = pérdida física de la red (m³ por metro de red al año) = (ANF − consumo no autorizado − consumo autorizado no
        facturado − submedición) / km de red. Submedición: 5 % o 10 % de lo facturado (supuesto; series 0301, 0314, 0113).
  λ̄   = fallas esperadas por metro de red en el año base (modelo de fallas).
  f   = fracción de esa pérdida que se elimina al reponer el metro (no se conoce: 0,1; 0,3; 1,0).
  ch  = clientes afectados × duración por evento no programado, promedio 2021-2025 (AP, serie 0403) o 2021-2023
        (AS, serie 0406).

Supuesto que hay que leer con cuidado: la fuga de un metro es proporcional a su tasa de fallas (q · λ(a) / λ̄). Así,
cada falla "lleva" una fuga de q/λ̄ m³ y el agua se suma al costo por falla sin cambiar la optimización. No hay ANF por
sector para probar esa proporcionalidad.

Uso:     python 03_modelo_costos/08_costos_evitados.py
Salidas: resultados/modelo/costos_evitados_equilibrio.csv, costos_evitados_insumos.csv
"""
# %%
import openpyxl
import pandas as pd
from motor import C, emp_de, leer_bd

F = [0.1, 0.3, 1.0]
SUBMED = [0.05, 0.10]
H = 50


def hoja_2025(archivo, hoja):
    """Series 0314: una columna de 2025 con el nombre de la empresa en la segunda columna (miles de m³)."""
    wb = openpyxl.load_workbook(C.DATOS / "costos" / "series_siss" / archivo, read_only=True, data_only=True)
    out = {}
    for r in wb[hoja].iter_rows(values_only=True):
        if len(r) >= 3 and isinstance(r[1], str) and emp_de(r[1]) in C.EMPRESAS and isinstance(r[2], (int, float)):
            out.setdefault(emp_de(r[1]), float(r[2]))
    return pd.Series(out)


# %%
if __name__ == "__main__":
    s = pd.read_parquet(C.RES / "costos" / "series_siss_largo.parquet")

    def serie(cod, hoja, anios):
        x = s[(s.codigo == cod) & (s.hoja == hoja) & (s.anio.isin(anios)) & (s.empresa.isin(C.EMPRESAS))]
        return x.pivot_table(index="empresa", columns="anio", values="valor")

    uf = float(leer_bd("parametros").set_index("parametro").valor["uf_2025"])
    prod = serie("0301", "Producción AP", [2025])[2025] / 1000          # millones de m³
    fact = serie("0301", "Facturación AP", [2025])[2025] / 1000
    km_red = serie("0113", "Red Distribución", [2025])[2025] / 1000    # km
    no_aut = hoja_2025("0314 Agua No Contabilizada.xlsx", "Consumo No Autorizado") / 1000
    aut_nf = hoja_2025("0314 Agua No Contabilizada.xlsx", "Consumo Aut. No Facturado") / 1000
    tarifa = serie("0313", "Tarifa Media Anual", [2024])[2024]            # $/m³ (2025 aún no publicado)
    costo_m3 = serie("0306", "Costo por m3 Facturado", [2025])[2025]       # $/m³, costo medio (no marginal)

    ap_cli = serie("0403", "ClientesPorInterrupcionesNoProg", range(2021, 2026))
    ap_dur = serie("0403", "DuraciónPorCorteNoProgramado", range(2021, 2026))
    as_cli = serie("0406", "ClientesPorObstruccionesNoProg", range(2021, 2024))
    as_dur = serie("0406", "DuraciónPorObstrucciónNoProg", range(2021, 2024))
    ch = {"AP": (ap_cli * ap_dur).mean(axis=1), "AS": (as_cli * as_dur).mean(axis=1)}

    fis = pd.read_parquet(C.RES_MODELO / "fisico_escenarios.parquet")
    b = fis[(fis.curva == "base") & (fis.escenario == "sin_reposicion") & (fis.t == 1)].groupby(["red", "empresa"])[["km", "fallas"]].sum()
    lam = b.fallas / (b.km * 1000)                                          # fallas por metro y año

    eq = pd.read_parquet(C.RES_MODELO / "equilibrio.parquet")
    eq = eq[(eq.curva == "base") & (eq.horizonte == H)]

    ins = pd.DataFrame({"anf_mm3": prod - fact, "pct_anf": (prod - fact) / prod, "no_autorizado_mm3": no_aut,
                        "aut_no_facturado_mm3": aut_nf, "facturacion_mm3": fact, "km_red_0113": km_red,
                        "tarifa_media_clp_m3": tarifa, "costo_m3_facturado_clp": costo_m3,
                        "ch_por_evento_AP": ch["AP"], "ch_por_evento_AS": ch["AS"]})
    for sm in SUBMED:
        ins[f"perdida_fisica_mm3_sub{int(sm * 100)}"] = ins.anf_mm3 - ins.no_autorizado_mm3 - ins.aut_no_facturado_mm3 - sm * ins.facturacion_mm3
        ins[f"q_m3_m_sub{int(sm * 100)}"] = ins[f"perdida_fisica_mm3_sub{int(sm * 100)}"] * 1e6 / (ins.km_red_0113 * 1000)
    ins["lambda_ap_fallas_km"] = lam["AP"] * 1000
    ins["lambda_as_fallas_km"] = lam["AS"] * 1000

    filas = []
    for _, r in eq.iterrows():
        e, red = r.empresa, r.red
        delta = r.costo_evento_equilibrio_uf - r.costo_evento_actual_uf
        fila = {"red": red, "empresa": e, "meta": r.meta, "k_equilibrio_m": r.k_equilibrio_m, "delta_uf_por_falla": delta,
                "ch_por_evento": ch[red][e], "v_ch_equilibrio_clp": delta * uf / ch[red][e]}
        if red == "AP":
            for sm in SUBMED:
                q = ins.loc[e, f"q_m3_m_sub{int(sm * 100)}"]
                for f in F:
                    fila[f"v_m3_equilibrio_clp_sub{int(sm * 100)}_f{f}"] = delta * lam[(red, e)] / (q * f) * uf
            fila["tarifa_media_clp_m3"], fila["costo_m3_facturado_clp"] = tarifa[e], costo_m3[e]
        filas.append(fila)
    o = pd.DataFrame(filas)
    ins.to_csv(C.RES_MODELO / "costos_evitados_insumos.csv")
    o.to_csv(C.RES_MODELO / "costos_evitados_equilibrio.csv", index=False)
    pd.set_option("display.width", 250)
    print(ins.round(3).T.to_string())
    print(o.round(0).to_string(index=False))
