"""Excel del modelo de valoración de AGENT-000002 · Fase 2 (ruta exportar_excel).

Cuatro hojas, con fórmulas vivas que reproducen lo que ya calcularon el sistema y los agentes hasta la valoración:
  0. Guía: para quien abre el archivo sin contexto. Qué es, cifras clave (enlazadas a las otras hojas), cómo leer
     cada hoja, colores, glosario y la lista de controles con su estado.
  1. Supuestos: todo lo que mueve el modelo, con quién lo decide y de qué JSON sale. Las celdas de entrada van en azul.
  2. Valoración: el as-is, el puente del EBITDA (base + cada palanca con su fórmula en celdas = EBITDA del año N),
     las trayectorias de las sendas y el valor (corredor, puente a patrimonio, múltiplos y múltiplo máximo).
  3. Retornos: flujo libre año a año por senda y caso, entrada, salida, MOIC y TIR (MOIC^(1/n) − 1, como la Function).
Cada resultado clave trae al lado el valor de la Function y la diferencia. El Excel no decide nada nuevo.
Plan: PLAN_EXCEL_2026-12-02.md.
"""
import ast
import base64
import io
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

from kpi_engine import Cifras, ErrorFormula, como_objeto, compilar
from comunes import dic as _dict, evaluar_expresion, lista as _lista, num as _num, parametros as _parametros

VERSION_EXCEL = "1.1"
HOJA_G, HOJA_S, HOJA_V, HOJA_R = "Guía", "Supuestos", "Valoración", "Retornos"
SENDA_TXT = {"A": "continuidad, sin palancas", "B": "con las palancas de la tesis"}
# Diferencia admitida entre la fórmula del Excel y el cálculo del sistema, según el formato de la cifra.
TOLERANCIA = {"pct": 1e-5, "mult": 0.01, "miles": 0.1}
CASOS = ("bajo", "medio", "alto")
ESCENARIOS = ("piso", "medio", "techo")

AZUL, GRIS, OSCURO, DORADO = "1F4E9E", "7F7F7F", "0F2035", "B88E3E"
F_MILES, F_PCT, F_MULT, F_NUM = '#,##0.0', '0.0%', '0.00"x"', '#,##0.00'
QUIEN = {"emis": "Dato EMIS", "agente": "Supuesto del agente", "config": "Configuración Atomo",
         "function": "Cálculo del sistema", "plan": "Decisión del plan"}


def _moneda(valor):
    """'cop_miles' -> 'COP'."""
    return str(valor or "").replace("_miles", "").upper() or "moneda local"


def _ref(hoja, celda):
    return f"'{hoja}'!{celda}" if " " in hoja or not hoja.isascii() else f"{hoja}!{celda}"


def _abs(col, fila):
    return f"${get_column_letter(col)}${fila}"


