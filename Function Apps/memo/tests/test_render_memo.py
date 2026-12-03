"""Pruebas del renderizado del memo (ruta renderizar_memo). Correr con:  python -m pytest -q

Para ver el resultado:  python tests/test_render_memo.py <carpeta>  escribe memo_largo.html y memo_corto.html.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from render_memo import a_numero, renderizar_memo  # noqa: E402


def memo_largo():
    return {"version_prompt": "memo v1.0", "laminas": [
        {"id": "portada", "titulo": "Empresa A: renta que crece, caja que no alcanza",
         "subtitulo": "Nota de inversión · el activo, su trayectoria 2021–2025, el rango que soporta y las preguntas para el dueño"},
        {"id": "indice", "titulo": "Qué cubre esta nota"},
        {"id": "divider_01", "seccion": "01", "titulo": "La oportunidad",
         "subtitulo": "Qué hace de Empresa A un activo con valor, dónde está la tensión y sobre qué base contable se construye el rango."},
        {"id": "resumen", "seccion": "01", "molde": 7, "kicker": "la oportunidad · resumen",
         "titulo": "Ingresos reales +9,4% al año; el capex se come la caja",
         "subtitulo": "Cifras en miles de USD a tasa promedio de cada año.",
         "bloques": [{"tipo": "cifra", "datos": {"valor": "USD 106,8 M", "etiqueta": "Ingresos 2025", "explicacion": "Crecen 9,4% real"}},
                     {"tipo": "cifra", "datos": {"valor": "USD 39,6 M", "etiqueta": "EBIT 2025", "explicacion": "Dato real, no proyección"}},
                     {"tipo": "cifra", "datos": {"valor": "37,2%", "etiqueta": "Margen EBIT", "explicacion": "Pico de 44,6% en 2023"}},
                     {"tipo": "cifra", "datos": {"valor": "5,05x", "etiqueta": "Deuda neta / EBIT", "explicacion": "Bandera roja"}},
                     {"tipo": "tarjetas", "datos": {"tarjetas": [
                         {"etiqueta": "La fortaleza", "titulo": "Crece por encima de la inflación", "texto": "Tres años seguidos de crecimiento real."},
                         {"etiqueta": "La tensión", "titulo": "Capex de 63% de las ventas", "texto": "El flujo libre es negativo en todo el horizonte."},
                         {"etiqueta": "La pregunta", "titulo": "¿Cuánto capex es de mantenimiento?", "texto": "De eso depende si hay precio que funcione."}]}}],
         "banner": {"etiqueta": "El mensaje", "texto": "Un buen negocio operativo que hoy no genera caja libre."},
         "fuente": "EMIS Business Report Empresa A (2026) sobre estados individuales. Cifras en USD a tasa promedio del año (2025: 4.052,71); balance a tasa de cierre (2025: 3.757,08).",
         "cifras_usadas": []},
        {"id": "trayectoria", "seccion": "02", "molde": 4, "kicker": "el activo · trayectoria",
         "titulo": "Ingresos ×1,6 en cuatro años; el EBIT devolvió margen",
         "subtitulo": "Ingresos y EBIT en USD M.",
         "bloques": [{"tipo": "grafico", "datos": {"grafico": "barras", "series": [
             {"nombre": "Ingresos", "puntos": [{"x": "2021", "y": "65,6"}, {"x": "2022", "y": "79,2"}, {"x": "2023", "y": "88,4"}, {"x": "2024", "y": "99,6"}, {"x": "2025", "y": "106,8"}]},
             {"nombre": "EBIT", "puntos": [{"x": "2021", "y": "24,4"}, {"x": "2022", "y": "33,2"}, {"x": "2023", "y": "39,6"}, {"x": "2024", "y": "38,4"}, {"x": "2025", "y": "39,6"}]}],
             "notas": "USD M a tasa promedio de cada año."}}],
         "fuente": "EMIS Business Report Empresa A (2026)."},
        {"id": "puente", "seccion": "05", "molde": 8, "kicker": "tesis y valoración · puente",
         "titulo": "Del EBIT real al del plan: USD 9,6 M en 3 palancas",
         "bloques": [{"tipo": "grafico", "datos": {"grafico": "cascada", "series": [{"nombre": "EBIT", "puntos": [
             {"x": "EBIT 2025", "y": "39,6"}, {"x": "P1 margen", "y": "4,8"}, {"x": "P2 mantenimiento", "y": "2,4"},
             {"x": "P3 tarifa", "y": "2,4"}, {"x": "EBIT 2029", "y": "49,2"}]}]}}],
         "banner": {"etiqueta": "Lectura", "texto": "El margen implícito recupera un nivel que la compañía ya mostró."}},
        {"id": "corredor", "seccion": "05", "molde": 13, "kicker": "tesis y valoración · valoración de entrada",
         "titulo": "Corredor de 5,8 a 7,3x EBIT: patrimonio de 42,4 a 75,2",
         "subtitulo": "Múltiplos de la muestra de transacciones; valores en USD M.",
         "bloques": [{"tipo": "tabla", "datos": {"columnas": ["", "Piso (p25)", "Medio", "Techo (p75)"],
                                                  "filas": [["Múltiplo", "5,8x", "6,5x", "7,3x"], ["Valor de empresa", "232,4", "258,4", "288,0"],
                                                            ["Deuda neta", "-203,2", "-203,2", "-203,2"], ["Patrimonio", "29,2", "55,2", "84,8"]],
                                                  "fila_resaltada": 3, "leyenda": "Deuda y caja a tasa de cierre."}},
                     {"tipo": "grafico", "datos": {"grafico": "football", "series": [
                         {"nombre": "Bolsa", "puntos": [{"x": "min", "y": "9,0x"}, {"x": "max", "y": "11,0x"}]}]}}],
         "fuente": "Valoración por múltiplos. <script>alert(1)</script>"},
        {"id": "riesgos", "seccion": "06", "molde": 12, "titulo": "3 riesgos, uno dominante: la intensidad de capital",
         "bloques": [{"tipo": "lista", "datos": {"items": ["Capex por encima del EBITDA.", "Cobertura de intereses de 1,55x.",
                                                            {"titulo": "Cartera", "texto": "133 días de cartera."}]}}]},
        {"id": "compuerta", "seccion": "06", "molde": 7, "titulo": "¿La tesis cierra? La persona decide",
         "bloques": [{"tipo": "tarjetas", "datos": {"tarjetas": [{"titulo": "Condicionar", "texto": "Seguir con las brechas como condiciones."},
                                                                 {"titulo": "Corregir", "texto": "Devolver al paso de tesis."},
                                                                 {"titulo": "Descartar", "texto": "Cerrar con este reporte."}]}}]},
    ]}


def memo_corto():
    return {"titulo": "Empresa A", "subtitulo": "Oportunidad de inversión · Maquinaria · Colombia · noviembre de 2026", "secciones": [
        {"n": "01", "titulo": "La oportunidad", "pagina": 1, "nota_de_fuente": "Fuente: EMIS. El EBITDA de 2021 no fue reportado.", "bloques": [
            {"id": "tesis", "titulo_afirmacion": "Tesis de inversión: crece en términos reales, pero no genera caja libre", "tipo": "parrafos",
             "contenido": [{"texto": "Empresa A alquila maquinaria a empresas."}, {"texto": "La entrada se ancla en el EBIT real de 2025."}]},
            {"id": "fichas", "tipo": "fichas", "contenido": [{"cifra": "6,0%", "etiqueta": "TIR senda B", "explicacion": "Entrada media"},
                                                              {"cifra": "5,05x", "etiqueta": "Deuda neta / EBIT", "explicacion": "Bandera roja"}]},
            {"id": "activo", "tipo": "tarjetas", "contenido": [{"nombre": "Renting", "rol": "Línea principal", "texto": "Contratos a tres años."}]}]},
        {"n": "04", "titulo": "Tesis y valoración", "pagina": 2, "bloques": [
            {"id": "retorno", "titulo_afirmacion": "Retorno del capital: 6,0% de TIR", "tipo": "tabla_resumen",
             "contenido": [{"columnas": ["", "Senda A", "Senda B"], "filas": [["MOIC", "1,1x", "1,3x"], ["TIR", "3,4%", "6,0%"]], "fila_resaltada": 1}]},
            {"id": "lectura", "tipo": "caja", "contenido": [{"variante": "lectura", "negrilla": "La raya.", "texto": "No hay precio que funcione."},
                                                             {"variante": "oscura", "negrilla": "Sensibilidad.", "texto": "Manda el capex."}]}]}]}


def test_a_numero():
    assert a_numero("USD 16,6 M") == 16.6 and a_numero("−21,6%") == -21.6 and a_numero("5,25x") == 5.25
    assert a_numero("1.318") == 1318 and a_numero(3.5) == 3.5 and a_numero("n.d.") is None


def test_render_largo():
    r = renderizar_memo({"memo_largo": memo_largo(), "memo_corto": memo_corto(), "empresa": "Empresa A"})
    h = r["memo_largo_html"]
    assert r["resumen"]["laminas"] == 9 and h.count('<section class="slide') == 9
    assert "@page{ size:960px 540px" in h and "--dark:#0c1f33" in h and "--gold:#b98f3a" in h     # paleta azul del skill
    assert "<polygon" in h                                              # portada de montañas
    assert "Corredor de 5,8 a 7,3x EBIT: patrimonio de 42,4 a 75,2" in h   # el texto no cambia
    assert '<tr class="res">' in h and "<rect" in h
    assert "<script>alert(1)</script>" not in h and "&lt;script&gt;" in h  # el texto del agente se escapa
    assert r["resumen"]["graficos_como_tabla"] == ["football"]           # sin dibujo todavía: sale como tabla
    assert "9,0x" in h and "11,0x" in h                                  # ...sin perder cifras
    assert '<span class="pageno">4</span>' in h and 'id="compuerta"' in h and 'class="slide dark" id="compuerta"' in h
    assert h.index('id="indice"') < h.index("La oportunidad")            # el índice lista los dividers


def test_render_corto():
    r = renderizar_memo({"memo_largo": memo_largo(), "memo_corto": memo_corto()})
    c = r["memo_corto_html"]
    assert r["resumen"]["hojas_corto"] == 2 and c.count('<section class="hoja">') == 2
    assert "size:letter" in c and "La raya." in c and 'class="caja oscura"' in c and '<tr class="res">' in c


def test_sin_corto_y_entrada_invalida():
    assert renderizar_memo({"memo_largo": memo_largo()})["memo_corto_html"] is None
    with pytest.raises(ValueError):
        renderizar_memo({"memo_largo": {"laminas": []}})


def valoracion():
    """Una valoración calculada por la Function con los datos de Empresa A y la selección ficticia de test_valoracion."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import json
    import configuracion
    import test_valoracion as tv
    from kpi_engine import calcular_todo
    from scorecard import armar_scorecard
    from tesis import evaluar_tesis, preparar_tesis
    cfg = configuracion.cargar()
    with open(os.path.join(tv.DATOS, "cifras_compactas_empresa_a.json"), encoding="utf-8") as f:
        cifras = json.load(f)
    kpis = calcular_todo({"cifras": cifras, "industria": "Maquinaria y autopartes", "kpis": []}, cfg)
    sc = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": kpis["kpis"]}, cfg)
    base = preparar_tesis({"cifras": cifras, "kpis": kpis["kpis"], "filas": sc["filas"], "metrica_ancla_plan": "EBIT",
                           "parametros": {"horizonte_anios": 4}, "pais": "Colombia"}, cfg)
    ev = evaluar_tesis({"tesis": tv._tesis_valida(), "base_tesis": base, "cifras": cifras, "intento": 2}, cfg)
    sel = tv._seleccion()
    for i, c in enumerate(sel["comparables"]["bolsa"][:3]):
        c["ejes"] = {"ventas": 900 + 700 * i, "margen_ebit": 0.22 + 0.06 * i}
    for i, c in enumerate(sel["comparables"]["transacciones"][:2]):
        c["ejes"] = {"ventas": 60 + 40 * i, "margen_ebit": 0.30 + 0.05 * i}
    calc = tv.calcular_valoracion({"cifras": cifras, "base_tesis": base, "tesis": ev["tesis"], "metrica_ancla_plan": "EBIT",
                                   "pais": "Colombia", "seleccion": sel,
                                   "investigacion": {"mercado_para_valoracion": {"inflacion_lp": {"usa": 0.02, "pais": 0.03}}}}, cfg)
    return {"seleccion": sel, "calculo": calc}


