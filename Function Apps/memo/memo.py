"""Auditoría del memo de AGENT-000002 · Fase 2 (ruta auditar_memo).

El agente de memo escribe memo_largo.json y memo_corto.json sin calcular: cada cifra que usa lleva su origen en
cifras_usadas ({texto, origen}), con la ruta dentro de las fuentes que recibió. Esta Function revisa, sin LLM:

1. que cada origen exista en las fuentes y que la cifra escrita coincida con el valor de la fuente;
2. que todo número del texto de una lámina o bloque esté en sus cifras_usadas;
3. que una misma cifra (mismo origen) se escriba igual en todas partes, también entre el memo corto y el largo;
4. los topes de longitud, el texto truncado, los emojis y la tipografía de marca.

No corrige nada: devuelve los hallazgos para que una persona (o un reintento del agente) los resuelva.
Las líneas de "Verificación: {aritmética}" de las notas de fuente quedan para la ronda del renderizado.
"""
import math
import re

from entrada import como_objeto

VERSION_MEMO = "1.4"   # 1.4 (2026-12-03): hallazgo LAMINA_SOBRECARGADA; subtítulo hasta 160 y fuente hasta 190
                       # 1.2 (2026-12-01): hallazgos ESTILO (skill writing-style)
# Señales de texto de IA que el prompt del memo prohíbe (skill writing-style de Atomo). Informan, no bloquean.
ESTILO_PROHIBIDO = [
    (re.compile(r"—"), "guion largo"),
    (re.compile(r"\bcrucial(es)?\b", re.I), "palabra prohibida 'crucial'"),
    (re.compile(r"\brobust[oa]s?\b", re.I), "palabra prohibida 'robusto'"),
    (re.compile(r"\bsin costuras\b", re.I), "calco 'sin costuras'"),
    (re.compile(r"\bapalanca(r|rse|ndo|mos)\b", re.I), "calco 'apalancar'"),
    (re.compile(r"\bhol[ií]stic[oa]s?\b", re.I), "palabra prohibida 'holístico'"),
    (re.compile(r"\bmultifac[eé]tic[oa]s?\b", re.I), "palabra prohibida 'multifacético'"),
    (re.compile(r"\bpaisaje\b", re.I), "calco 'paisaje' (landscape)"),
    (re.compile(r"\bes un testimonio de\b", re.I), "frase prohibida 'es un testimonio de'"),
    (re.compile(r"\b(cabe|vale la pena) (destacar|se[ñn]alar|mencionar)\b", re.I), "preámbulo-muleta"),
    (re.compile(r"\bes importante (se[ñn]alar|destacar|tener en cuenta)\b", re.I), "preámbulo-muleta"),
    (re.compile(r"\b(juega|desempe[ñn]a) un papel\b", re.I), "inflación de trascendencia"),
    (re.compile(r"\bmarca un antes y un despu[eé]s\b", re.I), "inflación de trascendencia"),
    (re.compile(r"\ben (resumen|conclusi[oó]n|definitiva)\b", re.I), "cierre de plantilla"),
    (re.compile(r"\bno es s[oó]lo\b", re.I), "estructura 'no es solo X, es Y'"),
    (re.compile(r"\bno s[oó]lo\b[^.]{0,80}\bsino\b", re.I), "estructura 'no solo X, sino Y'"),
    (re.compile(r"\b(voy directo|sin rodeos|seamos honestos|no te voy a mentir)\b", re.I), "franqueza anunciada"),
    (re.compile(r"\b(los expertos coinciden|los estudios (muestran|demuestran))\b", re.I), "atribución vaga"),
]
# Título con forma "tema: remate" (dos puntos de revelación). La portada lleva "Empresa: frase" por diseño.
TITULO_DOS_PUNTOS = re.compile(r"^[^:]{1,28}:\s")
# Términos internos del sistema que un título no puede llevar: quien lee solo el título no los conoce.
# Es una búsqueda de palabras; no juzga si el título se entiende.
JERGA_DE_TITULO = re.compile(
    r"\b(ancla|delta|premio|brechas?|sendas? [AB]|corredor|banderas?|la roja|las rojas|en amarilla|en verde|el medio|"
    r"compuerta|llaves|scorecard|kpis?|function)\b", re.IGNORECASE)
