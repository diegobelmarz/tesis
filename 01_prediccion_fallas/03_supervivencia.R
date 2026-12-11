# Paso 01.3 - Modelos de supervivencia: Weibull de riesgos proporcionales y Random Survival Forest
#
# Uso:  Rscript 03_supervivencia.R <red> <panel> <anios_relleno.csv> <out_dir> [n_rsf]   (n_rsf = 0: solo Weibull)
#
# Weibull PH sobre el tiempo hasta la siguiente falla, con tubos virtuales por número de
# fallas previas (Winkler et al. 2018; Daulat et al. 2024):
#   - estado 0: reloj = edad del tubo; entra al riesgo con su edad al inicio de la ventana
#     (truncamiento por la izquierda) y sale al fallar o al final (censura por la derecha).
#   - estado 1 y 2+: reloj = años desde la falla anterior; la edad entra como covariable.
# El panel es anual: se observa si el tubo falló en el año, no la fecha. Por eso la
# verosimilitud es de censura por intervalo: P(falla en [a, a+1] | vivo en a) = 1 - S(a+1)/S(a),
# con S(a) = exp(-L * exp(x'b) * a^k). Equivale a un binomial con enlace cloglog y
# offset log(L) + log((a+1)^k - a^k). k se estima por verosimilitud perfilada.
# Varias fallas del mismo tubo en un año cuentan como una (el modelo predice P(>= 1 falla)).
#
# Random Survival Forest (ranger): una fila por tubo virtual, tiempo = años en el estado,
# covariables fijas al entrar al estado. ranger no admite truncamiento por la izquierda, así
# que el eje de tiempo es el tiempo desde la entrada y la edad entra como covariable.

suppressPackageStartupMessages({ library(data.table); library(Matrix); library(ranger) })
a <- commandArgs(TRUE)
red <- a[1]; panel_path <- a[2]; relleno_path <- a[3]; out <- a[4]
n_rsf <- if (length(a) >= 5) as.integer(a[5]) else 300000L
dir.create(out, recursive = TRUE, showWarnings = FALSE)
set.seed(20261104)
t0 <- Sys.time()
MAT <- if (red == "AP") c("Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido") else
  c("PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado")
anio_min <- if (red == "AS") 2021L else 2017L   # AS desde 2021 (asignación por código de tramo)
anio_nivel <- NA_integer_   # último año de entrenamiento; se fija al leer el panel (antes era 2024 fijo)
msg <- function(...) cat(format(Sys.time(), "%H:%M:%S"), ..., "\n")

# ------------------------------------------------------------------ datos
cols <- c("empresa", "ID_Tramo", "orden_generacion", "anio", "particion", "n_fallas", "edad",
          "anio_instalacion", "material_grupo", "diametro_mm", "longitud_m", "anio_instalacion_sospechoso")
p <- fread(panel_path, select = cols, encoding = "UTF-8")
p <- p[particion %in% c("entrenamiento", "validacion") & material_grupo %in% MAT & anio >= anio_min]
anio_nivel <- as.integer(max(p$anio[p$particion == "entrenamiento"]))
stopifnot(all(MAT %in% unique(p$material_grupo)))
rel <- fread(relleno_path, encoding = "UTF-8")[, .(empresa, anio_instalacion, relleno = TRUE)]
p <- merge(p, rel, by = c("empresa", "anio_instalacion"), all.x = TRUE)
p[, anio_dudoso := !is.na(relleno) | as.logical(anio_instalacion_sospechoso) |
      (material_grupo == "Asbesto Cemento" & anio_instalacion >= 2001)]
p[, c("relleno", "anio_instalacion_sospechoso") := NULL]
p[, id := .GRP, by = .(empresa, ID_Tramo, orden_generacion)]
llave <- unique(p[, .(id, id_tubo = paste(empresa, ID_Tramo, orden_generacion, sep = "|"))])  # misma llave que la binomial negativa
p[, c("ID_Tramo", "orden_generacion") := NULL]
setorder(p, id, anio)
p[, y := as.integer(n_fallas > 0)]
p[, prev := shift(cumsum(y), fill = 0L), by = id]
p[, ult := shift(nafill(fifelse(y == 1L, anio, NA_integer_), "locf")), by = id]
p[, estado := pmin(prev, 2L)]
p[, reloj := fifelse(estado == 0L, fifelse(anio_dudoso, 0, as.numeric(edad)), as.numeric(anio - ult - 1L))]
p[, `:=`(L_km = longitud_m / 1000, log_diametro = log(diametro_mm),
         edad_cov = fifelse(anio_dudoso, 0, as.numeric(edad)),
         empresa_anio = paste(empresa, anio), dudoso = as.integer(anio_dudoso), estado2 = as.integer(estado == 2L))]