def laminas_de_valoracion():
    return [{"id": lid, "seccion": "05", "titulo": titulo, "bloques": bloques} for lid, titulo, bloques in (
        ("muestras", "Empresa A se parece a las transacciones, no a la bolsa", []),
        ("football", "Tres lecturas de mercado", [{"tipo": "grafico", "datos": {"grafico": "football", "series": []}}]),
        ("veredicto", "No hay precio que funcione con esta tesis", []),
        ("sensibilidad", "El múltiplo manda", [{"tipo": "grafico", "datos": {"grafico": "grilla", "series": []}}]))]


def test_graficos_de_valoracion():
    largo = memo_largo()
    largo["laminas"] += laminas_de_valoracion()
    val = valoracion()
    r = renderizar_memo({"memo_largo": largo, "valoracion": val})
    h = r["memo_largo_html"]
    assert r["resumen"]["graficos_de_valoracion"] == ["resumen", "muestras", "football", "veredicto", "sensibilidad"]
    assert r["resumen"]["graficos_como_tabla"] == ["football"]      # solo el de 'corredor', que no es la lámina football
    c = val["calculo"]
    from render_memo import _mult, _usd_m, fmt
    # Resumen ejecutivo: abre el memo (después del índice, antes del primer divider) y trae el valor de empresa
    # con su múltiplo, tomado de la valoración y no del texto del agente.
    assert h.index('id="indice"') < h.index('id="resumen"') < h.index('id="divider_01"')
    franja = h[h.index('class="valor-empresa"'):h.index('id="divider_01"')]
    for k in ("piso", "medio", "techo"):
        assert _usd_m(c["valor_de_empresa"][k]) in franja and f'{_mult(c["corredor"][k])}x EBIT' in franja
    assert franja.index("Valor de empresa · Piso") < franja.index("Valor de empresa · Techo")
    assert _mult(8.9) == "8,9" and _mult(14.75) == "14,75" and _mult(6.0) == "6"
    assert fmt(16612.4) == "16.612,4" and fmt(-0.5) == "−0,5" and fmt(None) == "n.d."
    assert "Comparables de bolsa" in h and "Transacciones precedentes" in h          # football
    assert f'{fmt(c["corredor"]["medio"])}x' in h and "Múltiplo máximo de entrada: inviable" in h    # recta
    base = next(x for x in c["sensibilidad"]["celdas"] if x["es_base"])
    tasa = c["marco"]["tasa_conversion_final"]["valor"]
    assert fmt(base["patrimonio"] / tasa / 1000) in h and "La celda oscura es el caso base" in h      # grilla
    assert h.count("<circle") == 2 + 6 and "Margen del target" in h    # 6 comparables con margen (+ 2 del logo de portada)
    sin = renderizar_memo({"memo_largo": largo})                    # sin valoración: como antes
    assert sin["resumen"]["graficos_de_valoracion"] == [] and "grilla" in sin["resumen"]["graficos_como_tabla"]
    assert 'class="valor-empresa"' not in sin["memo_largo_html"]     # sin valoración no hay franja, y el resumen sigue al inicio
    assert sin["memo_largo_html"].index('id="resumen"') < sin["memo_largo_html"].index('id="divider_01"')


