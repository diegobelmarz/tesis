"""Junta en resultados/informe/ las tablas y figuras del informe, con su número y en el orden en que aparecen.

Cada tabla o figura del informe viene de un archivo que escribe algún script del repositorio. Este script los copia
a resultados/informe/ con su posición y su número en el informe (por ejemplo, «08_Tabla_7.5__T7_1_vp_escenarios.csv») y escribe
resultados/informe/LEEME.md, un índice que dice de dónde sale cada una y si se encontró.

Las tablas que son texto (alternativas, objetivos, incógnitas) y las que vienen de fuentes externas no tienen archivo.

Requisitos de cada fila (columna «requiere»):
  rapido      bash correr_informe.sh (~15 min, solo Python; usa la predicción de respaldo de datos/respaldo_prediccion)
  completo    bash correr_informe.sh --completo (agrega las corridas en R: varias horas y ~6 GB de RAM)
  opcionales  archivos de datos/prediccion/opcionales/ que no están en el repositorio (ver docs/10_mapa_informe.md)
  texto       tabla escrita en el informe; externo: tomada de una fuente que no es parte del repositorio

Uso, desde la raíz:   python 04_analisis/armar_informe.py          (o  --doc  para reescribir docs/10_mapa_informe.md)
"""
import pathlib, shutil, sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
OUT = RAIZ / "resultados" / "informe"
A = "resultados/analisis/"
M = "resultados/modelo/"

