# Actualización anual de la herramienta

La herramienta está pensada para que la SISS la vuelva a correr cada año con los datos nuevos, sin tocar el código.
Lo que cambia son los archivos de `datos/` y los parámetros de `config.py`.

## Lo que hay que reemplazar

| Insumo | Archivo | Quién lo tiene | Formato |
|---|---|---|---|
| Panel tramo-año AP y AS | `datos/prediccion/panel_{AP,AS}_<inicio>-<fin>_imputado.parquet` | Se construye con el PR012 (NBI) y el PR013 del año nuevo | Contrato en `docs/02_bd_prediccion.md` |
| Auditoría de fallas | `datos/prediccion/auditoria_fallas_{AP,AS}_imputado.csv` | Sale con el panel | Mismas columnas |
| Obras ejecutadas | `datos/costos/PR032001_<inicio>-<fin>.xlsx` | Protocolo PR032001 | Columnas del instructivo del protocolo |
| Series de datos SISS | `datos/costos/series_siss/*.xlsx` | Publicadas por la SISS | Formato Actual, mismos nombres de archivo |
| Sanciones (Formato Original) | `datos/costos/series_siss_original/0801*.xlsx` | Publicada por la SISS | Formato Original |
| Teleinspección (opcional) | `datos/complementarios/teleinspeccion/` | Unidad Técnica SISS | Compilado de respuestas a oficios |

## Lo que hay que cambiar en `config.py`

```python
ANIO_INICIO_PANEL = 2017      # solo si el panel parte en otro año
ANIO_FIN_PANEL = 2026         # el último año con fallas: es el año de validación y la red de partida
UF_2025 = ...                 # valor de la UF y la UTA del año base, si se quiere expresar todo en UF del año nuevo
```

Los demás parámetros (tasa de descuento, horizontes, vida útil, umbrales de colapso) son decisiones regulatorias; se
cambian solo si cambia el criterio.

## Orden de ejecución

```bash
bash correr_todo.sh --con-prediccion
```

1. `01_preparar_panel.py` revisa el panel nuevo y se detiene si no cumple el contrato (columnas, años, partición).
2. La predicción vuelve a estimar la binomial negativa con todos los años de entrenamiento y valida en el último año.
3. La base de costos se rehace con el PR032 y las series nuevas; los costos por metro y las multas se recalculan.
4. El modelo de costos proyecta desde la red vigente al cierre del año nuevo.

## Qué revisar después de actualizar

| Chequeo | Dónde | Señal de alerta |
|---|---|---|
| Observado / predicho en el año de validación, por empresa | `resultados/prediccion/nb/{AP,AS}/calibracion_empresa.csv` | Fuera de 0,8-1,2: cambió el registro de alguna empresa |
| Pendientes de edad por material | `resultados/prediccion/nb/{AP,AS}/pendientes_por_material.csv` | Cambios grandes de signo o de magnitud |
| Plausibilidad de las curvas λ(edad) | `resultados/prediccion/insumos_lcc/{AP,AS}/plausibilidad_insumos.csv` | Materiales con curva que baja |
| Costo por metro | hoja `C2_costo_reposicion` de `db/bbdd_costos_v1.xlsx` | Saltos de más de 30 % respecto del año anterior |
| Comparación de formatos de las series | `resultados/costos/diferencias_formatos.csv` | Diferencias nuevas que no sean revisiones |
| Año 1 de la proyección vs último año observado | dashboard de predicción | Brecha de más de 10 % en fallas por 100 km |

## Mejoras que la actualización permite

Con cada año nuevo de fallas la ventana crece y la pendiente de edad se estima con más tubos viejos, así que el piso de
crecimiento de 0,87 % (el supuesto que más pesa a largo plazo) depende cada vez menos de la analogía con Canadá. Con
registros anteriores a 2017 o catastros que conserven los tubos retirados, el piso se podría reemplazar por una
estimación propia (`docs/05_supuestos.md`).

## Otros modelos de predicción

Si la SISS usa otro modelo de predicción de fallas, el modelo de costos lo acepta de dos formas:

1. **Curvas por cohorte**: si el modelo entrega `lambda_age.csv`, `edad_inicial.csv` y `cohortes_info.csv` con el
   formato de `docs/02_bd_prediccion.md`, reemplaza a la binomial negativa en todo, incluido el costo mínimo.
2. **Proyección por escenario**: si solo entrega fallas y km repuestos por empresa, escenario y año, se deja el CSV en
   `datos/proyeccion_externa/` con el formato de `03_modelo_costos/06_proyeccion_externa.py` y se valoriza con la
   misma base de costos (todo menos el costo mínimo).
