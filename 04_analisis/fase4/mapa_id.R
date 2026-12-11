# Reconstruye la llave de los tubos de 03_supervivencia.R (id = .GRP tras los mismos filtros)
suppressMessages(library(data.table))
a <- commandArgs(TRUE); red <- a[1]; panel_path <- a[2]; out <- a[3]
MAT <- if (red == "AP") c("Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido") else
  c("PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado")
anio_min <- if (red == "AS") 2021L else 2017L
cols <- c("empresa", "ID_Tramo", "orden_generacion", "anio", "particion", "n_fallas", "edad",
          "anio_instalacion", "material_grupo", "diametro_mm", "longitud_m", "anio_instalacion_sospechoso")
p <- fread(panel_path, select = cols, encoding = "UTF-8")
p <- p[particion %in% c("entrenamiento", "validacion") & material_grupo %in% MAT & anio >= anio_min]
rel <- fread(file.path(file.path(Sys.getenv("TESIS_ROOT","../.."), "resultados/analisis/fase2c/corridas"), paste0(red, "_final"), red, "anios_instalacion_relleno.csv"), encoding = "UTF-8")[, .(empresa, anio_instalacion, relleno = TRUE)]
p <- merge(p, rel, by = c("empresa", "anio_instalacion"), all.x = TRUE)
p[, id := .GRP, by = .(empresa, ID_Tramo, orden_generacion)]
fwrite(unique(p[particion == "validacion", .(id, empresa, ID_Tramo, orden_generacion, n_fallas_chk = n_fallas)]), out)