msg(red, "filas", nrow(p), "tubos", uniqueN(p$id), "fallas", sum(p$n_fallas))
fwrite(p[particion == "entrenamiento", .(filas = .N, tramo_anio_con_falla = sum(y), fallas = sum(n_fallas),
                                          pct_fallas_en_anios_multiples = round(100 * sum(n_fallas[n_fallas > 1]) / sum(n_fallas), 1)),
         by = .(estado)][order(estado)], file.path(out, "resumen_estados.csv"))

# ------------------------------------------------------------------ Weibull PH (cloglog con offset)
ajustar_cloglog <- function(X, y, off, beta = NULL, tol = 1e-8, maxit = 40) {
  # Scoring de Fisher con reducción del paso a la mitad si la verosimilitud no mejora
  loglik <- function(eta) { eeta <- exp(pmin(eta, 30)); sum(log(-expm1(-eeta[y == 1]))) - sum(eeta[y == 0]) }
  if (is.null(beta)) beta <- c(log(-log(1 - mean(y))) - mean(off), rep(0, ncol(X) - 1))
  eta <- as.vector(X %*% beta) + off; ll <- loglik(eta)
  if (!is.finite(ll)) { beta <- c(log(-log(1 - mean(y))) - mean(off), rep(0, ncol(X) - 1)); eta <- as.vector(X %*% beta) + off; ll <- loglik(eta) }
  for (it in seq_len(maxit)) {
    eeta <- exp(pmin(eta, 30)); mu <- pmin(pmax(-expm1(-eeta), 1e-12), 1 - 1e-12)
    dmu <- eeta * exp(-eeta); w <- pmax(dmu^2 / (mu * (1 - mu)), 1e-14)
    r <- (y - mu) * dmu / (mu * (1 - mu))
    Xw <- X; Xw@x <- X@x * w[X@i + 1L]
    A <- crossprod(X, Xw); g <- as.vector(crossprod(X, r))
    paso <- as.vector(solve(A + Diagonal(ncol(X), 1e-9), g))
    s <- 1
    repeat {
      b_new <- beta + s * paso; eta_new <- as.vector(X %*% b_new) + off; ll_new <- loglik(eta_new)
      if (is.finite(ll_new) && ll_new >= ll - 1e-10) break
      s <- s / 2; if (s < 1e-6) break
    }
    if (s < 1e-6) break
    conv <- abs(ll_new - ll) < tol * (abs(ll) + 1)
    beta <- b_new; eta <- eta_new; ll <- ll_new
    if (conv) break
  }
  eeta <- exp(pmin(eta, 30)); mu <- pmin(pmax(-expm1(-eeta), 1e-12), 1 - 1e-12)
  dmu <- eeta * exp(-eeta); w <- pmax(dmu^2 / (mu * (1 - mu)), 1e-14)
  Xw <- X; Xw@x <- X@x * w[X@i + 1L]; A <- crossprod(X, Xw)
  list(beta = beta, ll = ll, mu = mu, eta = eta, A = A, iter = it)
}
inc_k <- function(r, k) log((r + 1)^k - r^k)