SIN_REGLA_DE_TITULO = ("portada", "indice")
TOPES_LARGO = {"titulo": 110, "subtitulo": 160, "fuente": 190}   # subtítulo de dos líneas, fuente de una
# Presupuesto de caracteres del cuerpo de una lámina (bloques y banner; sin título, subtítulo ni fuente), según el
# tipo de lámina. Sale de medir en el navegador qué cabe al 100% en las cinco corridas de r3 (2026-12-03). Los
# bloques de tipo grafico no cuentan: su alto no depende del texto. resumen y base llevan contenido obligatorio que
# ocupa dos láminas (el render abre la de continuación), así que su presupuesto es el de dos.
PRESUPUESTO_CUERPO = {"con_grafico": 450, "solo_tabla": 1100, "tarjetas_y_lista": 950, "dos_laminas": 2000}
EN_DOS_LAMINAS = {"resumen", "base"}
CON_GRAFICO_DE_LA_FUNCTION = {"football", "veredicto", "sensibilidad", "muestras"}   # los dibuja el render
SIN_PRESUPUESTO = ("portada", "indice", "divider")
TOPE_TITULO_CORTO = 100
ENTERO_EXENTO_HASTA = 20          # conteos pequeños ("4 palancas", "3 páginas") no exigen origen
ESCALAS = (1, 100, 1e-3, 1e-6, 1e-9, 1e3, 1e-1, 1e-5)   # fracción a %, miles a millones, etc.
NUMERO = re.compile(r"(?<![\w.,])[-−–]?\d+(?:\.\d{3})*(?:,\d+)?(?![\w]*\d)")
PASO = re.compile(r"^(.*?)(?:\[([^\]]+)\])?$")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
CAMPOS_SIN_AUDITAR = {"id", "seccion", "molde", "condicional", "refs", "cifras_usadas", "origen", "tipo", "n",
                      "pagina", "lamina", "bloque", "verificacion"}


# Láminas del memo largo que existen en toda corrida (prompt 8, catálogo): no dependen de la valoración ni de
# una condición. Si falta una y el agente no la declaró en laminas_omitidas, el memo probablemente vino cortado.
LAMINAS_OBLIGATORIAS = (
    "portada", "indice",
    "divider_01", "resumen", "base",
    "divider_02", "portafolio", "ficha", "calidad", "trayectoria",
    "divider_03", "scorecard", "firmeza",
    "divider_04", "mercado", "competencia",
    "divider_05", "brecha", "palancas", "puente", "evaluacion",
    "divider_06", "esperado_vs_encontrado", "riesgos", "informacion", "compuerta", "lectura_final",
    "divider_anexo", "anexo_tasas", "anexo_fuentes", "anexo_traza",
)
MESES ="enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre"
# Lo que parece número pero no es una cifra del caso: fechas, ids de corrida, direcciones, referencias y códigos.
NO_CIFRAS = re.compile(
    r"\b\d{4}-\d{2}-\d{2}(?:T[\d:.]+Z?)?\b"                                   # fecha ISO 2026-11-26
    r"|\b\d{8}-\d{6}\b"                                                         # id de corrida 20261130-154558
    rf"|\b\d{{1,2}} de (?:{MESES})(?: de \d{{4}})?"                             # 9 de junio de 1990
    r"|\b(?:carrera|calle|avenida|diagonal|transversal|cra\.?|cl\.?|av\.?|kr\.?|km\.?)\s*\d+[a-z]?"
    r"(?:\s*(?:#|no\.?|n°)?\s*\d+[a-z]?(?:\s*-\s*\d+)?)?"                     # Carrera 1 2-3
    r"|\b(?:nit|rup|spf|iso|ciiu|naics|isic|código|codigo|contrato|licencia|resolución|resolucion|decreto|ley)"
    r"\s*(?:n[o°]\.?\s*)?[\w-]*\d[\w.-]*",                                      # NIT 900.000.003, SPF 25, Ley 2232
    re.IGNORECASE)
