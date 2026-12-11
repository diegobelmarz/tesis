# Datos requeridos

Estos archivos se generan desde `modelo_predictivo.Rmd` y son los insumos directos del modelo Pyomo:

- `cohortes_info.csv`: llave de cohortes con material, diametro y longitud total.
- `lambda_age.parquet`: tasa esperada de fallas por metro para cada cohorte y edad.
- `edad_inicial.parquet`: distribucion inicial de longitud por cohorte y edad.
- `longitudes.parquet`: longitud total por cohorte.
- `costos.parquet`: costo de reparar fallas y costo de reemplazar por metro para cada cohorte.
- `regla_ids.csv`: regla de reemplazo de cohortes, especialmente AC hacia PVC o fierro fundido segun diametro disponible.

No se copiaron aqui porque los archivos de `python/cartograficos/data/` no estan hidratados localmente en OneDrive. Para compartir una version ejecutable, copiar aqui esos archivos despues de descargarlos.

