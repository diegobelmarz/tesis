"""
motor.py — Simulación de la red año a año: envejecimiento, fallas esperadas y reposición.

Lo usan todos los pasos del modelo de costos. No se corre solo.

Cómo representé la red
  Estado x[i, a] = metros de la cohorte i (empresa × material × diámetro) que tienen edad a. Trabajo por cohortes y no
  tubo a tubo porque la binomial negativa entrega una tasa por cohorte y edad, y porque la optimización (el LP de
  Jara) también decide por cohorte. Con ~440 cohortes AP y ~420 AS la simulación de 75 años toma segundos.

Cada año t
  fallas_t        = Σ_i Σ_a λ[i, a] · x[i, a]        (valor esperado: la binomial negativa con la longitud como exposición)
  y[i, a]         = metros que se reponen según la regla del escenario
  lo repuesto entra con edad 0 a la cohorte de destino, y el resto envejece un año:
    AP: asbesto cemento y fierro fundido -> HDPE (si la empresa no tiene HDPE de ese diámetro, PVC)
    AS: cemento comprimido, hormigón simple y armado -> PVC (si no, HDPE)
    los demás materiales se reponen por sí mismos (PVC por PVC, HDPE por HDPE)
  Esa regla sale de lo que hoy instalan las empresas (glosas del PR032) y de que el asbesto cemento está prohibido
  desde 2001 (D.S. 656/2000).

Supuestos de esta representación (y qué haría con más tiempo)
  - La red no crece: solo simulo la red vigente al año base. Las extensiones por crecimiento urbano son obras de
    capacidad, no de reposición (criterio del supervisor), y no cambian la decisión de reponer la red existente.
  - El nivel de falla de cada empresa queda fijo en el último año de entrenamiento (no proyecto la tendencia de
    registro 2017-2024, que en parte es de reporte y no de deterioro).
  - Se repone por bloques de cohorte-edad, no por tramo: no sé qué tramo exacto se repone, solo cuánto de cada grupo.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from comun import emp_de, leer_bd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

DESTINO = {"AP": {"Asbesto Cemento": ["HDPE", "PVC"], "Fierro Fundido": ["HDPE", "PVC"]},
           "AS": {"Cemento Comprimido": ["PVC", "HDPE"], "Hormigón Simple": ["PVC", "HDPE"], "Hormigón Armado": ["PVC", "HDPE"]}}
CURVAS = ["base", "alto", "piso0.5", "piso1.4"]   # base = piso 0,87 % y acotada; alto = solo piso; y dos sensibilidades del piso


class Red:
    """Red de una empresa-red lista para simular: λ por cohorte y edad, estado inicial y regla de destino."""

    def __init__(self, red, curva="base"):
        carpeta = C.insumos("base" if curva == "alto" else curva) / red
        ci = pd.read_csv(carpeta / "cohortes_info.csv").sort_values("cohorte_id").reset_index(drop=True)
        lam = pd.read_csv(carpeta / ("lambda_age_escenario_alto.csv" if curva == "alto" else "lambda_age.csv"))
        ed = pd.read_csv(carpeta / "edad_inicial.csv")
        ci["emp"] = ci.empresa.map(emp_de)
        idx = {c: i for i, c in enumerate(ci.cohorte_id)}
        self.A = int(lam.edad.max()) + 1                  # edades 0..max (200 años: nunca se alcanza el borde en 75 años)
        self.L = np.zeros((len(ci), self.A))              # λ: fallas por metro y año
        self.X0 = np.zeros((len(ci), self.A))             # metros por cohorte y edad en el año base
        self.L[lam.cohorte_id.map(idx), lam.edad] = lam.lambda_per_m
        self.X0[ed.cohorte_id.map(idx), ed.edad] = ed.long_block_m
        self.ci, self.red, self.curva = ci, red, curva
        self.emp, self.mat = ci.emp.values, ci.material_grupo.values
        self.lbar = (ci.long_total_m / ci.n_tramos.clip(lower=1)).values

        # Largo de los tramos y θ, para el % de la red con al menos una falla (indicador pedido por el supervisor).
        # P(≥1 falla en un tramo de largo l) = 1 - (1 + λ l / θ)^(-θ) bajo la binomial negativa. Uso 10 cuantiles del
        # largo ponderados por km, porque con el largo medio y Poisson el indicador quedaba en la mitad de lo observado.
        self.lq = np.repeat(self.lbar[:, None], 10, axis=1)
        self.theta = None
        fq, ft = C.RES_MODELO / "largo_tramos_cohorte.csv", C.RES_MODELO / "theta_nb.csv"
        if fq.exists() and ft.exists():
            q = pd.read_csv(fq)
            q = q[(q.red == red) & q.cohorte_id.isin(list(idx))]
            self.lq[q.cohorte_id.map(idx).values] = q[[f"q{i}" for i in range(10)]].values
            self.theta = float(pd.read_csv(ft).set_index("red").theta[red])

        # Cohorte de destino de lo repuesto (misma empresa y diámetro; si no existe, el diámetro más cercano)
        llave = {(r.emp, r.material_grupo, r.diametro_mm): i for i, r in ci.iterrows()}
        dest = np.arange(len(ci))
        for i, r in ci.iterrows():
            opciones = DESTINO[red].get(r.material_grupo, [])
            for m in opciones:
                if (r.emp, m, r.diametro_mm) in llave:
                    dest[i] = llave[(r.emp, m, r.diametro_mm)]
                    break
            else:
                if opciones:
                    c = ci[(ci.emp == r.emp) & (ci.material_grupo == opciones[0])]
                    if len(c):
                        dest[i] = c.index[(c.diametro_mm - r.diametro_mm).abs().argmin()]
        self.dest = dest
        self.L_emp = {e: self.X0[self.emp == e].sum() for e in C.EMPRESAS}   # metros totales por empresa (base de las tasas)


def regla(red, X, esc, D=None):
    """Metros a reponer este año (matriz del tamaño de X) según el escenario.

    riesgo:    meta = tasa × red de la empresa; se repone primero la cohorte-edad con más fallas por metro.
    edad:      misma meta, pero primero lo más antiguo.
    necesidad: todo lo que tiene 75 años o más (la regla de vida útil, sin tope de tasa).
    optimo:    la decisión D de la programación dinámica (reponer o no cada cohorte-edad).
    """
    Y = np.zeros_like(X)
    if esc["regla"] in ("riesgo", "edad") and esc.get("tasa_emp"):
        for e in C.EMPRESAS:
            ix = np.where(red.emp == e)[0]
            meta = esc["tasa_emp"][e] / 100 * red.L_emp[e]
            if meta <= 0:
                continue
            xs = X[ix]
            if esc["regla"] == "riesgo":
                orden = np.argsort(-red.L[ix], axis=None)
            else:
                orden = np.argsort(-np.broadcast_to(np.arange(X.shape[1]), xs.shape), axis=None, kind="stable")
            xv = xs.ravel()[orden]
            acum = np.cumsum(xv)
            tomar = np.clip(meta - (acum - xv), 0, xv)   # se toma hasta completar la meta del año
            Ys = np.zeros(xs.size)
            Ys[orden] = tomar
            Y[ix] = Ys.reshape(xs.shape)
    elif esc["regla"] == "necesidad":
        Y[:, C.VIDA_UTIL:] = X[:, C.VIDA_UTIL:]
    elif esc["regla"] == "optimo":
        Y = X * D
    return Y


def prob_falla(red):
    """Fracción esperada de los metros de cada cohorte-edad que están en tramos con al menos una falla en el año."""
    mu = red.L[:, :, None] * red.lq[:, None, :]
    p = 1 - np.exp(-mu) if red.theta is None else 1 - (1 + mu / red.theta) ** (-red.theta)
    return p.mean(axis=2)


def simular(red, esc, T, D=None):
    """Simula T años. Devuelve por año y empresa × material: km, fallas, km repuestos, edad·km, km con ≥1 falla, km > 75 años."""
    X = red.X0.copy()
    edades = np.arange(red.A)
    pf = prob_falla(red)
    g = pd.DataFrame({"empresa": red.emp, "material": red.mat})
    salida = []
    for t in range(T):
        Y = regla(red, X, esc, D=None if D is None else D[t])
        f = pd.DataFrame({"km": X.sum(1) / 1000, "fallas": (red.L * X).sum(1), "km_rep": Y.sum(1) / 1000,
                          "edad_km": (X * edades).sum(1) / 1000, "km_con_falla": (pf * X).sum(1) / 1000,
                          "km_mayor75": X[:, C.VIDA_UTIL:].sum(1) / 1000})
        f = pd.concat([g, f], axis=1).groupby(["empresa", "material"], as_index=False).sum()
        f["t"] = t + 1
        salida.append(f)
        # Transición: lo no repuesto envejece un año (la última edad acumula); lo repuesto entra con edad 0 al destino
        K = X - Y
        Xn = np.zeros_like(X)
        Xn[:, 1:] = K[:, :-1]
        Xn[:, -1] += K[:, -1]
        np.add.at(Xn[:, 0], red.dest, Y.sum(1))
        X = Xn
    o = pd.concat(salida)
    o["anio"] = C.ANIO_BASE + o.t
    return o


def costo_minimo(red, cF, cR, H=C.H_DP, r=C.R_DESCUENTO, penalidad=True):
    """Política de costo mínimo por programación dinámica, cohorte por cohorte.

    Es la misma formulación de Jara (2025) —minimizar el valor presente de reparar fallas + reponer + penalidad por
    vida remanente— pero sin restricciones de política que acoplen cohortes. Sin esas restricciones el LP se separa
    por cohorte y se resuelve exacto con programación dinámica hacia atrás, que es mucho más rápido que el LP.

      mantener un metro de edad a:  cF·λ(a) + V(a+1)/(1+r)
      reponerlo:                    cF·λ(a) + cR·(1 + ρ(a)) + V_destino(0)/(1+r)
      ρ(a) = máx(0, (75 - a)/75)    penalidad por botar vida útil remanente (como en Jara)

    Detalle clave: la decisión solo depende de k = cF / cR (dividir todo por cR no la cambia). Por eso el modelo se
    puede evaluar con valores de referencia de k sin depender de los costos de cada empresa (observación del profesor).
    H = 150 años de horizonte interno para que no aparezca el "no reponer al final" que da un horizonte corto.

    penalidad=False quita ρ. En rigor la vida remanente que se bota es un costo hundido: el adelanto de la próxima
    reposición ya está en V_destino(0). La mantengo por defecto porque es la regla de Jara, y el paso 03.9 muestra el
    costo de equilibrio sin ella.
    """
    n, A = red.L.shape
    rho = np.maximum(0, (C.VIDA_UTIL - np.arange(A)) / C.VIDA_UTIL) if penalidad else np.zeros(A)
    d = 1 / (1 + r)
    V = np.zeros((n, A))
    Dec = np.zeros((H, n, A), dtype=bool)
    for t in range(H - 1, -1, -1):
        envejecido = np.concatenate([V[:, 1:], V[:, -1:]], axis=1)
        mantener = cF[:, None] * red.L + d * envejecido
        reponer = cF[:, None] * red.L + cR[:, None] * (1 + rho[None, :]) + d * V[red.dest, 0][:, None]
        Dec[t] = reponer < mantener
        V = np.minimum(mantener, reponer)
    return Dec


def escenarios_fijos(red_nombre):
    """Escenarios cuya reposición no depende de los costos (todos menos el costo mínimo)."""
    e = leer_bd("escenarios")
    prom = leer_bd("tasa_reposicion_promedio")
    prom = prom[prom.red == red_nombre].set_index("empresa").pct
    out = []
    for _, r in e.iterrows():
        if r.tipo in ("optimo", "suavizado"):   # el suavizado se arma en 03.1 a partir de la necesidad por edad
            continue
        if r.tipo == "tasa":
            tasa = {k: r.tasa_pct for k in C.EMPRESAS}
        elif r.tipo == "tasa_empresa":
            tasa = prom.to_dict()
        else:
            tasa = None
        out.append({"id": r.id, "regla": "necesidad" if r.tipo == "edad" else r.regla, "tasa_emp": tasa})
    return out