# (número en el informe, qué muestra, archivos de origen, script que los escribe, requisito)
MAPA = [
    # --------------------------------------------------------------------------------------------- cuerpo
    ("Tabla 1.1", "Longitud y reposición de las redes del sector", [], "—", "externo: Informe de Gestión SISS 2026"),
    ("Tabla 5.1", "Alternativas para estimar la tasa de falla", [], "—", "texto"),
    ("Tabla 7.1", "Red que cumple 75 años, por decenio", [A + "fase1/T1_6_necesidad_reposicion_por_edad.csv"],
     "04_analisis/fase1/fase1.py", "rapido"),
    ("Figura 7.1", "Red que cumple 75 años cada año, 2026-2055",
     [A + "fase1/F1_4_red_que_cumple_75_anios.png", A + "fase1/T1_5_red_que_cumple_75_anios_2026_2055.csv"],
     "04_analisis/fase1/fase1.py", "rapido"),
    ("Tabla 7.2", "Pendiente de edad y elasticidad al diámetro", [A + "fase6/T6_2_pendientes_edad_elasticidad_diametro.csv"],
     "04_analisis/fase6/version_final.py", "rapido"),
    ("Tabla 7.3", "Comparación de modelos en la validación 2025", [A + "fase6/T6_11_sintesis_benchmark.csv"],
     "04_analisis/fase6/benchmark.py", "completo + opcionales (XGBoost)"),
    ("Tabla 7.4", "Costo por metro, razón k, reposición observada y multas", ["db/costos.xlsx"],
     "02_base_costos/04_construir_bd.py", "rapido"),
    ("Tabla 7.5", "Costo de ciclo de vida por escenario y horizonte", [A + "fase7/T7_1_vp_escenarios.csv"],
     "04_analisis/fase7_costos/fase7.py", "rapido"),
    ("Tabla 7.6", "Umbral de reposición con k de referencia", [A + "fase7/T7_6_umbral_referencia.csv"],
     "04_analisis/fase7_costos/fase7.py", "rapido"),
    ("Tabla 7.7", "Valores de equilibrio del agua y de los cortes; compensaciones",
     [M + "costos_evitados_equilibrio.csv", M + "costos_evitados_insumos.csv", M + "sens_compensacion.csv"],
     "03_modelo_costos/08_costos_evitados.py y 09_sensibilidades.py", "rapido"),
    ("Figura 7.2", "Sensibilidad de la brecha (tornado) y escenario combinado",
     [A + "fase7/F7_4_tornado.png", M + "sens_tornado.csv", M + "sens_combinado.csv"],
     "03_modelo_costos/09_sensibilidades.py", "rapido"),
    ("Tabla 7.8", "Rentabilidad y criterios de colapso",
     [A + "fase7/T7_4_colapso_resumen.csv", M + "colapso_C_red_sobre_vida_util.csv"],
     "03_modelo_costos/05_colapso.py y 04_analisis/fase7_costos/fase7.py", "rapido"),
    ("Sección 7.11", "Cifras del contraste con la teleinspección (AUC y km inspeccionados)",
     [A + "teleinspeccion/T_itv_3_auc_condicion.csv", A + "teleinspeccion/T_itv_5_km_inspeccionados.csv"],
     "04_analisis/teleinspeccion/itv.py", "rapido"),
    ("Tabla 7.9", "Cumplimiento de los objetivos", [], "—", "texto"),
    ("Sección 8.4", "Reposición correctiva cargada a la falla (metros por falla, k y brecha)", [M + "sens_correctiva.csv"],
     "03_modelo_costos/09_sensibilidades.py", "rapido"),
    ("Tabla 8.1", "Alternativas y extensiones", [], "—", "texto"),
    ("Tabla 8.2", "Lo que no se sabe", [], "—", "texto"),
    # --------------------------------------------------------------------------------------------- anexos
    ("Tabla B.1", "Tramos del catastro por empresa y capa", [], "—",
     "externo: catastro PR012 completo (el repositorio trae solo la capa de redes)"),
    ("Tabla B.2", "Km de red por empresa", [A + "fase1/T1_2_resumen_edad_red_2025.csv"], "04_analisis/fase1/fase1.py", "rapido"),
    ("Tabla C.1", "Embudo de fallas", [A + "fase0/T0_1_embudo_fallas.csv"], "04_analisis/fase0/fase0.py", "rapido"),
    ("Tabla C.2", "Fallas que entran a la base por empresa y año", [A + "fase0/T0_2_pct_fallas_que_entran_empresa_anio.csv"],
     "04_analisis/fase0/fase0.py", "rapido"),
    ("Figura C.1", "Asignación espacial de las fallas, agua potable", [A + "fase6/F6_10_asignacion_espacial_AP.png"],
     "04_analisis/fase6/verificaciones.py", "opcionales (asignacion_AP.parquet)"),
    ("Figura C.2", "Asignación espacial de las obstrucciones, alcantarillado", [A + "fase6/F6_11_asignacion_espacial_AS.png"],
     "04_analisis/fase6/verificaciones.py", "opcionales (asignacion_AS.parquet)"),
    ("Tabla C.3", "Fallas anteriores al tubo vigente", [A + "fase6/T6_14_fallas_anteriores_al_tramo_vigente.csv"],
     "04_analisis/fase6/verificaciones.py", "rapido"),
    ("Figura C.3", "Fallas por km-año, agua potable", [A + "fase0/F0_1_fallas_km_anio_AP.png"], "04_analisis/fase0/fase0.py", "rapido"),
    ("Figura C.4", "Obstrucciones por km-año, alcantarillado", [A + "fase0/F0_2_fallas_km_anio_AS.png"],
     "04_analisis/fase0/fase0.py", "rapido"),
    ("Tabla C.4", "Años de instalación de relleno", [A + "fase0/T0_8_anios_instalacion_relleno.csv"], "04_analisis/fase0/fase0.py", "rapido"),
    ("Tabla D.1", "Edad de la red por material", [A + "fase1/T1_2_resumen_edad_red_2025.csv"], "04_analisis/fase1/fase1.py", "rapido"),
    ("Tabla D.2", "Edad de la red por empresa", [A + "fase1/T1_2_resumen_edad_red_2025.csv"], "04_analisis/fase1/fase1.py", "rapido"),
    ("Figura D.1", "Distribución de edad, alcantarillado", [A + "fase1/F1_2_distribucion_edad_red_AS.png"],
     "04_analisis/fase1/fase1.py", "rapido"),
    ("Tabla D.3", "Renovación detectada y km instalados", [A + "fase1/T1_4_renovacion_promedio_2018_2025.csv"],
     "04_analisis/fase1/fase1.py", "rapido"),
    ("Tabla D.4", "Red que cumple 75 años por empresa", [A + "fase1/T1_6_necesidad_reposicion_por_edad.csv"],
     "04_analisis/fase1/fase1.py", "rapido"),
    ("Figura D.2", "Aguas Andinas: km por año de instalación (1976)", [A + "fase6/F6_8_aguas_andinas_AP_km_por_anio_instalacion.png"],
     "04_analisis/fase6/verificaciones.py", "rapido"),
    ("Tabla D.5", "Edad del tubo al fallar", [A + "fase1/T1_7_edad_al_fallar_por_material.csv"], "04_analisis/fase1/fase1.py", "rapido"),
    ("Figura D.3", "Renovación frente a las referencias", [A + "fase1/F1_3_renovacion_vs_referencias.png"],
     "04_analisis/fase1/fase1.py", "rapido"),
    ("Figura D.4", "Tasa de falla por edad, agua potable", [A + "fase1/F1_5_tasa_por_edad_AP.png"], "04_analisis/fase1/fase1.py", "rapido"),
    ("Figura D.5", "Tasa de obstrucciones por edad, alcantarillado", [A + "fase1/F1_6_tasa_por_edad_AS.png"],
     "04_analisis/fase1/fase1.py", "rapido"),
    ("Tabla E.1", "Variantes según los tubos con año dudoso", [A + "fase2b/T2b_1_comparacion_variantes.csv"],
     "04_analisis/fase2b/fase2b.py", "completo"),
    ("Tabla E.2", "Edad lineal frente a spline", [A + "fase2/T2_6_lineal_vs_spline.csv"], "04_analisis/fase2/fase2.py", "completo"),
    ("Tabla E.3", "Prueba de exceso de ceros", [A + "fase2/T2_4_prueba_exceso_ceros.csv"], "04_analisis/fase2/fase2.py", "completo"),
    ("Tabla E.4", "Coeficientes de la binomial negativa, agua potable", [A + "fase6/T6_1_coeficientes_nb_irr.csv"],
     "04_analisis/fase6/version_final.py", "rapido"),
    ("Tabla E.5", "Coeficientes de la binomial negativa, alcantarillado", [A + "fase6/T6_1_coeficientes_nb_irr.csv"],
     "04_analisis/fase6/version_final.py", "rapido"),
    ("Figura E.1", "Tasa por edad en el rango observado, agua potable", [A + "fase6/F6_1_lambda_edad_rango_observado_AP.png"],
     "04_analisis/fase6/version_final.py", "rapido"),
    ("Figura E.2", "Tasa por edad en el rango observado, alcantarillado", [A + "fase6/F6_2_lambda_edad_rango_observado_AS.png"],
     "04_analisis/fase6/version_final.py", "rapido"),
    ("Tabla E.6", "PVC de agua potable: elasticidad al diámetro", [A + "fase6/T6_20_pvc_AP_elasticidad_diametro_especificaciones.csv"],
     "04_analisis/fase6/pvc_diametro.py", "rapido"),
    ("Tabla F.1", "Modelos: probabilidad de falla en 2025", [A + "fase6/T6_4_benchmark_probabilidad_falla.csv"],
     "04_analisis/fase6/benchmark.py", "completo + opcionales (XGBoost)"),
    ("Tabla F.2", "Modelos de conteo: número de fallas en 2025", [A + "fase6/T6_5_benchmark_numero_fallas.csv"],
     "04_analisis/fase6/benchmark.py", "completo + opcionales (XGBoost)"),
    ("Tabla F.3", "Diferencias entre modelos tácticos (bootstrap)",
     [A + "fase6/T6_7_bootstrap_xgboost_tactico.csv", A + "fase6/T6_26_bootstrap_xgboost_sin_coordenadas.csv"],
     "04_analisis/fase6/benchmark.py y comparar_sin_xy.py", "completo + opcionales (XGBoost)"),
    ("Tabla F.4", "Plausibilidad de la curva por modelo", [A + "fase6/T6_8_plausibilidad_separada.csv"],
     "04_analisis/fase6/benchmark.py", "completo + opcionales (XGBoost)"),
    ("Figura F.1", "Tasa por edad de 0 a 100 años por modelo, agua potable", [A + "fase6/F6_3_lambda_edad_modelos_AP.png"],
     "04_analisis/fase6/benchmark.py", "completo + opcionales (XGBoost)"),
    ("Figura F.2", "Tasa por edad de 0 a 100 años por modelo, alcantarillado", [A + "fase6/F6_4_lambda_edad_modelos_AS.png"],
     "04_analisis/fase6/benchmark.py", "completo + opcionales (XGBoost)"),
    ("Tabla F.5", "Forma del modelo Weibull", [A + "fase3/T3_2_forma_weibull.csv"], "04_analisis/fase3/fase3.py", "completo"),
    ("Tabla F.6", "Pendiente de edad por empresa", [A + "fase6/T6_14_pendiente_por_empresa.csv"],
     "04_analisis/fase6/pendiente_por_empresa.py", "rapido"),
    ("Tabla F.7", "Fallas sin reposición como múltiplo de 2026, según la curva", [A + "fase7/T7_5_sensibilidad_piso.csv"],
     "04_analisis/fase7_costos/fase7.py", "rapido"),
    ("Figura F.3", "Fallas esperadas sin reposición", [A + "fase5/F5_1_proyeccion_sin_reposicion.png"], "04_analisis/fase5/fase5.py", "rapido"),
    ("Tabla F.8", "Fallas 2025 y multiplicador a 30 años por material (filas con piso 0,87)",
     [A + "fase6/T6_13_sensibilidad_piso.csv"], "04_analisis/fase6/sensibilidad_piso.py", "rapido"),
    ("Figura F.4", "Sensibilidad al piso de crecimiento", [A + "fase6/F6_5_sensibilidad_piso.png"],
     "04_analisis/fase6/sensibilidad_piso.py", "rapido"),
    ("Tabla F.9", "Multiplicador según la edad de los tubos dudosos", [A + "fase5/T5_5_sensibilidad_edad_dudosos_empresa.csv"],
     "04_analisis/fase5/fase5.py", "rapido"),
    ("Figura G.1", "Reposición de costo mínimo según k", [A + "fase7/F7_1_reposicion_optima_vs_k.png"],
     "04_analisis/fase7_costos/fase7.py", "rapido"),
    ("Figura G.2", "Red sobre el umbral con k de referencia", [A + "fase7/F7_3_umbral_referencia.png"],
     "04_analisis/fase7_costos/fase7.py", "rapido"),
    ("Figura G.3", "ROA proyectado", [A + "fase7/F7_2_roa_proyectado.png"], "04_analisis/fase7_costos/fase7.py", "rapido"),
    ("Figura G.4", "Teleinspección: nota según edad", [A + "teleinspeccion/F_itv_1_nota_por_edad.png"],
     "04_analisis/teleinspeccion/itv.py", "rapido"),
    ("Tabla G.1", "Brecha según el horizonte", [M + "sens_horizonte.csv"], "03_modelo_costos/09_sensibilidades.py", "rapido"),
    ("Tabla I.1", "Supuestos declarados", [], "—", "texto"),
    ("Tabla J.1", "Componentes del repositorio", [], "—", "texto"),
]