ajustar_weibull <- function(d, formula, k_fijo = NULL) {
  d <- copy(d); d[, empresa_anio := factor(empresa_anio)]
  d$empresa_anio <- relevel(d$empresa_anio, ref = intersect(paste("AGUAS ANDINAS", anio_nivel), levels(d$empresa_anio))[1] %||% levels(d$empresa_anio)[1])
  X <- sparse.model.matrix(formula, d); y <- d$y; base_off <- log(d$L_km)
  cache <- new.env(); cache$beta <- NULL
  perfil <- function(lk) { f <- ajustar_cloglog(X, y, base_off + inc_k(d$reloj, exp(lk)), cache$beta); cache$beta <- f$beta; -f$ll }
  if (is.null(k_fijo)) { o <- optimize(perfil, c(log(0.2), log(6)), tol = 1e-3); k <- exp(o$minimum) }
  else { k <- k_fijo; o <- list(objective = perfil(log(k))) }
  f <- ajustar_cloglog(X, y, base_off + inc_k(d$reloj, k), cache$beta)
  # EE robustos por tubo (sandwich) para beta, con k fijo
  eeta <- exp(pmin(f$eta, 30)); dmu <- eeta * exp(-eeta)
  r <- (y - f$mu) * dmu / (f$mu * (1 - f$mu))
  Xs <- X; Xs@x <- X@x * r[X@i + 1L]
  U <- fac2sparse(factor(d$id)) %*% Xs; G <- nrow(U)
  V <- tryCatch(solve(f$A), error = function(e) MASS::ginv(as.matrix(f$A)))
  vc <- V %*% (crossprod(U) * G / (G - 1)) %*% V
  # EE de log(k) por segunda derivada numérica del perfil
  h <- 0.02; l0 <- -o$objective
  lp <- -perfil(log(k) + h); lm <- -perfil(log(k) - h)
  se_lk <- if (is.null(k_fijo)) sqrt(1 / max(-(lp - 2 * l0 + lm) / h^2, 1e-12)) else NA_real_
  list(k = k, se_log_k = se_lk, beta = setNames(f$beta, colnames(X)), se = sqrt(pmax(diag(as.matrix(vc)), 0)),
       se_modelo = sqrt(pmax(diag(as.matrix(V)), 0)), ll = f$ll, n = nrow(d), eventos = sum(y),
       niveles = levels(d$empresa_anio), formula = formula, aic = -2 * f$ll + 2 * (ncol(X) + 1))
}
`%||%` <- function(a, b) if (length(a) == 0 || is.na(a)) b else a

pred_weibull <- function(m, d) {
  d <- copy(d); ea <- paste(d$empresa, anio_nivel); ea[!ea %in% m$niveles] <- m$niveles[1]
  d[, empresa_anio := factor(ea, levels = m$niveles)]
  d[, `:=`(dudoso = as.integer(anio_dudoso), estado2 = as.integer(estado == 2L), y = 0L)]
  X <- sparse.model.matrix(m$formula, d)
  b <- m$beta[colnames(X)]; b[is.na(b)] <- 0
  H <- exp(as.vector(X %*% b) + log(d$L_km) + inc_k(d$reloj, m$k))
  list(p = -expm1(-H), H = H)   # H = riesgo acumulado del año (≈ fallas esperadas si la falla se repara y el tubo sigue)
}

f0 <- y ~ log_diametro + empresa_anio + dudoso
f1 <- y ~ log_diametro + empresa_anio + dudoso + edad_cov + estado2
tr <- p[particion == "entrenamiento"]; va <- p[particion == "validacion"]
modelos <- list(); coefs <- list(); formas <- list()
for (mat in MAT) for (g in c("0", "1+")) {
  d <- if (g == "0") tr[material_grupo == mat & estado == 0] else tr[material_grupo == mat & estado >= 1]
  frm <- if (g == "0") f0 else f1
  if (g == "1+" && uniqueN(d$estado) < 2) frm <- update(frm, . ~ . - estado2)
  if (sum(d$dudoso) == 0) frm <- update(frm, . ~ . - dudoso)
  m <- ajustar_weibull(d, frm); m$k_fijado <- FALSE
  # Si k queda en el borde de la búsqueda o sin intervalo finito, la ventana no identifica la forma:
  # se fija k = 1 (riesgo constante en el tiempo desde la falla; la edad sigue como covariable)
  if (m$k < 0.21 || m$k > 5.8 || !is.finite(m$se_log_k) || (!is.na(m$se_log_k) && m$se_log_k > 1)) { m <- ajustar_weibull(d, frm, k_fijo = 1); m$k_fijado <- TRUE }
  modelos[[paste(mat, g)]] <- m
  msg(mat, "estado", g, "filas", m$n, "eventos", m$eventos, "k =", round(m$k, 3))
  formas[[length(formas) + 1]] <- data.table(material_grupo = mat, estado = g, filas = m$n, eventos = m$eventos,
    k = m$k, k_ic95_inf = m$k * exp(-1.96 * m$se_log_k), k_ic95_sup = m$k * exp(1.96 * m$se_log_k), k_fijado = m$k_fijado, aic = m$aic)
  cf <- data.table(material_grupo = mat, estado = g, termino = names(m$beta), estimador = m$beta, error_std = m$se, error_std_modelo = m$se_modelo)
  coefs[[length(coefs) + 1]] <- cf[!grepl("^empresa_anio", termino)]
}
formas <- rbindlist(formas); coefs <- rbindlist(coefs)
fwrite(formas, file.path(out, "weibull_forma.csv")); fwrite(coefs, file.path(out, "weibull_coeficientes.csv"))
nivel_ea <- rbindlist(lapply(names(modelos), function(nm) { m <- modelos[[nm]]; b <- m$beta[grepl("^empresa_anio", names(m$beta))]
  data.table(modelo = nm, empresa_anio = sub("^empresa_anio", "", names(b)), irr_vs_ref = exp(b)) }))