def test_ficha_y_calidad_abren_el_anexo():
    # render 1.4: salen del cuerpo y van justo después de divider_anexo, en ese orden; el resto no se mueve.
    from render_memo import _contexto_al_anexo
    ids = lambda ls: [l["id"] for l in ls]
    cuerpo = [{"id": i} for i in ("portada", "indice", "divider_02", "portafolio", "ficha", "calidad", "trayectoria",
                                  "divider_anexo", "anexo_comparables", "anexo_traza")]
    assert ids(_contexto_al_anexo(cuerpo)) == ["portada", "indice", "divider_02", "portafolio", "trayectoria",
                                               "divider_anexo", "ficha", "calidad", "anexo_comparables", "anexo_traza"]
    sin_anexo = [{"id": i} for i in ("portada", "ficha", "calidad", "trayectoria")]
    assert ids(_contexto_al_anexo(sin_anexo)) == ids(sin_anexo)           # sin anexo se quedan donde están
    solo_una = [{"id": i} for i in ("calidad", "base", "divider_anexo")]
    assert ids(_contexto_al_anexo(solo_una)) == ["base", "divider_anexo", "calidad"]


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else "."
    largo_muestra = memo_largo()
    largo_muestra["laminas"] += laminas_de_valoracion()
    salida = renderizar_memo({"memo_largo": largo_muestra, "memo_corto": memo_corto(), "empresa": "Empresa A",
                              "valoracion": valoracion()})
    for nombre in ("memo_largo", "memo_corto"):
        with open(os.path.join(destino, nombre + ".html"), "w", encoding="utf-8") as f:
            f.write(salida[nombre + "_html"])
    print(salida["resumen"])


