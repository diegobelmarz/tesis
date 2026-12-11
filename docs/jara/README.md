# Proyecto redes AP - flujo principal

Esta carpeta contiene la version final y comentada del flujo principal detectado en `python/cartograficos/`.

## Archivos finales

- `code/01_modelo_predictivo_glm.Rmd`: prepara cartografia y fallas, ajusta el modelo de conteo y exporta los insumos para Pyomo.
- `code/02_evaluacion_modelo_glm.Rmd`: diagnostica la red, las fallas y el desempeno del modelo estadistico construido en el paso 1.
- `code/03_modelo_programacion_lineal_pyomo.ipynb`: resuelve los cinco escenarios finales del modelo de programacion lineal.
- `code/04_consolidacion_resultados.ipynb`: consolida los resultados finales generados por el paso 3.
- `data/README.md`: lista de insumos que debe contener `data/` para ejecutar el modelo de costos.
- `results/README.md`: estructura esperada de resultados del modelo Pyomo.

## Orden recomendado

1. Ejecutar `01_modelo_predictivo_glm.Rmd` para reconstruir `data/`.
2. Ejecutar `02_evaluacion_modelo_glm.Rmd` en la misma sesion, o cargar previamente los objetos generados por el paso 1.
3. Ejecutar `03_modelo_programacion_lineal_pyomo.ipynb` para resolver los cinco escenarios finales.
4. Ejecutar `04_consolidacion_resultados.ipynb` para producir CSV consolidados en `consolidado/`.

## Escenarios finales del paso 3

- `edad_prom`
- `km_min_05`
- `km_min_10`
- `km_min_133`
- `fallas_max`

No se incluyen casos combinados, limites duros de edad, suavizado ni restriccion de presupuesto inicial.

## Nota sobre datos

Los archivos grandes de cartografia, PR013, `data/` y resultados siguen viviendo fuera de esta carpeta para evitar duplicar archivos pesados y placeholders de OneDrive. Esta carpeta organiza el codigo final y la documentacion minima del flujo, no una copia completa de todos los datos.