fwrite(nivel_ea, file.path(out, "weibull_nivel_empresa_anio.csv"))

# Predicción 2025 por fila (misma muestra de validación que la NB)
va[, `:=`(pred_weibull_p = NA_real_, pred_weibull_H = NA_real_)]
for (mat in MAT) for (g in c("0", "1+")) {
  idx <- if (g == "0") va[, which(material_grupo == mat & estado == 0)] else va[, which(material_grupo == mat & estado >= 1)]
  if (!length(idx)) next
  pr <- pred_weibull(modelos[[paste(mat, g)]], va[idx]); va[idx, `:=`(pred_weibull_p = pr$p, pred_weibull_H = pr$H)]
}
t_w <- as.numeric(difftime(Sys.time(), t0, units = "mins"))
msg("Weibull listo", round(difftime(Sys.time(), t0, units = "mins"), 1), "min")

# Curvas λ(edad): intensidad de primera falla por km-año, estado 0, nivel Aguas Andinas 2024, diámetro mediano
diam_med <- tr[estado == 0, .(diametro_mm = median(diametro_mm)), by = material_grupo]
curva_w <- rbindlist(lapply(MAT, function(mat) {
  g <- data.table(material_grupo = mat, edad = 0:100, reloj = 0:100, diametro_mm = diam_med[material_grupo == mat, diametro_mm],
                  empresa = "AGUAS ANDINAS", anio_dudoso = FALSE, L_km = 1, estado = 0L, edad_cov = 0:100)
  g[, log_diametro := log(diametro_mm)]
  g[, lambda_km := pred_weibull(modelos[[paste(mat, "0")]], g)$H]
}))
fwrite(curva_w, file.path(out, "weibull_curva_edad.csv"))

