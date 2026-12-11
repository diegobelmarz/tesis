# Paso 01.4 - 04_insumos_lcc.R
# -----------------------------------------------------------------------------
# Construye los insumos del LCC a partir de la binomial negativa (paso 01.2) y de la
# forma Weibull (paso 01.3). Es la interfaz entre la predicción y el modelo de costos:
# lo que sale de aquí es lo único que el modelo de costos lee de la predicción.
#   1. Piso de envejecimiento: los materiales cuya pendiente de edad es menor que
#      el piso conservan su λ en la edad de referencia y crecen al ritmo del piso.
#   2. Acotamiento: desde la edad máxima observada del material, λ crece cada año a
#        máx(piso, mín(crecimiento de la curva con piso, crecimiento Weibull en esa edad))
#      con crecimiento Weibull g(t) = ((t+2)^k − (t+1)^k) / ((t+1)^k − t^k) − 1.
#   3. Exporta lambda_age.csv (base, acotada), lambda_age_escenario_alto.csv (solo piso),
#      edad_inicial(_nominal).csv, cohortes_info.csv, rango_edad_observado.csv
#      y el chequeo de plausibilidad de evaluar_lambda.R.
#
# Uso: Rscript 04_insumos_lcc.R <red> <dir_nb> <weibull_forma.csv> <dir_salida> [piso_pct=0.87]
# -----------------------------------------------------------------------------
suppressPackageStartupMessages({library(dplyr); library(readr)})
a <- commandArgs(TRUE)
red <- a[1]; dir_nb <- a[2]; forma_path <- a[3]; out <- file.path(a[4], red)
piso_pct <- if (length(a) >= 5) as.numeric(a[5]) else 0.87
piso <- piso_pct / 100
dir.create(out, recursive = TRUE, showWarnings = FALSE)
script_dir <- dirname(normalizePath(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE))))
source(file.path(script_dir, "evaluar_lambda.R"))

lee <- function(f) read_csv(file.path(dir_nb, f), show_col_types = FALSE)
ci <- lee("cohortes_info.csv"); la <- lee("lambda_age.csv"); pe <- lee("pendientes_por_material.csv")
ro <- lee("rango_edad_observado.csv"); ei <- lee("edad_inicial.csv")
ei_alt <- if (file.exists(file.path(dir_nb, "edad_inicial_nominal.csv"))) lee("edad_inicial_nominal.csv") else lee("edad_inicial_imputada.csv")
k <- read_csv(forma_path, show_col_types = FALSE) %>% filter(as.character(estado) == "0") %>% dplyr::select(material_grupo, k)

# 1. Piso
debiles <- pe$material_grupo[pe$beta_edad < log(1 + piso)]
alto <- la %>% left_join(ci %>% dplyr::select(cohorte_id, material_grupo), by = "cohorte_id") %>%
  left_join(ro %>% dplyr::select(material_grupo, edad_ref, edad_max_obs), by = "material_grupo") %>%
  arrange(cohorte_id, edad) %>% group_by(cohorte_id) %>%
  mutate(lambda_per_m = if (material_grupo[1] %in% debiles)
           lambda_per_m[edad == edad_ref[1]] * (1 + piso)^(edad - edad_ref[1]) else lambda_per_m) %>%
  ungroup()

# 2. Acotamiento
g_weib <- function(kk, t) ((t + 2)^kk - (t + 1)^kk) / ((t + 1)^kk - t^kk) - 1
acotar <- function(lam, edad, a_max, kk) {
  out <- lam
  for (i in seq_along(lam)[-1]) {
    if (edad[i] <= a_max) next
    g <- max(piso, min(lam[i] / lam[i - 1] - 1, g_weib(kk, edad[i - 1])))
    out[i] <- out[i - 1] * (1 + g)
  }
  out
}
base <- alto %>% left_join(k, by = "material_grupo") %>% group_by(cohorte_id) %>%
  mutate(lambda_per_m = acotar(lambda_per_m, edad, edad_max_obs[1], k[1])) %>% ungroup()

fmt <- function(d) d %>% transmute(cohorte_id, edad, lambda_per_m, lambda_per_km = 1000 * lambda_per_m)
write_csv(fmt(base), file.path(out, "lambda_age.csv"))
write_csv(fmt(alto), file.path(out, "lambda_age_escenario_alto.csv"))
write_csv(ei, file.path(out, "edad_inicial.csv")); write_csv(ei_alt, file.path(out, "edad_inicial_nominal.csv"))
write_csv(ci, file.path(out, "cohortes_info.csv")); write_csv(ro, file.path(out, "rango_edad_observado.csv"))

# 3. Plausibilidad sobre la trayectoria de la red real a 30 años
res <- list()
for (l in c("base", "alto")) for (e in c("imputada", "nominal")) {
  x <- suppressWarnings(evaluar_lambda(fmt(if (l == "base") base else alto), ci, if (e == "imputada") ei else ei_alt, ro,
                                       horizonte = 30, umbral_plano_pct = piso_pct, modelo = l))
  res[[length(res) + 1]] <- x$resumen %>% mutate(red = red, curva = l, edad_inicial = e, piso_pct = piso_pct)
}
write_csv(bind_rows(res), file.path(out, "plausibilidad_insumos.csv"))
cat(red, "insumos LCC listos en", out, "| piso", piso_pct, "% | materiales con piso:", paste(debiles, collapse = ", "), "\n")