# Escalas admitidas según la unidad escrita junto a la cifra. Sin unidad reconocible, todas.
ESCALAS_POR_UNIDAD = (
    (re.compile(r"%|\bpb\b|\bpp\b|\bpt\b"), (100, 1, 1e4)),                    # fracción a %, puntos básicos
    (re.compile(r"\d\s*x\b"), (1,)),                                            # múltiplos
)


def _sin_no_cifras(texto):
    return NO_CIFRAS.sub(" ", str(texto))


def _es_anio(token):
    valor, decimales = _es(token)
    return valor is not None and decimales == 0 and "." not in token and 1900 <= valor <= 2100


def _cifra_principal(texto):
    """El número que representa la cifra declarada: el primero que no es un año ni parte de una fecha o un id
    ('2025: 4.052,71' -> '4.052,71'). Si todos son años, el primero."""
    tokens = _numeros(_sin_no_cifras(texto))
    return next((t for t in tokens if not _es_anio(t)), tokens[0] if tokens else None)


def _valores_fuente(texto):
    """Números de un texto de la fuente, leídos con convención española y, si es ambiguo, también inglesa
    ('COP 5,000,000,000', '-6.91 %')."""
    valores = []
    for m in re.finditer(r"-?\d[\d.,]*", str(texto).replace("−", "-").replace("–", "-")):
        s = m.group(0).rstrip(".,")
        v, _ = _es(s)
        if v is not None:
            valores.append(v)
        if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?", s) or re.fullmatch(r"-?\d+\.\d+", s):
            try:
                valores.append(float(s.replace(",", "")))
            except ValueError:
                pass
    return valores


def _escalas(texto):
    for patron, escalas in ESCALAS_POR_UNIDAD:
        if patron.search(str(texto)):
            return escalas
    return ESCALAS


def _es(numero):
    """'1.234,5' -> (1234.5, 1 decimal). Devuelve (None, 0) si no es un número con la convención del memo."""
    s = str(numero).replace("−", "-").replace("–", "-").strip()
    if not re.fullmatch(r"-?\d+(?:\.\d{3})*(?:,\d+)?", s):
        return None, 0
    decimales = len(s.split(",")[1]) if "," in s else 0
    return float(s.replace(".", "").replace(",", ".")), decimales


def _numeros(texto):
    return [m.group(0).replace("−", "-").replace("–", "-") for m in NUMERO.finditer(str(texto))]


def _exento(token):
    valor, decimales = _es(token)
    if valor is None:
        return True
    if decimales == 0 and "." not in token:
        return abs(valor) <= ENTERO_EXENTO_HASTA or 1900 <= valor <= 2100
    return False


def resolver(fuentes, ruta):
    """'valoracion.calculo.corredor.medio', 'kpis_calculados.kpis[3].valor_serie' o, por id,
    'tesis.palancas[P1].cuantificacion.delta'. Devuelve (existe, valor)."""
    actual = fuentes
    for parte in [p for p in str(ruta or "").strip().split(".") if p]:
        m = PASO.match(parte)
        clave, indice = m.group(1), m.group(2)
        if clave and isinstance(actual, list) and indice is None:
            clave, indice = "", clave     # 'serie.0.valor' es lo mismo que 'serie[0].valor'
        if clave:
            if not isinstance(actual, dict) or clave not in actual:
                return False, None
            actual = como_objeto(actual[clave])
        if indice is not None:
            if not isinstance(actual, list):
                return False, None
            if re.fullmatch(r"-?\d+", indice) and -len(actual) <= int(indice) < len(actual):
                actual = actual[int(indice)]
            else:
                elegido = [x for x in actual if isinstance(x, dict) and indice in (
                    str(x.get("id")), str(x.get("indicador_id")), str(x.get("anio")), str(x.get("razon")),
                    str(x.get("concepto_emis")), str(x.get("barra")), str(x.get("senda")),
                    str(x.get("palanca")), str(x.get("nombre")), str(x.get("clave")))]
                if not elegido:
                    return False, None
                actual = elegido[0]
    return True, actual