def nombre(orden, num, origen):
    """«08_Tabla_7.5__T7_1_vp_escenarios.csv»: el prefijo deja los archivos en el orden del informe."""
    return f"{orden:02d}_" + num.replace(" ", "_") + "__" + pathlib.Path(origen).name


def armar():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    filas, faltan = [], []
    for orden, (num, que, origenes, script, req) in enumerate(MAPA, 1):
        if not origenes:
            filas.append(f"| {num} | {que} | — | {req} | sin archivo |")
            continue
        ok = []
        for o in origenes:
            src = RAIZ / o
            if src.exists():
                shutil.copy2(src, OUT / nombre(orden, num, o)); ok.append(True)
            else:
                ok.append(False)
        estado = "ok" if all(ok) else ("parcial" if any(ok) else "falta")
        if estado != "ok":
            faltan.append((num, req))
        fuentes = "<br>".join(f"`{o}`" for o in origenes)
        filas.append(f"| {num} | {que} | `{script}`<br>{fuentes} | {req} | {estado} |")
    cab = ["# Tablas y figuras del informe", "",
           "Generado por `04_analisis/armar_informe.py`. Cada archivo lleva adelante su posición y su número en el informe "
           "(por ejemplo, `08_Tabla_7.5__T7_1_vp_escenarios.csv`), así que la carpeta queda en el orden del informe.",
           "", "| N.º | Qué muestra | Script y archivo de origen | Requiere | Estado |", "|---|---|---|---|---|"]
    (OUT / "LEEME.md").write_text("\n".join(cab + filas) + "\n", encoding="utf-8")
    n_arch = sum(1 for _, _, o, _, _ in MAPA if o)
    print(f"{n_arch - len(faltan)} de {n_arch} tablas y figuras con archivo quedaron en {OUT.relative_to(RAIZ)}/")
    for num, req in faltan:
        print(f"   falta {num}  (requiere: {req})")
    print("Índice: resultados/informe/LEEME.md")