def test_lamina_de_multiplos_la_dibuja_la_function():
    # render 1.2: la tabla sale de calculo.tabla_multiplos; la tabla que transcriba el agente no se repite.
    from render_memo import html_memo_largo
    val = {"calculo": {"tabla_multiplos": {"anio": 2024, "minimo_muestra": 3, "filas": [
        {"multiplo": "EV / EBITDA", "clave": "ev_sobre_ebitda", "es_ancla": True, "no_significativo": False,
         "target": {"piso": 6.5, "medio": 8.9, "techo": 14.75},
         "comparables": {"bolsa": {"n": 3, "p25": 11.35, "mediana": 13.0, "p75": 17.55},
                         "transacciones": {"n": 1, "p25": 9.5, "mediana": 9.5, "p75": 9.5}}},
        {"multiplo": "Patrimonio / utilidad neta", "clave": "patrimonio_sobre_utilidad_neta", "es_ancla": False,
         "no_significativo": True, "target": {"piso": None, "medio": None, "techo": None}, "comparables": None}]}}}
    lamina = {"id": "multiplos", "titulo": "El precio cae en el rango bajo de las transacciones",
              "bloques": [{"tipo": "tabla", "datos": {"columnas": ["copia del agente"], "filas": [["x"]]}}]}
    html, _, _ = html_memo_largo({"laminas": [lamina]}, "Prueba", val)
    assert "EV / EBITDA · ancla" in html and "8,9x" in html
    assert "indicativo" in html and "no significativo" in html
    assert "copia del agente" not in html