def _coincide(texto, valor):
    """La cifra principal del texto contra el valor de la fuente, admitiendo cambio de escala (según la unidad
    escrita) y redondeo. Si la fuente es un texto, basta con que coincida con alguno de sus números."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float, str)):
        return None                       # el origen es un objeto o una lista: solo se verifica que exista
    if isinstance(valor, str):
        if re.fullmatch(r"\s*\d{4}-\d{2}-\d{2}.*", valor):
            return None                   # una fecha: se verifica que exista, no se compara como número
        candidatos = _valores_fuente(valor)
    else:
        if re.search(rf"(?<![\d.,]){re.escape(str(valor))}(?!\d)", str(texto)):
            return True                   # escrito tal cual viene (una versión 3.7, un entero)
        candidatos = [valor]
    candidatos = [v for v in candidatos if math.isfinite(v)]
    token = _cifra_principal(texto)
    if not candidatos or token is None:
        return None
    escrito, decimales = _es(token)
    if escrito is None:
        return None
    tolerancia = 0.5 * 10 ** -decimales * 1.05 + 1e-9
    escalas = _escalas(texto)
    return any(abs(abs(v) * e - abs(escrito)) <= tolerancia for v in candidatos for e in escalas)


def _textos(nodo, ruta=""):
    """(ruta, texto) de cada cadena de un bloque, sin los campos que no son texto del memo."""
    if isinstance(nodo, str):
        yield ruta, nodo
    elif isinstance(nodo, list):
        for i, x in enumerate(nodo):
            yield from _textos(x, f"{ruta}[{i}]")
    elif isinstance(nodo, dict):
        for k, v in nodo.items():
            if k not in CAMPOS_SIN_AUDITAR:
                yield from _textos(v, f"{ruta}.{k}" if ruta else k)


def presupuesto_del_cuerpo(lamina):
    """(caracteres del cuerpo, presupuesto, tipo de lámina), o None si la lámina no tiene presupuesto."""
    lid = str(lamina.get("id") or "")
    if lid.startswith(SIN_PRESUPUESTO):
        return None
    bloques = [b for b in (lamina.get("bloques") or []) if isinstance(b, dict)]
    tipos = {str(b.get("tipo") or "").lower() for b in bloques}
    if lid in EN_DOS_LAMINAS:
        tipo = "dos_laminas"
    elif "grafico" in tipos or lid in CON_GRAFICO_DE_LA_FUNCTION:
        tipo = "con_grafico"
    elif tipos == {"tabla"}:
        tipo = "solo_tabla"
    else:
        tipo = "tarjetas_y_lista"
    texto = [b for b in bloques if str(b.get("tipo") or "").lower() != "grafico"]
    caracteres = sum(len(t) for _, t in _textos({"bloques": texto, "banner": lamina.get("banner")}))
    return caracteres, PRESUPUESTO_CUERPO[tipo], tipo


class _Auditoria:
    def __init__(self, fuentes):
        self.fuentes, self.hallazgos, self.por_origen = fuentes, [], {}
        self.cifras = self.verificadas = 0

    def hallazgo(self, codigo, memo, donde, detalle):
        self.hallazgos.append({"codigo": codigo, "memo": memo, "donde": donde, "detalle": detalle})

    def unidad(self, memo, donde, unidad, cifras_usadas):
        """Una lámina del largo o un bloque del corto con sus cifras_usadas."""
        declaradas = set()
        for c in cifras_usadas:
            if not isinstance(c, dict):
                continue
            texto, origen = str(c.get("texto") or ""), str(c.get("origen") or "")
            self.cifras += 1
            declaradas.update(_numeros(texto))
            if _cifra_principal(texto) is None or _es_anio(_cifra_principal(texto)):
                continue                  # un año o un texto sin cifra declarado como cifra: no hay qué verificar
            existe, valor = resolver(self.fuentes, origen)
            if not existe:
                self.hallazgo("ORIGEN_INEXISTENTE", memo, donde, f"'{texto}': el origen '{origen}' no existe en las fuentes")
                continue
            ok = _coincide(texto, valor)
            if ok is False:
                self.hallazgo("CIFRA_NO_COINCIDE", memo, donde, f"'{texto}' no coincide con {origen} = {valor!r}")
                continue
            self.verificadas += ok is True
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                continue                  # un texto, una lista o un objeto: cada lámina puede citar una cifra distinta
            previo = self.por_origen.setdefault(origen, (texto, memo, donde))
            if _cifra_principal(previo[0]) != _cifra_principal(texto):
                self.hallazgo("CIFRA_DISTINTA_ENTRE_PARTES", memo, donde,
                              f"{origen} se escribe '{texto}' aquí y '{previo[0]}' en {previo[1]} · {previo[2]}")
        for ruta, texto in _textos(unidad):
            for token in _numeros(_sin_no_cifras(texto)):
                if token not in declaradas and not _exento(token):
                    self.hallazgo("NUMERO_SIN_ORIGEN", memo, donde, f"'{token}' en {ruta} no está en cifras_usadas")
            if "…" in texto or "..." in texto:
                self.hallazgo("TEXTO_TRUNCADO", memo, donde, f"{ruta} termina o corta con puntos suspensivos")
            if EMOJI.search(texto):
                self.hallazgo("EMOJI", memo, donde, f"{ruta} trae un emoji")
            if "Átomo" in texto:
                self.hallazgo("TIPOGRAFIA", memo, donde, f"{ruta}: 'Atomo' va sin tilde")
            for patron, que in ESTILO_PROHIBIDO:
                m = patron.search(texto)
                if m:
                    self.hallazgo("ESTILO", memo, donde, f"{ruta}: {que} ('{m.group(0)}')")

    def titulo(self, memo, donde, texto):
        """Títulos-insight: enunciado que se puede discutir, no 'tema: remate'."""
        if texto and TITULO_DOS_PUNTOS.match(texto):
            self.hallazgo("ESTILO", memo, donde, f"título con forma 'tema: remate' ('{texto}')")
        jerga = sorted({m.group(0).lower() for m in JERGA_DE_TITULO.finditer(texto or "")})
        if jerga:
            self.hallazgo("TITULO_CON_JERGA", memo, donde, "el título usa términos internos: " + ", ".join(jerga))


def auditar_memo(payload, cfg=None):
    fuentes = como_objeto(payload.get("fuentes"))
    if not isinstance(fuentes, dict) or not fuentes:
        raise ValueError("fuentes debe ser el objeto con los JSON que recibió el agente de memo")
    largo, corto = como_objeto(payload.get("memo_largo")), como_objeto(payload.get("memo_corto"))
    laminas = largo.get("laminas") if isinstance(largo, dict) else largo
    if not isinstance(laminas, list) or not laminas:
        raise ValueError("memo_largo debe traer la lista laminas")
    a = _Auditoria(fuentes)

    ids = set()
    for i, l in enumerate(laminas):
        if not isinstance(l, dict):
            continue
        lid = str(l.get("id") or f"lamina_{i + 1}")
        if lid in ids:
            a.hallazgo("ID_REPETIDO", "largo", lid, "Dos láminas tienen el mismo id")
        ids.add(lid)
        for campo, tope in TOPES_LARGO.items():
            if len(str(l.get(campo) or "")) > tope:
                a.hallazgo("TOPE_DE_LONGITUD", "largo", lid, f"{campo}: {len(str(l[campo]))} caracteres; el tope es {tope}")
        cuerpo = presupuesto_del_cuerpo(l)
        if cuerpo and cuerpo[0] > cuerpo[1]:
            a.hallazgo("LAMINA_SOBRECARGADA", "largo", lid,
                       f"el cuerpo tiene {cuerpo[0]} caracteres; el presupuesto de una lámina {cuerpo[2].replace('_', ' ')} "
                       f"es {cuerpo[1]}. El render la parte en dos o la reduce")
        titulo = str(l.get("titulo") or "")
        if lid not in SIN_REGLA_DE_TITULO and not lid.startswith(("divider", "anexo")):
            a.titulo("largo", lid, titulo)
        if titulo and titulo == titulo.upper() and any(c.isalpha() for c in titulo):
            a.hallazgo("TITULO_EN_MAYUSCULAS", "largo", lid, "El título no va en mayúsculas")
        a.unidad("largo", lid, l, [c for c in (l.get("cifras_usadas") or [])])
    omitidas = {str(o.get("id")) for o in (largo.get("laminas_omitidas") or []) if isinstance(o, dict)} \
        if isinstance(largo, dict) else set()
    for lid in LAMINAS_OBLIGATORIAS:
        if lid not in ids and lid not in omitidas:
            a.hallazgo("SECCION_FALTANTE", "largo", lid,
                       f"Falta la lámina obligatoria '{lid}' y no está en laminas_omitidas: el memo puede venir cortado")
    for l in laminas:
        for ref in (l.get("refs") or []) if isinstance(l, dict) else []:
            if ref not in ids:
                a.hallazgo("REFERENCIA_ROTA", "largo", str(l.get("id")), f"refs apunta a '{ref}', que no existe")

    bloques = 0
    if isinstance(corto, dict) and corto:
        generales = [c for c in (corto.get("cifras_usadas") or [])]
        for s in corto.get("secciones") or []:
            for b in (s.get("bloques") or []) if isinstance(s, dict) else []:
                if not isinstance(b, dict):
                    continue
                bloques += 1
                bid = str(b.get("id") or "?")
                a.titulo("corto", bid, str(b.get("titulo_afirmacion") or ""))
                if len(str(b.get("titulo_afirmacion") or "")) > TOPE_TITULO_CORTO:
                    a.hallazgo("TOPE_DE_LONGITUD", "corto", bid, f"titulo_afirmacion: más de {TOPE_TITULO_CORTO} caracteres")
                a.unidad("corto", bid, b, generales + [c for c in (b.get("cifras_usadas") or [])])
            if isinstance(s, dict) and s.get("nota_de_fuente"):
                a.unidad("corto", f"nota_de_fuente_{s.get('n')}", {"nota": s["nota_de_fuente"]}, generales)
        for ref in corto.get("refs_al_largo") or []:
            if isinstance(ref, dict) and ref.get("lamina") not in ids:
                a.hallazgo("REFERENCIA_ROTA", "corto", str(ref.get("bloque")), f"remite a la lámina '{ref.get('lamina')}', que no existe")
    else:
        a.hallazgo("SIN_MEMO_CORTO", "corto", "-", "No llegó memo_corto")

    por_codigo = {}
    for h in a.hallazgos:
        por_codigo[h["codigo"]] = por_codigo.get(h["codigo"], 0) + 1
    return {
        "version_memo": VERSION_MEMO,
        "estado": "con_hallazgos" if a.hallazgos else "sin_hallazgos",
        "resumen": {"laminas": len(ids), "bloques_corto": bloques, "cifras_declaradas": a.cifras,
                    "cifras_verificadas_contra_la_fuente": a.verificadas, "hallazgos": len(a.hallazgos),
                    "por_codigo": por_codigo},
        "hallazgos": a.hallazgos,
    }
