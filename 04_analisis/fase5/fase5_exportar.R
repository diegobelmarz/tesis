# Fase 5 — Insumos del LCC y chequeo final de plausibilidad con evaluar_lambda.R
suppressPackageStartupMessages({library(dplyr); library(readr)})
source(file.path(Sys.getenv("TESIS_ROOT","../.."), "01_prediccion_fallas/evaluar_lambda.R"))
N <- file.path(Sys.getenv("TESIS_ROOT","../.."), "resultados/analisis/fase2c/corridas"); A <- file.path(Sys.getenv("TESIS_ROOT","../.."), "resultados/analisis/fase4/lambda_lcc_acotada"); O <- file.path(Sys.getenv("TESIS_ROOT","../.."), "resultados/analisis/fase5/insumos_lcc")
pl <- list(); chk <- list()
for (r in c("AP", "AS")) {
  d <- file.path(N, paste0(r, "_final"), r); o <- file.path(O, r); dir.create(o, recursive = TRUE, showWarnings = FALSE)
  ci <- read_csv(file.path(d, "cohortes_info.csv"), show_col_types = FALSE)
  ro <- read_csv(file.path(d, "rango_edad_observado.csv"), show_col_types = FALSE)
  lam <- list(base = read_csv(file.path(A, r, "lambda_age_lcc_acotada.csv"), show_col_types = FALSE),
              alto = read_csv(file.path(d, "lambda_age_lcc.csv"), show_col_types = FALSE))
  ei <- list(imputada = read_csv(file.path(d, "edad_inicial.csv"), show_col_types = FALSE),
             nominal = read_csv(file.path(d, "edad_inicial_nominal.csv"), show_col_types = FALSE))
  write_csv(lam$base, file.path(o, "lambda_age.csv")); write_csv(lam$alto, file.path(o, "lambda_age_escenario_alto.csv"))
  write_csv(ei$imputada, file.path(o, "edad_inicial.csv")); write_csv(ei$nominal, file.path(o, "edad_inicial_nominal.csv"))
  write_csv(ci, file.path(o, "cohortes_info.csv")); write_csv(ro, file.path(o, "rango_edad_observado.csv"))
  for (l in names(lam)) for (e in names(ei)) {
    x <- suppressWarnings(evaluar_lambda(lam[[l]], ci, ei[[e]], ro, horizonte = 30, modelo = paste0("λ ", l, " / edad ", e)))
    pl[[length(pl) + 1]] <- x$resumen %>% mutate(red = r, curva = l, edad_inicial = e)
  }
  for (l in names(lam)) {
    g <- lam[[l]] %>% arrange(cohorte_id, edad) %>% group_by(cohorte_id) %>%
      summarise(min_l = min(lambda_per_m), decrece = any(diff(lambda_per_m) < -1e-12), na = any(is.na(lambda_per_m)), n = n(), .groups = "drop")
    chk[[length(chk) + 1]] <- tibble(red = r, curva = l, cohortes = nrow(g), cohortes_en_info = nrow(ci),
      edades_por_cohorte = paste(unique(g$n), collapse = ","), lambda_min_por_km = 1000 * min(g$min_l),
      cohortes_con_lambda_decreciente = sum(g$decrece), valores_faltantes = sum(g$na),
      km_red_edad_imputada = sum(ei$imputada$long_block_m) / 1000, km_red_edad_nominal = sum(ei$nominal$long_block_m) / 1000,
      km_cohortes_info = sum(ci$long_total_m) / 1000)
  }
}
pl <- bind_rows(pl); chk <- bind_rows(chk)
write_csv(pl, file.path(Sys.getenv("TESIS_ROOT","../.."), "resultados/analisis/fase5/T5_1_plausibilidad_insumos_lcc.csv"))
write_csv(chk, file.path(Sys.getenv("TESIS_ROOT","../.."), "resultados/analisis/fase5/T5_2_chequeo_consistencia_insumos.csv"))
print(as.data.frame(chk)); print(as.data.frame(pl %>% select(red, curva, edad_inicial, material_grupo, pasa, pct_km_no_monotona, mult_horizonte_mediana, pct_km_plana_en_extrap)))