# ------------------------------------------------------------- 2026-12-03 (render 1.5)

def test_el_cuerpo_no_se_pinta_fuera_y_hay_continuacion():
    r = renderizar_memo({"memo_largo": memo_largo(), "memo_corto": memo_corto(), "empresa": "Empresa A"})
    h = r["memo_largo_html"]
    assert r["version_render"] == "1.6"
    assert ".body-center{ overflow:hidden;" in h                      # nada se pinta sobre la fuente ni el pie
    assert "function partir(" in h and "data-continuacion" in h and "function numerar(" in h
    assert 'data-pag="divider_01"' in h                               # el índice se renumera si hay continuación
    assert '<h1 class="title">' in h and '<h1 class="title larga">' not in h
    largo = memo_largo()
    largo["laminas"][3]["titulo"] = ("Los ingresos crecen 9,4% real al año, pero la inversión en flota se lleva "
                                     "toda la caja que genera")
    assert '<h1 class="title larga">' in renderizar_memo({"memo_largo": largo})["memo_largo_html"]


def test_memo_intermedio_es_una_seleccion_del_largo():
    r = renderizar_memo({"memo_largo": memo_largo(), "memo_corto": memo_corto(), "empresa": "Empresa A"})
    h = r["memo_intermedio_html"]
    # portada, contexto y las cinco láminas de la lista que trae este memo, en el orden de la lista
    assert r["resumen"]["laminas_intermedio"] == 7 and h.count('<section class="slide') == 7
    orden = [h.index(f'id="{i}"') for i in ("contexto", "resumen", "trayectoria", "puente", "corredor", "riesgos")]
    assert orden == sorted(orden)
    assert 'id="compuerta"' not in h and 'id="divider_01"' not in h and 'id="indice"' not in h
    assert "base" in r["resumen"]["intermedio_sin"] and "resumen" not in r["resumen"]["intermedio_sin"]
    assert "<title>Resumen ejecutivo · Empresa A</title>" in h and "Resumen ejecutivo · Confidencial" in h
    assert "Corredor de 5,8 a 7,3x EBIT: patrimonio de 42,4 a 75,2" in h          # el texto no cambia
    assert "Detalle en el memo largo, sección 01 (La oportunidad)." in h
    assert 'data-pag="resumen"' in h and "Este resumen reúne 5 de las 9 láminas" in h
    assert '<span class="pageno">3</span>' in h


