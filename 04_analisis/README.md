# Análisis por fase: tablas y figuras del informe

Cada fase corresponde a una etapa del trabajo y a una parte del informe. Todas escriben en `resultados/analisis/<fase>/`
(tablas `T*.csv` y figuras `F*.png`, con el mismo número que llevan en el informe o sus anexos).
Se corren desde la raíz del repositorio, en este orden, porque cada una usa lo anterior.

Para correrlas todas y juntar las salidas con la numeración del informe: `bash correr_informe.sh` (rápido, solo Python)
o `bash correr_informe.sh --completo` (con las corridas largas en R). Al final, `armar_informe.py` copia cada tabla y
figura a `resultados/informe/` y escribe el índice `resultados/informe/LEEME.md`. Sin la predicción en R, las fases 5 y 6
usan la predicción de respaldo de `datos/respaldo_prediccion/` (función `config.pred()`).

| Fase | Cómo se corre | Qué produce | Informe | Tiempo / requisitos |
|---|---|---|---|---|
| 0. Calidad de los datos | `python 04_analisis/fase0/fase0.py` | Embudo de fallas, pérdida no aleatoria (χ²), tasas por km-año, tramos con problemas, años de relleno | Cap. 7.1 y Anexo C | 1 min. T0_6 necesita `datos/prediccion/opcionales/asignacion_AS.parquet` (si no está, se omite) |
| 1. Diagnóstico de la red | `python 04_analisis/fase1/fase1.py` | Edad de la red, renovación detectada, red que cumple 75 años, tasa por banda de edad | Cap. 7.2 y Anexo D | 1 min; usa T0_8 de la fase 0 |
| 2. Binomial negativa (variantes) | `bash 04_analisis/fase2/correr.sh` y `python 04_analisis/fase2/fase2.py` | Especificaciones, pendientes, errores robustos, prueba de ceros, calibración | Cap. 7.3 y Anexo E | ~1 h (7 corridas del Rmd) |
| 2b. Tubos dudosos y ventana AS | `bash 04_analisis/fase2b/correr.sh` y `python 04_analisis/fase2b/fase2b.py` | Dudosos excluidos o como covariable; AS desde 2017 o 2021 | Anexo E | ~50 min (6 corridas) |
| 2c. Versión final de la binomial negativa | `bash 04_analisis/fase2c/correr.sh` | Corridas que usan las fases 3 a 5 | — | ~15 min |
| 3. Supervivencia | `bash 04_analisis/fase3/correr.sh` y `python 04_analisis/fase3/fase3.py` | Weibull PH y Random Survival Forest (150.000 episodios) | Cap. 7.3 y Anexo F | El RSF es lento: ~2 h por red con 2 núcleos (más rápido con más núcleos); usa 2c |
| 4. Benchmark de modelos | `python 04_analisis/fase4/fase4.py` | Comparación de 4 modelos en la validación 2025, plausibilidad de λ(edad), acotamiento | Cap. 7.4 y Anexo F | 5 min; usa 2c y 3 |
| 5. Insumos del modelo de costos | `Rscript 04_analisis/fase5/fase5_exportar.R` y `python 04_analisis/fase5/fase5.py` | Proyección sin reposición, sensibilidad de la edad de los dudosos | Cap. 7.5 | 2 min |
| 6. Versión final y verificaciones | scripts de `04_analisis/fase6/` | Coeficientes finales, XGBoost (opcional: `pip install xgboost` y panel sin imputar), sensibilidad del piso, verificaciones de datos | Cap. 7.4-7.5 y Anexos E-F | `version_final.py`, `sensibilidad_piso.py`, `cifras_finales.py`: 1 min |
| 7. Costos | `python 04_analisis/fase7_costos/fase7.py` | Valor presente por escenario, costo de equilibrio, rentabilidad, colapso, sensibilidad al piso, umbral con k de referencia (T7_6, F7_3) | Cap. 7.6-7.7 (objetivos 3 y 4) | 1 min; usa todo `03_modelo_costos` |
| Teleinspección | `python 04_analisis/teleinspeccion/itv.py` | Nota de condición CCTV vs riesgo predicho en colectores | Cap. 7.4 (contraste del modelo AS) | 1 min |

La fase 6 incluye `as_estructural.py`, el modelo de fallas estructurales de alcantarillado (código 2 del PR013): quedó
listo pero no se pudo correr porque el panel AS trae las fallas ya agregadas, sin el motivo de cada evento.