# ------------------------------------------------------------------ Random Survival Forest
if (n_rsf > 0) {
ep <- tr[, .(material_grupo = material_grupo[1], empresa = empresa[1], diametro_mm = diametro_mm[1],
             longitud_m = longitud_m[1], anio_dudoso = anio_dudoso[1], edad_entrada = edad[1],
             tiempo = .N, status = y[.N]), by = .(id, estado)]
ep[, estado := factor(estado)]
msg("RSF episodios", nrow(ep), "eventos", sum(ep$status))
# Submuestra estratificada proporcional por empresa x material x estado (misma fracción en todos los estratos)
frac <- min(1, n_rsf / nrow(ep))
sub <- ep[, .SD[sample(.N, max(1L, round(.N * frac)))], by = .(empresa, material_grupo, estado)]
fwrite(data.table(episodios = nrow(ep), submuestra = nrow(sub), fraccion = frac, eventos_sub = sum(sub$status)), file.path(out, "rsf_submuestra.csv"))
xs <- c("material_grupo", "empresa", "diametro_mm", "longitud_m", "anio_dudoso", "edad_entrada", "estado")
sub[, `:=`(material_grupo = factor(material_grupo, MAT), empresa = factor(empresa))]
t1 <- Sys.time()
rsf <- ranger(dependent.variable.name = "tiempo", status.variable.name = "status",
              data = as.data.frame(sub[, c("tiempo", "status", xs), with = FALSE]),
              num.trees = 300, min.node.size = 50, mtry = 3, splitrule = "logrank",
              importance = "none", num.threads = 2, seed = 1)
t_rsf <- as.numeric(difftime(Sys.time(), t1, units = "mins"))
msg("RSF listo", round(t_rsf, 1), "min; C-index OOB =", round(1 - rsf$prediction.error, 3))
# Importancia por permutación en un bosque auxiliar más chico (la importancia corregida altera el
# bosque que se usa para predecir, y la permutación sobre el bosque completo cuesta horas)
aux <- sub[sample(.N, min(.N, 30000L))]
rsf_imp <- ranger(dependent.variable.name = "tiempo", status.variable.name = "status",
                  data = as.data.frame(aux[, c("tiempo", "status", xs), with = FALSE]),
                  num.trees = 100, min.node.size = 50, mtry = 3, importance = "permutation", num.threads = 2, seed = 2)
fwrite(data.table(variable = names(rsf_imp$variable.importance), importancia = rsf_imp$variable.importance)[order(-importancia)],
       file.path(out, "rsf_importancia.csv"))

# Probabilidad de falla en 2025: tubo en estado s con d años ya cumplidos en el estado -> 1 - S(d+1)/S(d)
tiempos <- rsf$unique.death.times
S_en <- function(Smat, t) { j <- findInterval(t, tiempos); out <- rep(1, length(t)); ok <- j > 0
  out[ok] <- Smat[cbind(which(ok), j[ok])]; out }
va_ep <- va[, .(id, estado = factor(estado, levels = levels(ep$estado)), material_grupo = factor(material_grupo, MAT),
                empresa = factor(empresa, levels(sub$empresa)), diametro_mm, longitud_m, anio_dudoso, anio)]
# años cumplidos en el estado: desde la entrada a la ventana (estado 0) o desde la falla anterior
va_ep[, d := fifelse(estado == "0", anio - anio_min, anio - va$ult - 1L)]
# edad al entrar al estado
va_ep[, edad_entrada := fifelse(estado == "0", va$edad - (anio - anio_min), va$edad - d)]
tmax <- max(tiempos)
va_ep[, d_ef := pmin(d, tmax - 1)]   # fuera del seguimiento observado se usa el último intervalo disponible
pr <- predict(rsf, data = as.data.frame(va_ep[, xs, with = FALSE]), num.threads = 2)$survival
va[, pred_rsf_p := pmin(pmax(1 - S_en(pr, va_ep$d_ef + 1) / pmax(S_en(pr, va_ep$d_ef), 1e-12), 0), 1)]
va[, rsf_extrapola := va_ep$d >= tmax]

# Curva λ(edad) del RSF: probabilidad de falla en el primer año del estado 0 por km, según la edad al entrar
curva_r <- rbindlist(lapply(MAT, function(mat) {
  g <- data.table(material_grupo = factor(mat, MAT), empresa = factor("AGUAS ANDINAS", levels(sub$empresa)),
                  diametro_mm = diam_med[material_grupo == mat, diametro_mm], longitud_m = median(sub$longitud_m),
                  anio_dudoso = FALSE, edad_entrada = 0:100, estado = factor("0", levels(ep$estado)))
  s <- predict(rsf, data = as.data.frame(g), num.threads = 2)$survival
  data.table(material_grupo = mat, edad = 0:100, lambda_km = -log(pmax(S_en(s, rep(1, nrow(g))), 1e-12)) / (g$longitud_m / 1000))
}))
fwrite(curva_r, file.path(out, "rsf_curva_edad.csv"))

} else {  # sin RSF (n_rsf = 0): solo Weibull
  va[, `:=`(pred_rsf_p = NA_real_, rsf_extrapola = NA)]; t_rsf <- NA_real_; rsf <- list(prediction.error = NA_real_)
}

va <- merge(va, llave, by = "id", sort = FALSE)
fwrite(va[, .(id, id_tubo, empresa, material_grupo, diametro_mm, longitud_m, edad, anio_dudoso, estado, n_fallas, y,
              pred_weibull_p, pred_weibull_H, pred_rsf_p, rsf_extrapola)], file.path(out, "predicciones_2025.csv.gz"))
fwrite(data.table(modelo = c("Weibull PH", "RSF"), minutos = c(round(t_w, 1), round(t_rsf, 1)),
                  c_index_oob = c(NA, 1 - rsf$prediction.error)), file.path(out, "costo_ajuste.csv"))
saveRDS(list(modelos = modelos), file.path(out, "weibull.rds"))
msg("FIN", round(difftime(Sys.time(), t0, units = "mins"), 1), "min")