def test_memo_intermedio_sin_laminas_de_la_lista():
    r = renderizar_memo({"memo_largo": {"laminas": [{"id": "anexo_tasas", "titulo": "Tasas"}]}})
    assert r["memo_intermedio_html"] is None and r["resumen"]["laminas_intermedio"] == 0


# ------------------------------------------------------------- 2026-12-03 (render 1.6)

def test_las_etiquetas_del_eje_van_en_lineas_y_no_pierden_texto():
    from render_memo import _lineas
    larga = "Mantenimiento predictivo (no probada, transformación)"
    lineas, tamano = _lineas(larga, 112)
    assert 1 < len(lineas) <= 3 and " ".join(lineas) == larga             # se parte por palabras, sin quitar nada
    assert _lineas("EBIT 2025", 112) == (["EBIT 2025"], 8.5)
    muchas, chico = _lineas("uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece", 40)
    assert len(muchas) == 3 and " ".join(muchas).split() == "uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece".split()
    assert 6.0 <= chico < 8.5                                              # no cabe en tres líneas: baja la letra
    largo = memo_largo()
    puntos = largo["laminas"][5]["bloques"][0]["datos"]["series"][0]["puntos"]
    puntos[2]["x"] = larga
    h = renderizar_memo({"memo_largo": largo})["memo_largo_html"]
    assert "<tspan" in h and "Mantenimiento predictivo" in h and "transformación)" in h
    assert 'viewBox="0 0 856 200"' in h                                    # trayectoria: etiquetas de una línea
    assert 'viewBox="0 0 856 2' in h and any(f'viewBox="0 0 856 {a}"' in h for a in (210, 220))   # puente: más pie


def test_la_recta_une_los_rotulos_que_quedarian_montados():
    from render_memo import _etiquetas_de_la_recta
    juntas = _etiquetas_de_la_recta([(200.0, "piso", "6,1x"), (203.0, "medio", "6,1x"), (700.0, "techo", "7,9x")])
    assert [(n, v) for _, n, v in juntas] == [("Piso y medio", "6,1x"), ("Techo", "7,9x")]
    distintas = _etiquetas_de_la_recta([(200.0, "piso", "6,0x"), (215.0, "medio", "6,2x"), (700.0, "techo", "7,9x")])
    assert distintas[0][1:] == ("Piso y medio", "6,0x a 6,2x")
    tres = _etiquetas_de_la_recta([(400.0, "piso", "5x"), (410.0, "medio", "5x"), (420.0, "techo", "5x")])
    assert [(n, v) for _, n, v in tres] == [("Piso, medio y techo", "5x")]
    separadas = _etiquetas_de_la_recta([(100.0, "piso", "4,5x"), (400.0, "medio", "5,3x"), (700.0, "techo", "6,0x")])
    assert [n for _, n, _ in separadas] == ["Piso", "Medio", "Techo"]


def test_los_nombres_del_mapa_no_caen_sobre_otro_texto():
    from render_memo import _donde_cabe, _se_cruzan
    alto, ocupadas = 196, [(300, 11, 420, 23)]                 # rótulo de la línea del medio, arriba
    burbujas = [(330.0, 40.0, 10.0, "Vamos Locação (VAMO3) · 5,4x"), (345.0, 44.0, 9.0, "Movida Participações · 5,9x")]
    for cx, cy, r, _ in burbujas:
        ocupadas.append((cx - r, cy - r, cx + r, cy + r))
    puestas = []
    for cx, cy, r, nombre in burbujas:
        caja = _donde_cabe(cx, cy, r, nombre, ocupadas, alto)[3]
        propia = (cx - r, cy - r, cx + r, cy + r)
        assert not any(_se_cruzan(caja, o) for o in ocupadas if o != propia), (nombre, caja)
        ocupadas.append(caja)
        puestas.append(caja)
    assert not _se_cruzan(*puestas)
    # pegada al borde derecho: el nombre no se sale del gráfico
    x, _, ancla, caja = _donde_cabe(830.0, 100.0, 8.0, "Localiza Rent a Car (RENT3) · 10,5x", [], alto)
    assert caja[2] <= 836 and caja[0] >= 50
