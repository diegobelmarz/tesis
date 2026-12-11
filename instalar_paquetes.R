# Paquetes de R de la predicción de fallas (01_prediccion_fallas) y de los análisis por fase (04_analisis).
# Uso (una vez): Rscript instalar_paquetes.R
pk <- c("dplyr", "tidyr", "readr", "data.table", "Matrix", "MASS", "pscl", "ranger", "sandwich", "rmarkdown", "knitr", "tibble")
falta <- setdiff(pk, rownames(installed.packages()))
if (length(falta)) install.packages(falta, repos = "https://cloud.r-project.org")
# arrow es opcional: solo se usa si se le pasa un .parquet a 02_binomial_negativa.Rmd (por defecto lee el csv.gz que
# deja 01_preparar_panel.py). Para ver el Rmd renderizado en VS Code hace falta además pandoc (viene con RStudio).
cat("Listo:", paste(pk, collapse = ", "), "\n")