class _Hoja:
    """Una hoja que se escribe de arriba abajo, con estilos de casa."""

    def __init__(self, ws, anchos):
        self.ws, self.fila = ws, 1
        for i, w in enumerate(anchos, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w

    def titulo(self, texto, sub=None):
        c = self.ws.cell(self.fila, 1, texto)
        c.font = Font(bold=True, size=14, color=OSCURO)
        self.fila += 1
        if sub:
            self.ws.cell(self.fila, 1, sub).font = Font(italic=True, size=9, color=GRIS)
            self.fila += 1
        self.fila += 1

    def seccion(self, texto, nota=None):
        self.fila += 1
        c = self.ws.cell(self.fila, 1, texto)
        c.font = Font(bold=True, size=11, color=DORADO)
        self.fila += 1
        if nota:
            n = self.ws.cell(self.fila, 1, nota)
            n.font = Font(italic=True, size=9, color=GRIS)
            n.alignment = Alignment(wrap_text=False)
            self.fila += 1

    def encabezado(self, columnas):
        for i, t in enumerate(columnas, start=1):
            c = self.ws.cell(self.fila, i, t)
            c.font = Font(bold=True, color="FFFFFF", size=9)
            c.fill = PatternFill("solid", fgColor=OSCURO)
            c.alignment = Alignment(horizontal="center" if i > 1 else "left", wrap_text=True)
        self.fila += 1

    def celda(self, col, valor, formato=None, color=None, negrita=False):
        c = self.ws.cell(self.fila, col, valor)
        if formato:
            c.number_format = formato
        if color or negrita:
            c.font = Font(color=color, bold=negrita, size=10)
        return _abs(col, self.fila)

    def siguiente(self):
        self.fila += 1

    def texto(self, texto, negrita=False):
        """Una línea de explicación en la primera columna."""
        self.ws.cell(self.fila, 1, texto).font = Font(size=10, bold=negrita)
        self.fila += 1

    def definicion(self, termino, texto, color=None):
        """Un término en negrita y su explicación al lado."""
        self.ws.cell(self.fila, 1, termino).font = Font(size=10, bold=True, color=color)
        self.ws.cell(self.fila, 2, texto).font = Font(size=10)
        self.fila += 1


class _Modelo:
    def __init__(self, payload):
        self.p = payload
        self.val = _dict(como_objeto(payload.get("valoracion")))
        self.calc = _dict(self.val.get("calculo"))
        self.sel = _dict(self.val.get("seleccion"))
        self.ev = _dict(como_objeto(payload.get("evaluacion_tesis")))
        self.tesis = _dict(self.ev.get("tesis"))
        self.base = _dict(_dict(como_objeto(payload.get("base_tesis"))).get("base"))
        self.cifras_raw = _dict(como_objeto(payload.get("cifras")))
        if isinstance(self.cifras_raw.get("cifras_compactas"), dict):
            self.cifras_raw = self.cifras_raw["cifras_compactas"]
        self.cifras = Cifras(self.cifras_raw)
        self.refs = {}          # nombre -> referencia absoluta 'Hoja'!$C$5
        self.controles = []     # (descripción, ref de la diferencia)
        self.fijas = []         # palancas cuyo delta quedó fijo (E5)
        self.wb = Workbook()

    # ------------------------------------------------------------------ utilidades
    def _r(self, nombre):
        return self.refs[nombre]

    def _control(self, h, col, formula_excel, valor_function, formato, descripcion):
        """Escribe el valor de la Function y la diferencia al lado de una fórmula."""
        h.celda(col, valor_function, formato, GRIS)
        dif = h.celda(col + 1, f"={formula_excel}-{_abs(col, h.fila)}" if valor_function is not None else None,
                      formato, GRIS)
        if valor_function is not None:
            tol = TOLERANCIA["pct" if formato == F_PCT else "mult" if formato == F_MULT else "miles"]
            self.controles.append((descripcion, _ref(h.ws.title, dif), tol))

    # ------------------------------------------------------------------ hoja 1
    def supuestos(self):
        ws = self.wb.active
        ws.title = HOJA_S
        h = _Hoja(ws, [46, 16, 16, 24, 52, 60])
        deal = _dict(self.p.get("deal"))
        traza = _dict(self.p.get("traza"))
        marco = _dict(self.calc.get("marco"))
        pr = _dict(self.calc.get("parametros_retorno"))
        anio = self.base.get("anio_base") or marco.get("anio_base")
        h.titulo(f"{deal.get('nombre') or 'Empresa'} · supuestos del modelo de valoración",
                 f"Corrida {traza.get('corrida') or 's/d'} · {traza.get('fecha') or ''} · Excel {VERSION_EXCEL}. "
                 "Las celdas en azul son las entradas: si cambias una, se mueven las hojas Valoración y Retornos.")
        col = ["Concepto", "Valor", "Unidad", "Quién lo decide", "Origen técnico (trazabilidad)", "Nota"]

        def fila(nombre, concepto, valor, unidad, quien, fuente, nota="", formato=None, entrada=True):
            h.celda(1, concepto)
            ref = h.celda(2, valor, formato, AZUL if entrada else None)
            h.celda(3, unidad)
            h.celda(4, QUIEN.get(quien, quien))
            h.celda(5, fuente)
            h.celda(6, nota)
            if nombre:
                self.refs[nombre] = _ref(HOJA_S, ref)
            h.siguiente()

        h.seccion("Deal y marco")
        h.encabezado(col)
        fila(None, "Empresa", deal.get("nombre"), "", "emis", "deal")
        fila(None, "NIT", deal.get("nit"), "", "emis", "deal")
        fila(None, "País", deal.get("pais"), "", "emis", "deal")
        fila(None, "Moneda de valoración", _moneda(marco.get("moneda_valoracion")), marco.get("unidades") or "miles", "function",
             "valoracion.calculo.marco.moneda_valoracion")
        fila("anio_base", "Año base", anio, "año", "plan", "base_tesis.base.anio_base", entrada=False)
        for t in _lista(marco.get("tasas_emis_por_anio")):
            if isinstance(t, dict):
                fila(f"tasa_prom_{t.get('anio')}", f"Tasa promedio {t.get('anio')} (resultados y flujo)",
                     t.get("promedio_resultados_y_flujo"), "moneda por USD", "emis",
                     "valoracion.calculo.marco.tasas_emis_por_anio", formato=F_NUM)
                fila(f"tasa_cierre_{t.get('anio')}", f"Tasa de cierre {t.get('anio')} (balance)",
                     t.get("cierre_balance"), "moneda por USD", "emis",
                     "valoracion.calculo.marco.tasas_emis_por_anio", formato=F_NUM)
        tf = _dict(marco.get("tasa_conversion_final"))
        fila("tasa_final", "Tasa de conversión final a USD", tf.get("valor"), "moneda por USD", "agente",
             "valoracion.calculo.marco.tasa_conversion_final", tf.get("origen") or "", F_NUM)

        h.seccion("Base de la valoración")
        h.encabezado(col)
        ma = _dict(_dict(self.p.get("plan_decisiones")).get("metrica_ancla"))
        fila(None, "Métrica ancla", self.base.get("metrica_ancla"), "", "plan", "plan_maestro.decisiones.metrica_ancla",
             ma.get("justificacion") or "", entrada=False)
        for alt in _lista(ma.get("alternativas_descartadas")):
            if isinstance(alt, dict):
                fila(None, f"Descartada: {alt.get('metrica')}", "", "", "plan",
                     "plan_maestro.decisiones.metrica_ancla.alternativas_descartadas", alt.get("por_que_no") or "")
        fila("ancla_usd", f"{self.base.get('metrica_ancla')} {anio}", _dict(self.calc.get("ancla")).get("valor_usd"),
             "miles USD", "emis", "valoracion.calculo.ancla.valor_usd", "", F_MILES)
        fila("ventas_usd", f"Ventas {anio}", self.base.get("ventas"), "miles USD", "emis", "base_tesis.base.ventas",
             "", F_MILES)
        anc = _dict(self.calc.get("ancla"))
        fila("a0", f"{self.base.get('metrica_ancla')} {anio} en moneda de valoración",
             _dict(anc.get("valor")).get("moneda_valoracion"), f"miles {_moneda(marco.get('moneda_valoracion'))}",
             "function", "valoracion.calculo.ancla.valor.moneda_valoracion", "Reexpresado con la tasa promedio del año",
             F_MILES)
        fila("v0", f"Ventas {anio} en moneda de valoración", _dict(anc.get("ventas")).get("moneda_valoracion"),
             f"miles {_moneda(marco.get('moneda_valoracion'))}", "function",
             "valoracion.calculo.ancla.ventas.moneda_valoracion", "", F_MILES)

        h.seccion("Horizonte, retorno mínimo y flujo")
        h.encabezado(col)
        fila("n", "Horizonte", pr.get("horizonte_anios"), "años", "agente", "parametros_retorno.horizonte_anios")
        rm = _dict(pr.get("retorno_minimo"))
        fila("rm", "Retorno mínimo", rm.get("valor"), rm.get("moneda") or "", "config",
             "parametros_retorno.retorno_minimo", "", F_PCT)
        inf = _dict(marco.get("inflacion_largo_plazo"))
        fila("inf_pais", "Inflación de largo plazo del país", inf.get("pais"), "anual", "agente",
             "investigacion.mercado_para_valoracion.inflacion_lp", "", F_PCT)
        fila("inf_usa", "Inflación de largo plazo de EE. UU.", inf.get("usa"), "anual", "agente",
             "investigacion.mercado_para_valoracion.inflacion_lp", "", F_PCT)
        nominal = marco.get("tratamiento_sendas") == "nominal_moneda_valoracion"
        fila("inf_sendas", "Inflación que se aplica a las sendas", inf.get("pais") if nominal else 0, "anual", "config",
             "valoracion.calculo.marco.tratamiento_sendas",
             "Las sendas llegan en USD constantes y se llevan a moneda local nominal" if nominal else
             "Las sendas se usan tal como llegan", F_PCT)
        rml = _dict(pr.get("retorno_minimo_en_moneda_valoracion"))
        en_usd = str(rm.get("moneda") or "").lower().startswith("usd") and "EE. UU." in str(rml.get("como") or "")
        h.celda(1, "Retorno mínimo en moneda de valoración")
        formula = (f"=(1+{self._r('rm')})*(1+{self._r('inf_pais')})/(1+{self._r('inf_usa')})-1" if en_usd
                   else f"={self._r('rm')}")
        ref = h.celda(2, formula, F_PCT)
        self.refs["rm_local"] = _ref(HOJA_S, ref)
        h.celda(3, "anual")
        h.celda(4, QUIEN["function"])
        h.celda(5, "parametros_retorno.retorno_minimo_en_moneda_valoracion")
        h.celda(6, rml.get("como") or "")
        h.siguiente()
        imp = _dict(pr.get("tasa_impositiva_estatutaria"))
        fila("tasa_imp", "Tasa impositiva estatutaria", imp.get("valor"), "", "config",
             "config/valoracion.json", imp.get("fuente") or "", F_PCT)
        razones = _dict(pr.get("razones_historicas"))
        for clave, texto in (("capex_sobre_ventas", "Capex sobre ventas"),
                             ("capital_trabajo_sobre_ventas", "Capital de trabajo sobre ventas"),
                             ("depreciacion_sobre_ventas", "Depreciación sobre ventas")):
            r = _dict(razones.get(clave))
            nota = f"Años usados {r.get('anios_usados')}; excluidos {r.get('anios_excluidos')}"
            fila(clave, texto, r.get("valor"), "de las ventas", "function",
                 f"parametros_retorno.razones_historicas.{clave}", nota, F_PCT)

        h.seccion("Corredor de múltiplos", "Múltiplos sobre la métrica ancla. El medio lo ubica el agente; piso y techo "
                                           "son los percentiles 25 y 75 de la muestra de referencia.")
        h.encabezado(col)
        corr = _dict(self.calc.get("corredor"))
        for e in ESCENARIOS:
            fila(f"mult_{e}", f"Múltiplo {e}", corr.get(e), "x", "function" if e != "medio" else "agente",
                 "valoracion.calculo.corredor", corr.get("como_se_ubico_el_medio") if e == "medio" else "", F_MULT)

        h.seccion("Puente a patrimonio", "Cada línea se suma al valor de empresa para llegar al patrimonio.")
        h.encabezado(col)
        nombres = []
        for i, ln in enumerate(_lista(_dict(self.calc.get("puente_a_patrimonio")).get("lineas"))):
            if not isinstance(ln, dict) or not ln.get("determinable"):
                continue
            nombre = f"puente_{i}"
            nombres.append(nombre)
            fila(nombre, f"{ln.get('etiqueta') or ln.get('concepto_emis')} {ln.get('anio') or ''}",
                 ln.get("efecto_en_patrimonio"), f"miles {_moneda(marco.get('moneda_valoracion'))}", "emis",
                 "valoracion.calculo.puente_a_patrimonio.lineas", f"signo {ln.get('signo') or ''}", F_MILES)
        self.puente_nombres = nombres

        h.seccion("Palancas: parámetros y cifras que usan",
                  "Cada palanca se calcula en la hoja Valoración con su fórmula, usando estas celdas. Cifras en "
                  "miles de USD del año base.")
        h.encabezado(col)
        self._palancas_supuestos(fila)

        h.seccion("Comparables")
        h.encabezado(["Comparable", "Múltiplo original", "Base", "Muestra", "Traducido y regla", "Incluido / motivo"])
        for t in _lista(_dict(self.calc.get("comparables")).get("multiplos_traducidos")):
            if not isinstance(t, dict):
                continue
            h.celda(1, t.get("nombre") or t.get("id"))
            h.celda(2, t.get("multiplo_original"), F_MULT)
            h.celda(3, t.get("base_origen"))
            h.celda(4, t.get("muestra"))
            h.celda(5, f"{t.get('multiplo_traducido')} ({t.get('regla') or 'sin traducir'})")
            h.celda(6, "incluido" if t.get("incluido") else "excluido")
            h.siguiente()

        h.seccion("Sendas de la tesis",
                  "Trayectoria de la métrica ancla y de las ventas por año, en miles de USD constantes del año base. "
                  "La senda A es la continuidad sin palancas; la B suma las palancas. La valoración las usa como índices "
                  "sobre el año base.")
        self._sendas_supuestos(h)

    def _palancas_supuestos(self, fila):
        """Parámetros de cada palanca y los valores de las cifras que usa su fórmula, ya en la forma que la
        evaluación de la tesis usó (macros expandidas, saldos llevados a tasa promedio si la fórmula los mezcla)."""
        cfg = self.p.get("_cfg")
        macros = cfg.formulas.get("macros") if cfg else {}
        ancla_expr = self.base.get("concepto_emis")
        anio_base = self.base.get("anio_base")
        self.palancas = []
        for pal in _lista(self.tesis.get("palancas")):
            if not isinstance(pal, dict):
                continue
            pid = str(pal.get("id"))
            q = _dict(pal.get("cuantificacion"))
            params = _parametros(q.get("parametros"))
            anio = int(_num(q.get("anio_base")) or anio_base)
            if anio not in self.cifras.anios:
                anio = anio_base
            info = {"id": pid, "nombre": pal.get("nombre"), "delta_function": q.get("delta"), "madurez": pal.get("madurez"),
                    "formula_texto": q.get("formula_calculo"), "excel": None}
            try:
                _, candidata, _, _ = evaluar_expresion(q.get("formula_calculo"), params, self.cifras, macros,
                                                       ancla_expr, anio)
                arbol, variables = compilar(candidata)
                secciones = {self.cifras.secciones.get(c) for c, _, _ in variables.values()
                             if not c.startswith("p__") and c in self.cifras.series}
                ajustar = "balance" in secciones and bool(secciones & {"resultados", "flujo"})
                refs_var = {}
                for var, (clave, rezago, opcional) in variables.items():
                    if clave.startswith("p__"):
                        nombre = f"{pid}_p_{clave[3:]}"
                        if nombre not in self.refs:
                            qp = next((x for x in _lista(q.get("parametros")) if isinstance(x, dict)
                                       and str(x.get("nombre")).strip().lower() == clave[3:]), {})
                            fila(nombre, f"{pid} · [{clave[3:]}]", params.get(clave[3:]), "", "agente",
                                 f"tesis.palancas[{pid}].cuantificacion.parametros", qp.get("de_donde_sale") or "")
                        refs_var[var] = self.refs[nombre]
                        continue
                    a = anio - rezago
                    serie = self.cifras.series.get(clave)
                    v = 0.0 if serie is None and opcional else (serie or {}).get(a)
                    nota = ""
                    if ajustar and self.cifras.secciones.get(clave) == "balance" and v is not None:
                        t = self.cifras.tasas.get(a) or {}
                        if t.get("balance") and t.get("resultados"):
                            v = v * t["balance"] / t["resultados"]
                            nota = "Saldo de balance llevado a la tasa promedio del año (la fórmula mezcla balance y resultados)"
                    nombre = f"{pid}_c_{clave}_{a}"
                    if nombre not in self.refs:
                        fila(nombre, f"{pid} · {{{clave}}} {a}", v, "miles USD", "emis",
                             f"cifras_emis.cifras.estados.{clave}", nota, F_MILES)
                    refs_var[var] = self.refs[nombre]
                info["excel"] = _a_excel(arbol.body, refs_var)
            except (ErrorFormula, KeyError, SyntaxError, TypeError, ValueError) as e:
                info["error"] = str(e)
                self.fijas.append(pid)
            self.palancas.append(info)

    def _sendas_supuestos(self, h):
        tesis_sendas = {}
        for s in _lista(self.tesis.get("sendas")):
            if not isinstance(s, dict):
                continue
            k = str(s.get("senda") or "").strip().lower()
            nombre = "A" if k.startswith("a") else "B" if k.startswith("b") else None
            if nombre:
                tesis_sendas[nombre] = s
        n = int(_num(_dict(self.calc.get("parametros_retorno")).get("horizonte_anios")) or 0)
        anio_base = int(self.base.get("anio_base"))
        self.anios = [anio_base + k for k in range(1, n + 1)]
        h.encabezado(["Senda · caso · variable", *[str(a) for a in self.anios], "", "Fuente"])
        self.sendas_refs = {}
        ancla_ebitda = str(_dict(self.calc.get("ancla")).get("metrica") or "").upper() == "EBITDA"
        for senda in ("A", "B"):
            s = tesis_sendas.get(senda)
            if not s:
                continue
            for caso in CASOS:
                variables = [("ancla", "trayectoria"), ("ventas", "ventas_por_anio")]
                if not ancla_ebitda:
                    variables.append(("ebitda", "ebitda_por_anio"))
                fila_vals = {}
                for var, campo in variables:
                    puntos = {p.get("anio"): _num(p.get("valor")) for p in _lista(_dict(s.get(campo)).get(caso))
                              if isinstance(p, dict)}
                    if not puntos:
                        continue
                    h.celda(1, f"Senda {senda} · {caso} · {var}")
                    refs = []
                    for i, a in enumerate(self.anios, start=2):
                        refs.append(_ref(HOJA_S, h.celda(i, puntos.get(a), F_MILES, AZUL)))
                    h.celda(len(self.anios) + 3, f"tesis.sendas[{senda}].{campo}.{caso}")
                    fila_vals[var] = refs
                    h.siguiente()
                if "ancla" in fila_vals and "ventas" in fila_vals:
                    self.sendas_refs[(senda, caso)] = fila_vals

    # ------------------------------------------------------------------ hoja 2
    def valoracion(self):
        ws = self.wb.create_sheet(HOJA_V)
        h = _Hoja(ws, [44, 15, 15, 15, 15, 15, 15, 15, 40])
        deal = _dict(self.p.get("deal"))
        h.titulo(f"{deal.get('nombre') or 'Empresa'} · valoración: as-is, tesis y palancas, y valor",
                 "As-is y tesis en miles de USD constantes del año base. Valor en miles de la moneda de valoración.")

        # A. As-is
        anios = sorted(self.cifras.anios)
        h.seccion("As-is · trayectoria reportada", "Cifras de EMIS en miles de USD (resultados a tasa promedio).")
        h.encabezado(["Línea", *[str(a) for a in anios]])
        filas_hist = {}
        for clave, texto in (("net_sales_revenue", "Ventas netas"), ("gross_profit", "Utilidad bruta"),
                             ("EBITDA", "EBITDA"), ("operating_profit", "EBIT")):
            serie = self.cifras.series.get(clave) or self.cifras.series.get(clave.lower()) or {}
            if clave == "EBITDA" and not serie:
                serie = {r.get("anio"): r.get("ancla") for r in _lista(_dict(_dict(
                    como_objeto(self.p.get("base_tesis"))).get("serie_ancla")).get("por_anio"))
                         if isinstance(r, dict)} if str(self.base.get("metrica_ancla")).upper() == "EBITDA" else {}
            h.celda(1, texto)
            refs = []
            for i, a in enumerate(anios, start=2):
                refs.append(h.celda(i, serie.get(a), F_MILES))
            filas_hist[clave] = refs
            h.siguiente()
        for clave, texto in (("gross_profit", "Margen bruto"), ("EBITDA", "Margen EBITDA"), ("operating_profit", "Margen EBIT")):
            h.celda(1, texto)
            for i, (num, den) in enumerate(zip(filas_hist[clave], filas_hist["net_sales_revenue"]), start=2):
                h.celda(i, f'=IF(AND(ISNUMBER({num}),ISNUMBER({den}),{den}<>0),{num}/{den},"")', F_PCT)
            h.siguiente()

        rojas = [f for f in _lista(self.p.get("scorecard_filas"))
                 if isinstance(f, dict) and f.get("bandera") in ("roja", "amarilla")]
        if rojas:
            h.seccion("As-is · banderas del scorecard", "Lo que mide cada indicador y por qué tiene su bandera, "
                                                        "tal como lo calculó el sistema.")
            h.encabezado(["Indicador", "Valor", "Bandera", "Qué mide", "", "", "", "", "Por qué"])
            for f in sorted(rojas, key=lambda x: x.get("bandera") != "roja")[:8]:
                h.celda(1, f.get("nombre"))
                h.celda(2, f.get("valor_evaluado"), F_NUM)
                h.celda(3, f.get("bandera"))
                h.celda(4, f.get("que_mide"))
                h.celda(9, f.get("justificacion_bandera"))
                h.siguiente()

        # B. Puente del EBITDA
        pu = _dict(self.tesis.get("puente"))
        metrica = self.base.get("metrica_ancla")
        h.seccion(f"Tesis y palancas · cómo se llega al {metrica} del año N",
                  f"{metrica} base más el aporte de cada palanca. Cada aporte es la fórmula de la palanca escrita con "
                  "las celdas de Supuestos; una palanca que da cero o negativo no suma, como en la evaluación de la tesis.")
        h.encabezado(["Paso", "Miles USD", "Sistema (control)", "Diferencia", "", "", "", "", "Fórmula de la palanca"])
        h.celda(1, f"{metrica} {self.base.get('anio_base')} (base)")
        base_ref = h.celda(2, f"={self._r('ancla_usd')}", F_MILES, negrita=True)
        h.siguiente()
        sumandos = [base_ref]
        por_id = {p["id"]: p for p in self.palancas}
        orden = [o.get("palanca") for o in _lista(pu.get("orden")) if isinstance(o, dict)] or list(por_id)
        for pid in orden + [p for p in por_id if p not in orden]:
            info = por_id.get(pid)
            if not info:
                continue
            h.celda(1, f"+ {pid} · {info.get('nombre') or ''}")
            if info.get("excel"):
                ref = h.celda(2, f"=MAX(0,{info['excel']})", F_MILES)
                h.celda(9, info.get("formula_texto"))
            else:
                ref = h.celda(2, info.get("delta_function"), F_MILES, AZUL)
                h.celda(9, "Aporte tomado del cálculo del sistema: la fórmula no se pudo llevar a celdas")
            self._control(h, 3, ref, info.get("delta_function"), F_MILES, f"aporte de la palanca {pid}")
            sumandos.append(ref)
            h.siguiente()
        h.celda(1, f"{metrica} año {self.base.get('anio_n') or ''} con el plan (suma)", negrita=True)
        llegada = h.celda(2, "=" + "+".join(sumandos), F_MILES, negrita=True)
        self._control(h, 3, llegada, pu.get("punto_de_llegada"), F_MILES, "punto de llegada del puente")
        h.siguiente()
        vi = _dict(pu.get("ventas_implicitas_anio_n")).get("valor")
        h.celda(1, "Ventas implícitas del año N")
        ventas_n = h.celda(2, vi, F_MILES, AZUL)
        h.celda(9, "tesis.puente.ventas_implicitas_anio_n")
        h.siguiente()
        h.celda(1, "Margen implícito del año N")
        h.celda(2, f"=IF({ventas_n}>0,{llegada}/{ventas_n},\"\")", F_PCT)
        h.celda(9, f"Mejor margen de la serie: {_dict(_dict(como_objeto(self.p.get('base_tesis'))).get('serie_ancla')).get('mejor_margen')}")
        h.siguiente()

        # Trayectorias
        h.seccion("Trayectoria de las sendas", "La valoración usa estas trayectorias (hoja Supuestos). La última fila "
                                               "compara el año N de la senda B media con el puente.")
        h.encabezado(["Senda · caso", *[str(a) for a in self.anios]])
        for (senda, caso), refs in self.sendas_refs.items():
            h.celda(1, f"Senda {senda} · {caso} · {metrica}")
            for i, r in enumerate(refs["ancla"], start=2):
                h.celda(i, f"={r}", F_MILES)
            h.siguiente()
        if ("B", "medio") in self.sendas_refs:
            h.celda(1, "Senda B media año N menos el puente")
            h.celda(1 + len(self.anios), f"={self.sendas_refs[('B', 'medio')]['ancla'][-1]}-{llegada}", F_MILES, GRIS)
            h.siguiente()

        # C. Valor
        moneda = _moneda(_dict(self.calc.get("marco")).get("moneda_valoracion"))
        h.seccion("Valor · corredor y puente a patrimonio", f"Miles de {moneda}. USD a la tasa de conversión final.")
        h.encabezado(["Concepto", "Piso", "Medio", "Techo", "Sistema (control, medio)", "Diferencia"])
        h.celda(1, "Múltiplo")
        mult = {e: h.celda(i, f"={self._r('mult_' + e)}", F_MULT) for i, e in enumerate(ESCENARIOS, start=2)}
        h.siguiente()
        h.celda(1, "Valor de empresa")
        ev = {e: h.celda(i, f"={mult[e]}*{self._r('a0')}", F_MILES) for i, e in enumerate(ESCENARIOS, start=2)}
        self._control(h, 5, ev["medio"], _dict(_dict(self.calc.get("valor_de_empresa")).get("medio")).get("moneda_valoracion"),
                      F_MILES, "valor de empresa medio")
        h.siguiente()
        h.celda(1, "Puente a patrimonio (suma)")
        suma = "+".join(self._r(n) for n in self.puente_nombres) or "0"
        pt = {e: h.celda(i, f"={suma}", F_MILES) for i, e in enumerate(ESCENARIOS, start=2)}
        h.siguiente()
        h.celda(1, "Patrimonio")
        pat = {e: h.celda(i, f"={ev[e]}+{pt[e]}", F_MILES, negrita=True) for i, e in enumerate(ESCENARIOS, start=2)}
        self._control(h, 5, pat["medio"], _dict(_dict(self.calc.get("patrimonio")).get("medio")).get("moneda_valoracion"),
                      F_MILES, "patrimonio medio")
        h.siguiente()
        h.celda(1, "Patrimonio en USD")
        pat_usd = {e: h.celda(i, f"={pat[e]}/{self._r('tasa_final')}", F_MILES)
                   for i, e in enumerate(ESCENARIOS, start=2)}
        h.siguiente()
        self.refs_valor = {"ev": ev, "pat": pat, "pat_usd": pat_usd}

        tm = _dict(self.calc.get("tabla_multiplos"))
        if _lista(tm.get("filas")):
            h.seccion("Valor · el precio en otros múltiplos",
                      "Lo que se pagaría en cada escenario, expresado en cada múltiplo, frente a los comparables en su "
                      "base original (p25 · mediana · p75).")
            h.encabezado(["Múltiplo", "Piso", "Medio", "Techo", "Bolsa", "Transacciones"])
            for f in _lista(tm.get("filas")):
                if not isinstance(f, dict):
                    continue
                h.celda(1, f.get("multiplo") + (" · ancla" if f.get("es_ancla") else ""), negrita=bool(f.get("es_ancla")))
                den = f.get("denominador")
                fuente = pat if f.get("clave", "").startswith("patrimonio") else ev
                for i, e in enumerate(ESCENARIOS, start=2):
                    if f.get("no_significativo") or not den:
                        h.celda(i, "n.s.")
                    else:
                        h.celda(i, f"={fuente[e]}/{den}", F_MULT)
                for i, m in ((5, "bolsa"), (6, "transacciones")):
                    c = _dict(_dict(f.get("comparables")).get(m))
                    texto = ("no aplica" if f.get("comparables") is None else "sin comparables" if not c.get("n")
                             else f"{c.get('p25')} · {c.get('mediana')} · {c.get('p75')} (n={c.get('n')})")
                    h.celda(i, texto)
                h.siguiente()
        self._fila_despeje = h  # el despeje usa celdas de Retornos: se escribe después

    # ------------------------------------------------------------------ hoja 3
    def retornos(self):
        ws = self.wb.create_sheet(HOJA_R)
        h = _Hoja(ws, [40] + [15] * 8 + [30])
        moneda = _moneda(_dict(self.calc.get("marco")).get("moneda_valoracion"))
        deal = _dict(self.p.get("deal"))
        h.titulo(f"{deal.get('nombre') or 'Empresa'} · retornos",
                 f"Miles de {moneda} nominales. Operación libre de caja y deuda; la caja se acumula sin rendimiento y se "
                 "cobra a la salida; salida al mismo múltiplo de entrada. TIR = MOIC^(1/n) − 1, igual que el sistema: no es "
                 "la función TIR de Excel sobre los flujos intermedios.")
        retorno = _dict(self.calc.get("retorno"))
        S = self._r
        self.resumen = []
        ancla_ebitda = str(_dict(self.calc.get("ancla")).get("metrica") or "").upper() == "EBITDA"
        for senda in ("A", "B"):
            for caso in CASOS:
                refs = self.sendas_refs.get((senda, caso))
                fn = _dict(_dict(retorno.get(f"senda_{senda}")).get(caso))
                if not refs or not fn:
                    continue
                h.seccion(f"Senda {senda} ({SENDA_TXT[senda]}) · caso {caso}",
                          "Flujo libre año a año y, abajo, el retorno según el múltiplo al que se entre.")
                h.encabezado(["Línea", *[str(a) for a in self.anios]])
                filas = {}

                def linea(nombre, texto, formulas, formato=F_MILES, negrita=False):
                    h.celda(1, texto, negrita=negrita)
                    filas[nombre] = [h.celda(i, f, formato, negrita=negrita) for i, f in enumerate(formulas, start=2)]
                    h.siguiente()

                ks = range(1, len(self.anios) + 1)
                linea("nominal", "Factor nominal (1 + inflación)^k", [f"=(1+{S('inf_sendas')})^{k}" for k in ks], F_NUM)
                linea("ancla", f"{_dict(self.calc.get('ancla')).get('metrica')} (ancla de la senda)",
                      [f"={S('a0')}*{refs['ancla'][k - 1]}/{S('ancla_usd')}*{filas['nominal'][k - 1]}" for k in ks])
                linea("ventas", "Ventas",
                      [f"={S('v0')}*{refs['ventas'][k - 1]}/{S('ventas_usd')}*{filas['nominal'][k - 1]}" for k in ks])
                if ancla_ebitda:
                    linea("ebitda", "EBITDA del flujo (igual al ancla)", [f"={filas['ancla'][k - 1]}" for k in ks])
                else:
                    linea("ebitda", "EBITDA del flujo", [f"={filas['ancla'][k - 1]}*{refs['ebitda'][k - 1]}/{refs['ancla'][k - 1]}"
                                               for k in ks])
                linea("dep", "Depreciación", [f"={filas['ventas'][k - 1]}*{S('depreciacion_sobre_ventas')}" for k in ks])
                linea("imp", "− Impuesto sobre EBIT",
                      [f"=MAX(0,{filas['ebitda'][k - 1]}-{filas['dep'][k - 1]})*{S('tasa_imp')}" for k in ks])
                linea("capex", "− Capex", [f"={filas['ventas'][k - 1]}*{S('capex_sobre_ventas')}" for k in ks])
                previas = [S("v0")] + filas["ventas"][:-1]
                linea("kt", "− Variación de capital de trabajo",
                      [f"=({filas['ventas'][k - 1]}-{previas[k - 1]})*{S('capital_trabajo_sobre_ventas')}" for k in ks])
                linea("fcf", "Flujo libre", [f"={filas['ebitda'][k - 1]}-{filas['imp'][k - 1]}-{filas['capex'][k - 1]}"
                                               f"-{filas['kt'][k - 1]}" for k in ks], negrita=True)
                linea("caja", "Caja acumulada", [f"=SUM({filas['fcf'][0]}:{filas['fcf'][k - 1]})" for k in ks])
                ultimo = len(self.anios)
                h.celda(1, "Control: caja acumulada según el sistema")
                caja = filas["caja"][-1]
                self._control(h, ultimo + 1, caja, fn.get("caja_acumulada"), F_MILES,
                              f"caja senda {senda} {caso}")
                h.siguiente()

                h.encabezado(["Entrada", "Múltiplo", "Valor de entrada", "Valor de salida", "MOIC", "TIR",
                              "TIR del sistema (control)", "Diferencia"])
                for e in ESCENARIOS:
                    h.celda(1, f"Entrada en {e}")
                    m = h.celda(2, f"={S('mult_' + e)}", F_MULT)
                    ent = h.celda(3, f"={m}*{S('a0')}", F_MILES)
                    sal = h.celda(4, f"={m}*{filas['ancla'][-1]}+{caja}", F_MILES)
                    moic = h.celda(5, f"={sal}/{ent}", F_NUM)
                    tir = h.celda(6, f"=IF({moic}>0,{moic}^(1/{S('n')})-1,\"\")", F_PCT)
                    self._control(h, 7, tir, _dict(_dict(fn.get("por_entrada")).get(e)).get("tir"), F_PCT,
                                  f"TIR senda {senda} {caso} entrada {e}")
                    if e == "medio":
                        self.resumen.append((senda, caso, tir, moic))
                    h.siguiente()
                if senda == "B" and caso == "medio":
                    self.b_medio = {"ancla_n": filas["ancla"][-1], "caja": caja}

        h.seccion("Resumen a la entrada media", "Retorno mínimo en moneda de valoración, de la hoja Supuestos.")
        h.encabezado(["Senda · caso", "TIR", "MOIC", "Retorno mínimo", "¿Lo pasa?"])
        for senda, caso, tir, moic in self.resumen:
            h.celda(1, f"Senda {senda} · {caso}")
            h.celda(2, f"={tir}", F_PCT)
            h.celda(3, f"={moic}", F_NUM)
            h.celda(4, f"={S('rm_local')}", F_PCT)
            h.celda(5, f'=IF({tir}>={S("rm_local")},"sí","no")')
            h.siguiente()
        ver = _dict(_dict(self.val.get("lectura")).get("veredicto"))
        h.fila += 1
        h.celda(1, f"Veredicto de la valoración: {str(ver.get('estado') or 's/d').replace('_', ' ')}", negrita=True)
        h.siguiente()
        if ver.get("lectura"):
            h.celda(1, ver.get("lectura"))
            h.siguiente()
        self.hoja_r = h

    def despeje(self):
        """Múltiplo máximo de entrada sobre la senda B media, en la hoja Valoración."""
        if not getattr(self, "b_medio", None):
            return
        h = self._fila_despeje
        mm = _dict(self.calc.get("multiplo_maximo_de_entrada"))
        S = self._r
        h.seccion("Valor · múltiplo máximo de entrada",
                  "M = C / (A0 × (1 + retorno mínimo)^n − A_N) sobre la senda B media: el múltiplo más alto que todavía "
                  "da el retorno mínimo, con salida al mismo múltiplo.")
        h.encabezado(["Concepto", "Valor", "Sistema (control)", "Diferencia"])
        an = _ref(HOJA_R, self.b_medio["ancla_n"])
        cj = _ref(HOJA_R, self.b_medio["caja"])
        h.celda(1, "Denominador A0 × K − A_N")
        d = h.celda(2, f"={S('a0')}*(1+{S('rm_local')})^{S('n')}-{an}", F_MILES)
        self._control(h, 3, d, mm.get("denominador_D"), F_MILES, "denominador del despeje")
        h.siguiente()
        h.celda(1, "Múltiplo máximo de entrada")
        m = h.celda(2, f'=IF({d}>0,IF({cj}>0,{cj}/{d},"inviable"),IF({cj}>=0,"sin techo finito",{cj}/{d}))', F_MULT,
                    negrita=True)
        self._control(h, 3, m, mm.get("valor"), F_MULT, "múltiplo máximo de entrada")
        self.ref_mult_max = _ref(HOJA_V, m)
        h.siguiente()
        h.celda(1, f"Estado según el sistema: {mm.get('estado')}")
        h.siguiente()

    # ------------------------------------------------------------------ hoja 0
    def guia(self):
        """Primera hoja: lo que necesita quien abre el archivo sin contexto. Se escribe al final porque enlaza
        celdas de las otras tres; no calcula nada propio."""
        ws = self.wb.create_sheet(HOJA_G, 0)
        h = _Hoja(ws, [46, 18, 18, 18, 18, 70])
        deal = _dict(self.p.get("deal"))
        traza = _dict(self.p.get("traza"))
        marco = _dict(self.calc.get("marco"))
        moneda = _moneda(marco.get("moneda_valoracion"))
        metrica = self.base.get("metrica_ancla")
        anio = self.base.get("anio_base") or marco.get("anio_base")
        S = self._r
        h.titulo(f"{deal.get('nombre') or 'Empresa'} · modelo de valoración",
                 f"Corrida {traza.get('corrida') or 's/d'} · {traza.get('fecha') or ''} · Excel {VERSION_EXCEL}")

        h.seccion("Qué es este archivo")
        h.texto("El modelo con el que se valoró la empresa, con las fórmulas a la vista para seguir cada cifra.")
        h.texto("Reproduce el cálculo que ya hizo el sistema; no decide nada nuevo. Si cambias un supuesto (celdas en "
                "azul), todo se recalcula.")
        h.texto("El memo de inversión se escribió con las cifras del sistema: lo que cambies aquí no cambia el memo.")

        h.seccion("Cifras clave", f"Enlazadas a las otras hojas. Miles de {moneda}, salvo donde dice USD.")
        h.encabezado(["Concepto", "Piso", "Medio", "Techo", "", "Cómo leerlo"])

        def fila(concepto, valores, formato, nota, negrita=False):
            h.celda(1, concepto, negrita=negrita)
            for i, v in enumerate(valores, start=2):
                if v is not None:
                    h.celda(i, v, formato, negrita=negrita)
            h.celda(6, nota)
            h.siguiente()

        fila(f"{metrica} {anio} (año base)", [None, f"={S('a0')}"], F_MILES,
             "La métrica ancla: la cifra de la empresa sobre la que se aplica el múltiplo.")
        fila(f"Múltiplo de entrada (veces {metrica})", [f"={S('mult_' + e)}" for e in ESCENARIOS], F_MULT,
             "El medio lo ubica el agente de valoración; piso y techo son los percentiles 25 y 75 de los comparables.")
        fila("Valor de empresa", [f"={_ref(HOJA_V, self.refs_valor['ev'][e])}" for e in ESCENARIOS], F_MILES,
             "Múltiplo por la métrica ancla del año base.", negrita=True)
        fila("Patrimonio", [f"={_ref(HOJA_V, self.refs_valor['pat'][e])}" for e in ESCENARIOS], F_MILES,
             "Valor de empresa más las líneas del puente a patrimonio (hoja Supuestos).")
        fila("Patrimonio en miles de USD", [f"={_ref(HOJA_V, self.refs_valor['pat_usd'][e])}" for e in ESCENARIOS],
             F_MILES, "A la tasa de conversión final de la hoja Supuestos.")
        if getattr(self, "ref_mult_max", None):
            fila("Múltiplo máximo de entrada", [None, f"={self.ref_mult_max}"], F_MULT,
                 "El múltiplo más alto que todavía da el retorno mínimo en la senda B media.")

        h.seccion("Retorno entrando al múltiplo medio",
                  "Senda A: la empresa sigue como va. Senda B: se cumplen las palancas de la tesis. Cada una en caso "
                  "bajo, medio y alto.")
        h.encabezado(["Senda · caso", "TIR", "MOIC", "Retorno mínimo", "¿Lo pasa?"])
        for senda, caso, tir, moic in self.resumen:
            tir_r = _ref(HOJA_R, tir)
            h.celda(1, f"Senda {senda} ({SENDA_TXT[senda]}) · {caso}")
            h.celda(2, f"={tir_r}", F_PCT)
            h.celda(3, f"={_ref(HOJA_R, moic)}", F_NUM)
            h.celda(4, f"={S('rm_local')}", F_PCT)
            h.celda(5, f'=IF({tir_r}>={S("rm_local")},"sí","no")')
            h.siguiente()
        ver = _dict(_dict(self.val.get("lectura")).get("veredicto"))
        if ver.get("estado"):
            h.fila += 1
            h.texto(f"Veredicto de la valoración: {str(ver.get('estado')).replace('_', ' ')}", negrita=True)
            if ver.get("lectura"):
                h.texto(ver.get("lectura"))

        h.seccion("Cómo leer cada hoja")
        h.definicion(HOJA_S, "Todo lo que mueve el modelo: cifras de la empresa, tasas, múltiplos, parámetros de cada "
                             "palanca y sendas. Cada fila dice quién lo decidió y de dónde sale.")
        h.definicion(HOJA_V, "De arriba abajo: cómo viene la empresa, cómo se llega a la métrica del último año sumando "
                             "cada palanca, y cuánto vale (valor de empresa, patrimonio y múltiplo máximo).")
        h.definicion(HOJA_R, "Para cada senda y caso: el flujo libre año a año y el retorno (MOIC y TIR) según el "
                             "múltiplo de entrada. Al final, un resumen contra el retorno mínimo.")

        h.seccion("Colores")
        h.definicion("Azul", "Entrada o supuesto. Es lo único que tiene sentido cambiar.", AZUL)
        h.definicion("Negro", "Fórmula. Se recalcula sola.")
        h.definicion("Gris", "Control: el valor que calculó el sistema y su diferencia con la fórmula del Excel. Debe "
                             "dar cero mientras no cambies supuestos.", GRIS)

        h.seccion("Glosario")
        for termino, texto in (
                ("Métrica ancla", f"La cifra sobre la que se valora la empresa; aquí, {metrica}. La elige el plan del análisis."),
                ("Múltiplo", "Cuántas veces la métrica ancla se paga por la empresa."),
                ("Piso · medio · techo", "Los tres múltiplos de entrada del corredor de valoración."),
                ("Valor de empresa", "Lo que vale el negocio completo, antes de pasar por el puente a patrimonio."),
                ("Puente a patrimonio", "Las partidas que se suman o restan al valor de empresa para llegar al patrimonio."),
                ("Palanca", "Una acción concreta de la tesis que sube la métrica ancla. Su aporte sale de una fórmula."),
                ("Senda A · senda B", "A: continuidad, sin palancas. B: con las palancas de la tesis."),
                ("Caso bajo · medio · alto", "Las tres versiones de cada senda que trae la tesis."),
                ("Año N", "El último año del horizonte."),
                ("Flujo libre", "EBITDA menos impuesto sobre EBIT, capex y variación del capital de trabajo."),
                ("MOIC", "Valor de salida sobre valor de entrada: las veces que se recupera lo invertido."),
                ("TIR", "Retorno anual equivalente. Aquí: MOIC^(1/años) − 1, con la caja acumulada cobrada a la salida."),
                ("Retorno mínimo", "El retorno anual contra el que se compara cada escenario (hoja Supuestos)."),
                ("Múltiplo máximo de entrada", "El múltiplo más alto que todavía da el retorno mínimo, saliendo al mismo múltiplo."),
                ("Sistema", "El cálculo automático de Átomo: lo hace código, no un modelo de lenguaje."),
                ("Agente", "El asistente de inteligencia artificial que propone supuestos; el sistema los valida y calcula.")):
            h.definicion(termino, texto)

        h.seccion("Controles", "Cada fila compara una fórmula de este Excel con el cálculo del sistema. Con los supuestos "
                               "originales todas cuadran; si cambias un supuesto dejan de cuadrar, y es lo esperado.")
        h.encabezado(["Qué se compara", "Diferencia", "Tolerancia", "Estado"])
        primera = h.fila
        for descripcion, celda, tol in self.controles:
            formato = "0.000000" if tol < 0.001 else F_NUM
            h.celda(1, descripcion)
            d = h.celda(2, f"={celda}", formato, GRIS)
            t = h.celda(3, tol, formato, GRIS)
            h.celda(4, f'=IF(ISNUMBER({d}),IF(ABS({d})<={t},"cuadra","revisar"),"no comparable")')
            h.siguiente()
        if self.controles:
            h.celda(1, "Controles que no cuadran", negrita=True)
            h.celda(2, f'=COUNTIF($D${primera}:$D${h.fila - 1},"revisar")', negrita=True)
            h.siguiente()

    def exportar(self):
        self.supuestos()
        self.valoracion()
        self.retornos()
        self.despeje()
        self.guia()
        for ws in self.wb.worksheets:
            ws.sheet_view.showGridLines = False
            if ws.title != HOJA_G:
                ws.freeze_panes = "B2"
            ws.page_setup.orientation = "landscape"
            ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
            ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
        self.wb.active = 0
        buf = io.BytesIO()
        self.wb.save(buf)
        return buf.getvalue()


def _a_excel(nodo, refs):
    """Árbol de una fórmula del motor (ya compilada) a una fórmula de Excel con referencias de celda."""
    if isinstance(nodo, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}[type(nodo.op)]
        return f"({_a_excel(nodo.left, refs)}{op}{_a_excel(nodo.right, refs)})"
    if isinstance(nodo, ast.UnaryOp):
        x = _a_excel(nodo.operand, refs)
        return f"(-{x})" if isinstance(nodo.op, ast.USub) else x
    if isinstance(nodo, ast.Constant):
        return repr(float(nodo.value)) if isinstance(nodo.value, float) else str(nodo.value)
    if isinstance(nodo, ast.Name):
        return refs[nodo.id]
    raise ValueError(f"Elemento no soportado: {type(nodo).__name__}")


def _nombre_archivo(empresa):
    limpio = re.sub(r"[^A-Za-z0-9áéíóúñÁÉÍÓÚÑ ]+", "", str(empresa or "empresa")).strip().replace(" ", "_")
    return f"{limpio or 'empresa'}_modelo_valoracion.xlsx"


def exportar_excel(payload, cfg):
    """payload: deal, cifras (cifras_compactas), plan_decisiones, scorecard_filas, base_tesis, evaluacion_tesis,
    valoracion (valoracion_v1) y traza. Devuelve el .xlsx en base64 con su nombre y un resumen."""
    for clave in ("cifras", "base_tesis", "evaluacion_tesis", "valoracion"):
        if not como_objeto(payload.get(clave)):
            raise ValueError(f"Falta {clave}")
    calc = _dict(_dict(como_objeto(payload.get("valoracion"))).get("calculo"))
    if not calc.get("retorno"):
        raise ValueError("La valoración no trae retorno (ancla no positiva, moneda inconsistente o flujo no "
                         "determinable): no hay modelo que exportar")
    datos = dict(payload)
    datos["_cfg"] = cfg
    m = _Modelo(datos)
    contenido = m.exportar()
    deal = _dict(como_objeto(payload.get("deal")))
    return {
        "version_excel": VERSION_EXCEL,
        "nombre": _nombre_archivo(deal.get("nombre")),
        "xlsx_base64": base64.b64encode(contenido).decode("ascii"),
        "resumen": {"hojas": [HOJA_G, HOJA_S, HOJA_V, HOJA_R], "controles": len(m.controles),
                    "palancas_con_formula": [p["id"] for p in m.palancas if p.get("excel")],
                    "palancas_con_delta_fijo": m.fijas,
                    "escenarios_de_retorno": [f"{s}·{c}" for s, c, _, _ in m.resumen]},
        "controles": [{"descripcion": d, "celda": c, "tolerancia": t} for d, c, t in m.controles],
    }
