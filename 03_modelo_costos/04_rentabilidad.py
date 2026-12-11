"""
Paso 03.4 — Rentabilidad proyectada por empresa (agua potable + alcantarillado), año a año y por escenario.

Método "tendencia + delta" (acordado con el supervisor, reunión del 29-11-2026)
  No intento proyectar todo el estado de resultados de una empresa: eso depende de tarifas futuras, demanda y
  decisiones que el modelo no conoce. Proyecto la línea base 2025 (series SISS) con el crecimiento del volumen
  facturado y le resto solo lo que cambia por las tuberías:
    ΔOPEX_t  = reparaciones (y multas) del año t − las del año 1
    ΔCAPEX_t = reposición del año t − la reposición actual (escenario inercial, año 1); se activa y se deprecia en 75 años
  Así el ROA proyectado responde una pregunta acotada: ¿cuánto cambia la rentabilidad por la estrategia de reposición?

Indicadores (calculo.proyectar_rentabilidad)
  ROA                         resultado operacional / activos (como la serie SISS 0312)
  ROA después de impuestos    ROA × razón observada después/antes de impuestos de cada empresa (2025)
  valor / libro               ROA después de impuestos / costo de capital internacional del agua (4,2 %);
                              bajo 1, un comprador pagaría menos que el valor libro (criterio B2)
  margen de caja              (EBITDA − reposición) / ingresos

Uso:     python 03_modelo_costos/04_rentabilidad.py
Salida:  resultados/modelo/rentabilidad.parquet
"""
# %%
import pandas as pd
from calculo import proyectar_rentabilidad
from motor import C, leer_bd

# %%
if __name__ == "__main__":
    a = pd.read_parquet(C.RES_MODELO / "costos_anuales.parquet")
    a = a[(a.curva == "base") & (a.nivel_costo == "base")]
    a = a.groupby(["multas", "escenario", "empresa", "t", "anio"], as_index=False)[["opex_reparacion", "opex_multas", "capex", "fallas", "km_rep"]].sum()
    fin = leer_bd("financiero_2025").set_index("empresa")
    ref = a[(a.t == 1) & (a.escenario == "promedio_riesgo")].set_index(["multas", "empresa"]).capex
    o = pd.concat([proyectar_rentabilidad(fin.loc[e], g, C.VIDA_CONTABLE, ref.loc[(m, e)], C.COSTO_CAPITAL_INTERNACIONAL)
                   for (m, esc, e), g in a.groupby(["multas", "escenario", "empresa"])], ignore_index=True)
    o.to_parquet(C.RES_MODELO / "rentabilidad.parquet", index=False)
    anios = [C.ANIO_BASE + 1] + [C.ANIO_BASE + h for h in C.HORIZONTES]
    print("ROA proyectado (sin multas):")
    print(o[(~o.multas) & o.anio.isin(anios)].pivot_table(index=["empresa", "escenario"], columns="anio", values="roa").round(3).to_string())