def doc():
    """Escribe docs/10_mapa_informe.md con el mismo mapa, sin estado."""
    lin = ["# Mapa del informe: de dónde sale cada tabla y figura", "",
           "Generado con `python 04_analisis/armar_informe.py --doc`. Para regenerar todo y juntarlo en "
           "`resultados/informe/` con la numeración del informe: `bash correr_informe.sh` (ver la sección «Requisitos»).", "",
           "| N.º | Qué muestra | Script | Archivo de origen | Requiere |", "|---|---|---|---|---|"]
    for num, que, origenes, script, req in MAPA:
        lin.append(f"| {num} | {que} | `{script}` | {'<br>'.join(f'`{o}`' for o in origenes) or '—'} | {req} |")
    lin += ["", "## Requisitos", "",
            "- **rapido**: `bash correr_informe.sh` (~15 min, solo Python). Corre las fases rápidas de `04_analisis` y "
            "`correr_todo.sh`. Usa la predicción de respaldo de `datos/respaldo_prediccion/` (idéntica a la última corrida "
            "completa), así que no necesita R.",
            "- **completo**: `bash correr_informe.sh --completo`. Agrega la predicción en R y las corridas largas de las fases "
            "2, 2b, 2c, 3 y 4 (variantes de la binomial negativa, Weibull, Random Survival Forest y benchmark). Varias horas "
            "con 2 núcleos (el Random Survival Forest es lo más lento) y ~6 GB de RAM.",
            "- **opcionales**: archivos que no están en el repositorio y van en `datos/prediccion/opcionales/`: "
            "`asignacion_AP.parquet` y `asignacion_AS.parquet` (cruce de cada falla con su tramo y el método usado) y "
            "`panel_AP_2017-2025.parquet` y `panel_AS_2017-2025.parquet` (panel sin imputar, con coordenadas, para XGBoost; "
            "además `pip install xgboost`). Sin ellos se omiten las Figuras C.1 y C.2, la Tabla 7.3 y las Tablas F.1 a F.4 "
            "y Figuras F.1 y F.2; el resto se genera igual.",
            "- **texto** y **externo**: tablas escritas en el informe o tomadas de fuentes que no son parte del repositorio."]
    (RAIZ / "docs" / "10_mapa_informe.md").write_text("\n".join(lin) + "\n", encoding="utf-8")
    print("docs/10_mapa_informe.md")


if __name__ == "__main__":
    doc() if "--doc" in sys.argv else armar()
