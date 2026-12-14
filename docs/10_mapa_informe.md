# Mapa del informe: de dónde sale cada tabla y figura

Generado con `python 04_analisis/armar_informe.py --doc`. Para regenerar todo y juntarlo en `resultados/informe/` con la numeración del informe: `bash correr_informe.sh` (ver la sección «Requisitos»).

| N.º | Qué muestra | Script | Archivo de origen | Requiere |
|---|---|---|---|---|
| Tabla 1.1 | Longitud y reposición de las redes del sector | `—` | — | externo: Informe de Gestión SISS 2026 |
| Tabla 5.1 | Alternativas para estimar la tasa de falla | `—` | — | texto |
| Tabla 7.1 | Red que cumple 75 años, por decenio | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/T1_6_necesidad_reposicion_por_edad.csv` | rapido |
| Figura 7.1 | Red que cumple 75 años cada año, 2026-2055 | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/F1_4_red_que_cumple_75_anios.png`<br>`resultados/analisis/fase1/T1_5_red_que_cumple_75_anios_2026_2055.csv` | rapido |
| Tabla 7.2 | Pendiente de edad y elasticidad al diámetro | `04_analisis/fase6/version_final.py` | `resultados/analisis/fase6/T6_2_pendientes_edad_elasticidad_diametro.csv` | rapido |
| Tabla 7.3 | Comparación de modelos en la validación 2025 | `04_analisis/fase6/benchmark.py` | `resultados/analisis/fase6/T6_11_sintesis_benchmark.csv` | completo + opcionales (XGBoost) |
| Tabla 7.4 | Costo por metro, razón k, reposición observada y multas | `02_base_costos/04_construir_bd.py` | `db/costos.xlsx` | rapido |
| Tabla 7.5 | Costo de ciclo de vida por escenario y horizonte | `04_analisis/fase7_costos/fase7.py` | `resultados/analisis/fase7/T7_1_vp_escenarios.csv` | rapido |
| Tabla 7.6 | Umbral de reposición con k de referencia | `04_analisis/fase7_costos/fase7.py` | `resultados/analisis/fase7/T7_6_umbral_referencia.csv` | rapido |
| Tabla 7.7 | Valores de equilibrio del agua y de los cortes; compensaciones | `03_modelo_costos/08_costos_evitados.py y 09_sensibilidades.py` | `resultados/modelo/costos_evitados_equilibrio.csv`<br>`resultados/modelo/costos_evitados_insumos.csv`<br>`resultados/modelo/sens_compensacion.csv` | rapido |
| Figura 7.2 | Sensibilidad de la brecha (tornado) y escenario combinado | `03_modelo_costos/09_sensibilidades.py` | `resultados/analisis/fase7/F7_4_tornado.png`<br>`resultados/modelo/sens_tornado.csv`<br>`resultados/modelo/sens_combinado.csv` | rapido |
| Tabla 7.8 | Rentabilidad y criterios de colapso | `03_modelo_costos/05_colapso.py y 04_analisis/fase7_costos/fase7.py` | `resultados/analisis/fase7/T7_4_colapso_resumen.csv`<br>`resultados/modelo/colapso_C_red_sobre_vida_util.csv` | rapido |
| Sección 7.11 | Cifras del contraste con la teleinspección (AUC y km inspeccionados) | `04_analisis/teleinspeccion/itv.py` | `resultados/analisis/teleinspeccion/T_itv_3_auc_condicion.csv`<br>`resultados/analisis/teleinspeccion/T_itv_5_km_inspeccionados.csv` | rapido |
| Tabla 7.9 | Cumplimiento de los objetivos | `—` | — | texto |
| Sección 8.4 | Reposición correctiva cargada a la falla (metros por falla, k y brecha) | `03_modelo_costos/09_sensibilidades.py` | `resultados/modelo/sens_correctiva.csv` | rapido |
| Tabla 8.1 | Alternativas y extensiones | `—` | — | texto |
| Tabla 8.2 | Lo que no se sabe | `—` | — | texto |
| Tabla B.1 | Tramos del catastro por empresa y capa | `—` | — | externo: catastro PR012 completo (el repositorio trae solo la capa de redes) |
| Tabla B.2 | Km de red por empresa | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/T1_2_resumen_edad_red_2025.csv` | rapido |
| Tabla C.1 | Embudo de fallas | `04_analisis/fase0/fase0.py` | `resultados/analisis/fase0/T0_1_embudo_fallas.csv` | rapido |
| Tabla C.2 | Fallas que entran a la base por empresa y año | `04_analisis/fase0/fase0.py` | `resultados/analisis/fase0/T0_2_pct_fallas_que_entran_empresa_anio.csv` | rapido |
| Figura C.1 | Asignación espacial de las fallas, agua potable | `04_analisis/fase6/verificaciones.py` | `resultados/analisis/fase6/F6_10_asignacion_espacial_AP.png` | opcionales (asignacion_AP.parquet) |
| Figura C.2 | Asignación espacial de las obstrucciones, alcantarillado | `04_analisis/fase6/verificaciones.py` | `resultados/analisis/fase6/F6_11_asignacion_espacial_AS.png` | opcionales (asignacion_AS.parquet) |
| Tabla C.3 | Fallas anteriores al tubo vigente | `04_analisis/fase6/verificaciones.py` | `resultados/analisis/fase6/T6_14_fallas_anteriores_al_tramo_vigente.csv` | rapido |
| Figura C.3 | Fallas por km-año, agua potable | `04_analisis/fase0/fase0.py` | `resultados/analisis/fase0/F0_1_fallas_km_anio_AP.png` | rapido |
| Figura C.4 | Obstrucciones por km-año, alcantarillado | `04_analisis/fase0/fase0.py` | `resultados/analisis/fase0/F0_2_fallas_km_anio_AS.png` | rapido |
| Tabla C.4 | Años de instalación de relleno | `04_analisis/fase0/fase0.py` | `resultados/analisis/fase0/T0_8_anios_instalacion_relleno.csv` | rapido |
| Tabla D.1 | Edad de la red por material | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/T1_2_resumen_edad_red_2025.csv` | rapido |
| Tabla D.2 | Edad de la red por empresa | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/T1_2_resumen_edad_red_2025.csv` | rapido |
| Figura D.1 | Distribución de edad, alcantarillado | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/F1_2_distribucion_edad_red_AS.png` | rapido |
| Tabla D.3 | Renovación detectada y km instalados | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/T1_4_renovacion_promedio_2018_2025.csv` | rapido |
| Tabla D.4 | Red que cumple 75 años por empresa | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/T1_6_necesidad_reposicion_por_edad.csv` | rapido |
| Figura D.2 | Aguas Andinas: km por año de instalación (1976) | `04_analisis/fase6/verificaciones.py` | `resultados/analisis/fase6/F6_8_aguas_andinas_AP_km_por_anio_instalacion.png` | rapido |
| Tabla D.5 | Edad del tubo al fallar | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/T1_7_edad_al_fallar_por_material.csv` | rapido |
| Figura D.3 | Renovación frente a las referencias | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/F1_3_renovacion_vs_referencias.png` | rapido |
| Figura D.4 | Tasa de falla por edad, agua potable | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/F1_5_tasa_por_edad_AP.png` | rapido |
| Figura D.5 | Tasa de obstrucciones por edad, alcantarillado | `04_analisis/fase1/fase1.py` | `resultados/analisis/fase1/F1_6_tasa_por_edad_AS.png` | rapido |
| Tabla E.1 | Variantes según los tubos con año dudoso | `04_analisis/fase2b/fase2b.py` | `resultados/analisis/fase2b/T2b_1_comparacion_variantes.csv` | completo |
| Tabla E.2 | Edad lineal frente a spline | `04_analisis/fase2/fase2.py` | `resultados/analisis/fase2/T2_6_lineal_vs_spline.csv` | completo |
| Tabla E.3 | Prueba de exceso de ceros | `04_analisis/fase2/fase2.py` | `resultados/analisis/fase2/T2_4_prueba_exceso_ceros.csv` | completo |
| Tabla E.4 | Coeficientes de la binomial negativa, agua potable | `04_analisis/fase6/version_final.py` | `resultados/analisis/fase6/T6_1_coeficientes_nb_irr.csv` | rapido |
| Tabla E.5 | Coeficientes de la binomial negativa, alcantarillado | `04_analisis/fase6/version_final.py` | `resultados/analisis/fase6/T6_1_coeficientes_nb_irr.csv` | rapido |
| Figura E.1 | Tasa por edad en el rango observado, agua potable | `04_analisis/fase6/version_final.py` | `resultados/analisis/fase6/F6_1_lambda_edad_rango_observado_AP.png` | rapido |
| Figura E.2 | Tasa por edad en el rango observado, alcantarillado | `04_analisis/fase6/version_final.py` | `resultados/analisis/fase6/F6_2_lambda_edad_rango_observado_AS.png` | rapido |
| Tabla E.6 | PVC de agua potable: elasticidad al diámetro | `04_analisis/fase6/pvc_diametro.py` | `resultados/analisis/fase6/T6_20_pvc_AP_elasticidad_diametro_especificaciones.csv` | rapido |
| Tabla F.1 | Modelos: probabilidad de falla en 2025 | `04_analisis/fase6/benchmark.py` | `resultados/analisis/fase6/T6_4_benchmark_probabilidad_falla.csv` | completo + opcionales (XGBoost) |
| Tabla F.2 | Modelos de conteo: número de fallas en 2025 | `04_analisis/fase6/benchmark.py` | `resultados/analisis/fase6/T6_5_benchmark_numero_fallas.csv` | completo + opcionales (XGBoost) |
| Tabla F.3 | Diferencias entre modelos tácticos (bootstrap) | `04_analisis/fase6/benchmark.py y comparar_sin_xy.py` | `resultados/analisis/fase6/T6_7_bootstrap_xgboost_tactico.csv`<br>`resultados/analisis/fase6/T6_26_bootstrap_xgboost_sin_coordenadas.csv` | completo + opcionales (XGBoost) |
| Tabla F.4 | Plausibilidad de la curva por modelo | `04_analisis/fase6/benchmark.py` | `resultados/analisis/fase6/T6_8_plausibilidad_separada.csv` | completo + opcionales (XGBoost) |
| Figura F.1 | Tasa por edad de 0 a 100 años por modelo, agua potable | `04_analisis/fase6/benchmark.py` | `resultados/analisis/fase6/F6_3_lambda_edad_modelos_AP.png` | completo + opcionales (XGBoost) |
| Figura F.2 | Tasa por edad de 0 a 100 años por modelo, alcantarillado | `04_analisis/fase6/benchmark.py` | `resultados/analisis/fase6/F6_4_lambda_edad_modelos_AS.png` | completo + opcionales (XGBoost) |
| Tabla F.5 | Forma del modelo Weibull | `04_analisis/fase3/fase3.py` | `resultados/analisis/fase3/T3_2_forma_weibull.csv` | completo |
| Tabla F.6 | Pendiente de edad por empresa | `04_analisis/fase6/pendiente_por_empresa.py` | `resultados/analisis/fase6/T6_14_pendiente_por_empresa.csv` | rapido |
| Tabla F.7 | Fallas sin reposición como múltiplo de 2026, según la curva | `04_analisis/fase7_costos/fase7.py` | `resultados/analisis/fase7/T7_5_sensibilidad_piso.csv` | rapido |
| Figura F.3 | Fallas esperadas sin reposición | `04_analisis/fase5/fase5.py` | `resultados/analisis/fase5/F5_1_proyeccion_sin_reposicion.png` | rapido |
| Tabla F.8 | Fallas 2025 y multiplicador a 30 años por material (filas con piso 0,87) | `04_analisis/fase6/sensibilidad_piso.py` | `resultados/analisis/fase6/T6_13_sensibilidad_piso.csv` | rapido |
| Figura F.4 | Sensibilidad al piso de crecimiento | `04_analisis/fase6/sensibilidad_piso.py` | `resultados/analisis/fase6/F6_5_sensibilidad_piso.png` | rapido |
| Tabla F.9 | Multiplicador según la edad de los tubos dudosos | `04_analisis/fase5/fase5.py` | `resultados/analisis/fase5/T5_5_sensibilidad_edad_dudosos_empresa.csv` | rapido |
| Figura G.1 | Reposición de costo mínimo según k | `04_analisis/fase7_costos/fase7.py` | `resultados/analisis/fase7/F7_1_reposicion_optima_vs_k.png` | rapido |
| Figura G.2 | Red sobre el umbral con k de referencia | `04_analisis/fase7_costos/fase7.py` | `resultados/analisis/fase7/F7_3_umbral_referencia.png` | rapido |
| Figura G.3 | ROA proyectado | `04_analisis/fase7_costos/fase7.py` | `resultados/analisis/fase7/F7_2_roa_proyectado.png` | rapido |
| Figura G.4 | Teleinspección: nota según edad | `04_analisis/teleinspeccion/itv.py` | `resultados/analisis/teleinspeccion/F_itv_1_nota_por_edad.png` | rapido |
| Tabla G.1 | Brecha según el horizonte | `03_modelo_costos/09_sensibilidades.py` | `resultados/modelo/sens_horizonte.csv` | rapido |
| Tabla I.1 | Supuestos declarados | `—` | — | texto |
| Tabla J.1 | Componentes del repositorio | `—` | — | texto |

## Requisitos

- **rapido**: `bash correr_informe.sh` (~15 min, solo Python). Corre las fases rápidas de `04_analisis` y `correr_todo.sh`. Usa la predicción de respaldo de `datos/respaldo_prediccion/` (idéntica a la última corrida completa), así que no necesita R.
- **completo**: `bash correr_informe.sh --completo`. Agrega la predicción en R y las corridas largas de las fases 2, 2b, 2c, 3 y 4 (variantes de la binomial negativa, Weibull, Random Survival Forest y benchmark). Varias horas con 2 núcleos (el Random Survival Forest es lo más lento) y ~6 GB de RAM.
- **opcionales**: archivos que no están en el repositorio y van en `datos/prediccion/opcionales/`: `asignacion_AP.parquet` y `asignacion_AS.parquet` (cruce de cada falla con su tramo y el método usado) y `panel_AP_2017-2025.parquet` y `panel_AS_2017-2025.parquet` (panel sin imputar, con coordenadas, para XGBoost; además `pip install xgboost`). Sin ellos se omiten las Figuras C.1 y C.2, la Tabla 7.3 y las Tablas F.1 a F.4 y Figuras F.1 y F.2; el resto se genera igual.
- **texto** y **externo**: tablas escritas en el informe o tomadas de fuentes que no son parte del repositorio.
