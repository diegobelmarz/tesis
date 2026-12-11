"""
Paso 03.1 — Proyección física de la red por escenario y curva de falla: fallas, km repuestos y edad, 75 años.

Escenarios con reposición fija (no dependen de los costos):
  sin reposición · bajo 0,5 % · inercial 2023-2025 (por riesgo y por edad) · 1 % · tarifario 1,33 % · necesidad por edad
  · necesidad por edad suavizada (la misma reposición total, a tasa constante: restricción de suavizar el CAPEX)
Costo mínimo: depende de los costos solo a través de k = costo por evento / costo por metro, así que lo simulo para
una grilla de k (de 1 a 3.000 metros-equivalentes). Con eso:
  - el paso 03.2 interpola la trayectoria para el k real de cada empresa;
  - el paso 03.3 busca el k con que el óptimo repondría lo que hoy reponen las empresas (costo de equilibrio);
  - el informe puede mostrar el resultado con valores de referencia de k, sin depender de los costos de cada empresa.

Curvas de falla: base (piso 0,87 %, acotada con Weibull), alto (solo piso), piso 0,5 % y piso 1,4 %.

Uso:     python 03_modelo_costos/01_escenarios.py      (~3 minutos)
Salidas: resultados/modelo/fisico_escenarios.parquet, fisico_costo_minimo.parquet
"""
# %%
import time

import numpy as np
import pandas as pd
from motor import C, CURVAS, Red, costo_minimo, escenarios_fijos, simular

T = C.T_PROYECCION
K_GRID = [1, 3, 7, 15, 30, 50, 75, 100, 150, 200, 300, 500, 750, 1000, 1500, 2000, 3000]

# %%
if __name__ == "__main__":
    C.RES_MODELO.mkdir(parents=True, exist_ok=True)
    fis, cm = [], []
    for red_n in C.REDES:
        for curva in CURVAS:
            t0 = time.time()
            red = Red(red_n, curva)
            for esc in escenarios_fijos(red_n):
                o = simular(red, esc, T)
                o["escenario"], o["red"], o["curva"] = esc["id"], red_n, curva
                fis.append(o)
                if esc["id"] == "necesidad_75":
                    # Necesidad suavizada: la misma reposición total que la necesidad por edad en el horizonte, pero a tasa
                    # constante (lo más antiguo primero). Representa la restricción de suavizar el CAPEX que impone la
                    # tarifa (la empresa modelo anualiza la inversión) y la capacidad de ejecución de las empresas.
                    km_emp = o.groupby("empresa").km_rep.sum() / T * 1000       # metros por año, promedio del horizonte
                    tasa = {e: 100 * km_emp.get(e, 0) / red.L_emp[e] for e in C.EMPRESAS}
                    o2 = simular(red, {"id": "necesidad_suavizada", "regla": "edad", "tasa_emp": tasa}, T)
                    o2["escenario"], o2["red"], o2["curva"] = "necesidad_suavizada", red_n, curva
                    fis.append(o2)
            for k in K_GRID:   # la grilla va en las cuatro curvas: así el equilibrio se puede ver según el piso
                # cR = 1 y cF = k: como la decisión solo depende de la razón, esto basta para toda la grilla
                D = costo_minimo(red, np.full(len(red.ci), float(k)), np.ones(len(red.ci)))
                o = simular(red, {"regla": "optimo"}, T, D=D)
                o["k"], o["red"], o["curva"] = k, red_n, curva
                cm.append(o)
            print(f"{red_n} {curva}: {time.time() - t0:.0f} s", flush=True)
    pd.concat(fis).to_parquet(C.RES_MODELO / "fisico_escenarios.parquet", index=False)
    pd.concat(cm).to_parquet(C.RES_MODELO / "fisico_costo_minimo.parquet", index=False)
    print("listo")
