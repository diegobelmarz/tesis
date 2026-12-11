# evaluar_lambda.R
# -----------------------------------------------------------------------------
# Criterio de plausibilidad de la curva λ(edad) para el LCC.
#
# Sirve para cualquier modelo (binomial negativa, XGBoost, EBM, LEYP...) siempre
# que entregue λ en el formato común:
#
#   lambda_age   : cohorte_id, edad, lambda_per_m   (fallas esperadas por metro-año)
#   cohortes_info: cohorte_id, empresa, material_grupo, long_total_m
#   edad_inicial : cohorte_id, edad, long_block_m   (red en el año base)
#   rango_obs    : material_grupo, edad_max_obs     (edad máxima vista en entrenamiento)
#
# La idea: un modelo puede ganar en devianza o captura en 2025 y aun así romper
# el LCC, si su λ baja con la edad, es negativo o se queda plano en edades que
# no se observaron (lo típico de los árboles, que extrapolan constante).
# Por eso se evalúa la curva sobre la trayectoria que la red real recorre en el
# horizonte del LCC: cada bloque de km envejece desde su edad actual e0 hasta e0 + H.
# -----------------------------------------------------------------------------

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
})

# umbral_plano_pct: crecimiento anual mínimo de λ en edades no observadas para no
# considerarla plana. Por defecto 0,87%/año: supuesto del autor, calibrado por analogía con
# Snider (2021) para una cohorte de tuberías sin rehabilitación (hierro dúctil,
# Ciudad A: 0,15 → 0,20 fallas/km/año entre 1986 y 2019).
evaluar_lambda <- function(lambda_age, cohortes_info, edad_inicial, rango_obs,
                           horizonte = 30, umbral_plano_pct = 0.87, modelo = "modelo") {

  max_edad <- max(lambda_age$edad)
  e0_max <- max(edad_inicial$edad[edad_inicial$long_block_m > 0])
  if (e0_max + horizonte > max_edad) {
    warning(sprintf("La grilla de λ llega a edad %d, pero hay red con edad %d + %d años de horizonte. ",
                    max_edad, e0_max, horizonte),
            "Esos bloques quedan con λ constante al final de la grilla y se marcan como planos. Ampliar max_edad.")
  }
  info <- cohortes_info %>% dplyr::select(cohorte_id, material_grupo)
  lam <- lambda_age %>% dplyr::select(cohorte_id, edad, lambda_per_m)

  bloques <- edad_inicial %>%
    filter(long_block_m > 0) %>%
    rename(e0 = edad) %>%
    left_join(info, by = "cohorte_id") %>%
    left_join(rango_obs %>% dplyr::select(material_grupo, edad_max_obs), by = "material_grupo")

  # Trayectoria de cada bloque: edades e0, e0 + 1, ..., e0 + H (tope en max_edad).
  tray <- bloques %>%
    crossing(t = 0:horizonte) %>%
    mutate(edad = pmin(e0 + t, max_edad)) %>%
    left_join(lam, by = c("cohorte_id", "edad")) %>%
    arrange(cohorte_id, e0, t)

  por_bloque <- tray %>%
    group_by(cohorte_id, e0, material_grupo, long_block_m, edad_max_obs) %>%
    summarise(
      lambda_ok = all(is.finite(lambda_per_m) & lambda_per_m > 0),
      monotona = all(diff(lambda_per_m) >= -1e-12 * pmax(1, abs(head(lambda_per_m, -1)))),
      mult_horizonte = last(lambda_per_m) / first(lambda_per_m),
      anios_extrap = sum(edad > edad_max_obs),
      lambda_ini_extrap = if (any(edad > edad_max_obs)) lambda_per_m[which(edad > edad_max_obs)[1]] else NA_real_,
      lambda_fin = last(lambda_per_m),
      .groups = "drop"
    ) %>%
    mutate(
      crec_anual_extrap_pct = ifelse(anios_extrap > 1,
                                     100 * ((lambda_fin / lambda_ini_extrap)^(1 / (anios_extrap - 1)) - 1),
                                     NA_real_),
      plana_extrap = !is.na(crec_anual_extrap_pct) & crec_anual_extrap_pct < umbral_plano_pct - 1e-6
    )

  resumir <- function(df) {
    km <- df$long_block_m
    con_extrap <- df$anios_extrap > 1
    tibble(
      km_red = sum(km) / 1000,
      pct_km_lambda_no_positiva = 100 * sum(km[!df$lambda_ok]) / sum(km),
      pct_km_no_monotona = 100 * sum(km[!df$monotona]) / sum(km),
      mult_horizonte_mediana = mediana_ponderada(df$mult_horizonte, km),
      mult_horizonte_p10 = cuantil_ponderado(df$mult_horizonte, km, 0.10),
      mult_horizonte_p90 = cuantil_ponderado(df$mult_horizonte, km, 0.90),
      pct_km_anio_extrapolados = 100 * sum(km * df$anios_extrap) / sum(km * (horizonte + 1)),
      crec_anual_extrap_pct = if (any(con_extrap)) weighted.mean(df$crec_anual_extrap_pct[con_extrap], km[con_extrap]) else NA_real_,
      pct_km_plana_en_extrap = if (any(con_extrap)) 100 * sum(km[con_extrap & df$plana_extrap]) / sum(km[con_extrap]) else NA_real_
    )
  }

  resumen <- bind_rows(
    por_bloque %>% group_by(material_grupo) %>% group_modify(~ resumir(.x)) %>% ungroup(),
    resumir(por_bloque) %>% mutate(material_grupo = "TOTAL")
  ) %>%
    mutate(
      pasa = pct_km_lambda_no_positiva == 0 & pct_km_no_monotona == 0 &
             (is.na(pct_km_plana_en_extrap) | pct_km_plana_en_extrap == 0),
      modelo = modelo, horizonte = horizonte, umbral_plano_pct = umbral_plano_pct,
      .before = 1
    )

  # Fallas esperadas por año si la red no se repone: Σ km · λ(e0 + t).
  proyeccion <- tray %>%
    group_by(t) %>%
    summarise(fallas_esperadas = sum(long_block_m * lambda_per_m), .groups = "drop") %>%
    mutate(modelo = modelo, indice_vs_t0 = fallas_esperadas / first(fallas_esperadas), .before = 1)

  list(resumen = resumen, proyeccion = proyeccion, por_bloque = por_bloque)
}

cuantil_ponderado <- function(x, w, p) {
  ok <- is.finite(x) & w > 0
  x <- x[ok]; w <- w[ok]
  if (!length(x)) return(NA_real_)
  o <- order(x); x <- x[o]; w <- cumsum(w[o]) / sum(w)
  x[which(w >= p)[1]]
}
mediana_ponderada <- function(x, w) cuantil_ponderado(x, w, 0.5)
