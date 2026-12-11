"""Empaqueta los datos de dashboards/datos para el dashboard web de predicción: JSON compacto {columns, data, meta},
con el código que los produjo en meta (los lectores lo ven en Sources)."""
import sys, pathlib, json, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import pandas as pd, numpy as np
OUT = C.DASH / "web"; D = C.DASH / "datos"
def codigo(rel): return {"label": rel, "value": (C.ROOT / rel).read_text(encoding="utf-8"), "type": "code", "lang": "python"}
def empaquetar(csv, nombre, meta):
    d = pd.read_csv(D / csv)
    data = [[None if (isinstance(v, float) and np.isnan(v)) else (v.item() if hasattr(v, "item") else v) for v in fila] for fila in d.itertuples(index=False)]
    obj = {"columns": list(d.columns), "data": data, "meta": meta}
    (OUT / nombre).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(nombre, len(d), f"{(OUT / nombre).stat().st_size / 1e6:.2f} MB")
base = [{"label": "Entrada", "value": "λ(edad) por cohorte de la binomial negativa (01_prediccion_fallas, curvas base, alta, piso 0,5 % y 1,4 %); "
                                       "paneles tramo-año 2017-2025 (lo observado); base de costos db/costos.sqlite (tasas de reposición y costo mínimo)."},
        {"label": "Generado", "value": datetime.date.today().isoformat()}]
empaquetar("prediccion_indicadores.csv", "prediccion_indicadores.json",
           base + [codigo("03_modelo_costos/07_exportar_dashboards.py"), codigo("03_modelo_costos/motor.py"), codigo("03_modelo_costos/01_escenarios.py"), codigo("03_modelo_costos/00_observado.py")])
empaquetar("prediccion_material.csv", "prediccion_material.json", base + [codigo("03_modelo_costos/07_exportar_dashboards.py")])
