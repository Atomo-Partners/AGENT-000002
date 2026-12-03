"""Pruebas de la auditoría del memo (ruta auditar_memo). Correr con:  python -m pytest -q"""
import copy
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from memo import LAMINAS_OBLIGATORIAS, _coincide, _numeros, auditar_memo, resolver  # noqa: E402

FUENTES = {
    "valoracion": {"calculo": {"corredor": {"medio": 5.25, "piso": 4.5},
                               "valor_de_empresa": {"medio": {"usd": 16612.4}},
                               "retorno": {"senda_B": {"medio": {"tir": 0.1532}}}}},
    "tesis": {"palancas": [{"id": "P1", "cuantificacion": {"delta": 1318.2}}, {"id": "P2", "cuantificacion": {"delta": 400}}]},
    "kpis_calculados": {"kpis": [{"indicador_id": "margen_metrica_ancla", "valor_serie": 37.2}]},
    "investigacion": {"ficha": {"empleados": "352 (2024)"}},
}


def _largo():
    return {"laminas": [
        {"id": "corredor", "seccion": "05", "molde": 13, "titulo": "El rango de 4,5 a 5,25x EBIT deja USD 16,6 M en el valor central",
         "subtitulo": "Múltiplos de la muestra de referencia", "bloques": [{"tipo": "cifra", "datos": {"valor": "5,25x"}}],
         "fuente": "EMIS Business Report", "refs": ["retorno"],
         "cifras_usadas": [{"texto": "4,5x", "origen": "valoracion.calculo.corredor.piso"},
                           {"texto": "5,25x", "origen": "valoracion.calculo.corredor.medio"},
                           {"texto": "USD 16,6 M", "origen": "valoracion.calculo.valor_de_empresa.medio.usd"}]},
        {"id": "retorno", "seccion": "05", "molde": 12, "titulo": "Con el plan, el retorno es 15,3% en 4 años",
         "bloques": [{"tipo": "lista", "datos": {"items": ["P1 aporta 1.318", "Margen de 37,2% en 2025"]}}],
         "cifras_usadas": [{"texto": "15,3%", "origen": "valoracion.calculo.retorno.senda_B.medio.tir"},
                           {"texto": "1.318", "origen": "tesis.palancas[P1].cuantificacion.delta"},
                           {"texto": "37,2%", "origen": "kpis_calculados.kpis[margen_metrica_ancla].valor_serie"}]},
    ], "laminas_omitidas": [{"id": i, "por_que": "fuera de la prueba"} for i in LAMINAS_OBLIGATORIAS]}


def _corto():
    return {"titulo": "Empresa A", "secciones": [{"n": "01", "bloques": [
        {"id": "tesis", "titulo_afirmacion": "Entrada anclada en 5,25x EBIT", "tipo": "parrafos",
         "contenido": ["TIR de 15,3% en la senda B media."],
         "cifras_usadas": [{"texto": "5,25x", "origen": "valoracion.calculo.corredor.medio"},
                           {"texto": "15,3%", "origen": "valoracion.calculo.retorno.senda_B.medio.tir"}]}],
        "nota_de_fuente": "Fuente: EMIS."}],
        "refs_al_largo": [{"bloque": "tesis", "lamina": "corredor"}]}


def _auditar(largo=None, corto=None):
    return auditar_memo({"memo_largo": largo or _largo(), "memo_corto": corto or _corto(), "fuentes": FUENTES})


def test_utilidades():
    assert _numeros("USD 16,6 M y −21,6% en 2025; 1.318 y 5,25x") == ["16,6", "-21,6", "2025", "1.318", "5,25"]
    assert resolver(FUENTES, "tesis.palancas[P2].cuantificacion.delta") == (True, 400)
    assert resolver(FUENTES, "tesis.palancas[1].cuantificacion.delta") == (True, 400)
    assert resolver(FUENTES, "tesis.palancas[P9].cuantificacion.delta")[0] is False
    assert _coincide("15,3%", 0.1532) is True          # fracción a porcentaje
    assert _coincide("USD 16,6 M", 16612.4) is True     # miles a millones
    assert _coincide("USD 17,1 M", 16612.4) is False
    assert _coincide("352 empleados", "352 (2024)") is True
    assert _coincide("ver detalle", 5.0) is None        # sin cifra: no hay qué comparar


def test_memo_limpio():
    r = _auditar()
    assert r["estado"] == "sin_hallazgos", r["hallazgos"]
    assert r["resumen"]["laminas"] == 2 and r["resumen"]["bloques_corto"] == 1
    assert r["resumen"]["cifras_verificadas_contra_la_fuente"] == 8


@pytest.mark.parametrize("cambio, codigo", [
    (lambda l, c: l["laminas"][0]["cifras_usadas"][1].update(origen="valoracion.calculo.corredor.techo"), "ORIGEN_INEXISTENTE"),
    (lambda l, c: l["laminas"][0]["cifras_usadas"][2].update(texto="USD 18,0 M"), "CIFRA_NO_COINCIDE"),
    (lambda l, c: l["laminas"][1]["bloques"][0]["datos"]["items"].append("La deuda neta es 3,4x"), "NUMERO_SIN_ORIGEN"),
    (lambda l, c: c["secciones"][0]["bloques"][0]["cifras_usadas"][1].update(texto="15,0%"), "CIFRA_NO_COINCIDE"),
    (lambda l, c: c["secciones"][0]["bloques"][0]["cifras_usadas"][1].update(texto="15%"), "CIFRA_DISTINTA_ENTRE_PARTES"),
    (lambda l, c: l["laminas"][0].update(titulo="x" * 111), "TOPE_DE_LONGITUD"),
    (lambda l, c: l["laminas"][1].update(titulo="El plan captura el premio con palancas sin brecha"), "TITULO_CON_JERGA"),
    (lambda l, c: l["laminas"][0].update(subtitulo="calificaciones por debajo de grado de inversión en Fitch y…"), "TEXTO_TRUNCADO"),
    (lambda l, c: l["laminas"][0].update(refs=["no_existe"]), "REFERENCIA_ROTA"),
    (lambda l, c: l["laminas"][1].update(titulo="EL RETORNO"), "TITULO_EN_MAYUSCULAS"),
    (lambda l, c: c["secciones"][0]["bloques"][0]["contenido"].append("Átomo lo revisa"), "TIPOGRAFIA"),
])
def test_hallazgos(cambio, codigo):
    largo, corto = copy.deepcopy(_largo()), copy.deepcopy(_corto())
    cambio(largo, corto)
    r = _auditar(largo, corto)
    assert r["estado"] == "con_hallazgos" and codigo in r["resumen"]["por_codigo"], r["hallazgos"]


def test_conteos_y_anios_no_exigen_origen():
    largo = _largo()
    largo["laminas"][1]["bloques"][0]["datos"]["items"].append("De 6 palancas, 4 son de recuperación desde 2023")
    assert _auditar(largo)["estado"] == "sin_hallazgos"


def test_entradas_invalidas():
    with pytest.raises(ValueError):
        auditar_memo({"memo_largo": _largo(), "fuentes": {}})
    with pytest.raises(ValueError):
        auditar_memo({"memo_largo": {"laminas": []}, "fuentes": FUENTES})


# ------------------------------------------------------------- 2026-12-01 (auditoría 1.1)

def test_memo_cortado_sin_declarar_omisiones():
    largo = _largo()
    largo["laminas_omitidas"] = []
    r = _auditar(largo)
    assert r["resumen"]["por_codigo"]["SECCION_FALTANTE"] == len(LAMINAS_OBLIGATORIAS)


def test_fechas_direcciones_e_ids_no_son_cifras():
    largo = _largo()
    largo["laminas"][1]["bloques"][0]["datos"]["items"] += [
        "EMIS Business Report (2026-11-26), corrida 20261130-154558",
        "Constituida el 9 de junio de 1990 en la Carrera 1 2-3",
        "Protector SPF 25, NIT 900.000.003",
    ]
    assert _auditar(largo)["estado"] == "sin_hallazgos"


def test_coincide_con_textos_de_la_fuente():
    assert _coincide("−34,0%", "179.055 m³; -34,0%") is True              # cualquier cifra del texto de origen
    assert _coincide("2025: 4.052,71", 4052.71) is True                   # el año delante no es la cifra
    assert _coincide("COP 5.000.000.000", "COP 5,000,000,000 (2024)") is True   # separadores en inglés
    assert _coincide("3.7", 3.7) is True                                  # una versión escrita tal cual
    assert _coincide("5,25x", 52.5) is False                              # un múltiplo no cambia de escala


def test_origen_con_indice_por_punto_y_por_nombre():
    fuentes = {"kpis": [{"indicador_id": "m", "serie": [{"anio": 2024, "valor": 0.065}]}],
               "tesis": {"palancas": [{"id": "P1", "parametros": [{"nombre": "pct_captura", "valor": 0.4}]}]}}
    assert resolver(fuentes, "kpis[m].serie.0.valor") == (True, 0.065)
    assert resolver(fuentes, "tesis.palancas[P1].parametros[pct_captura].valor") == (True, 0.4)


# ------------------------------------------------------------- 2026-12-01 (auditoría 1.2, estilo)

def test_estilo_senala_texto_de_ia_y_titulos_de_remate():
    largo = _largo()
    largo["laminas"][1]["bloques"][0]["datos"]["items"].append("Es crucial: no es solo margen — es caja")
    largo["laminas"][1]["titulo"] = "Retorno: 15,3% con el plan"
    r = _auditar(largo)
    detalles = [h["detalle"] for h in r["hallazgos"] if h["codigo"] == "ESTILO"]
    assert any("crucial" in d for d in detalles)
    assert any("guion largo" in d for d in detalles)
    assert any("no es solo" in d for d in detalles)
    assert any("tema: remate" in d for d in detalles)


def test_estilo_no_marca_texto_profesional_ni_la_portada():
    largo = _largo()
    largo["laminas"].insert(0, {"id": "portada", "titulo": "Empresa A: renting de maquinaria con caja tensa",
                                "bloques": [], "cifras_usadas": []})
    largo["laminas"][2]["bloques"][0]["datos"]["items"].append("El margen bajó entre 2023 y 2025 porque subió el gasto")
    r = _auditar(largo)
    assert "ESTILO" not in r["resumen"]["por_codigo"], r["hallazgos"]


def test_origen_por_clave_de_la_tabla_de_multiplos():
    fuentes = {"valoracion": {"calculo": {"tabla_multiplos": {"filas": [
        {"clave": "ev_sobre_ebitda", "target": {"medio": 8.9}}]}}}}
    assert resolver(fuentes, "valoracion.calculo.tabla_multiplos.filas[ev_sobre_ebitda].target.medio") == (True, 8.9)


# ------------------------------------------------------------- 2026-12-03 (auditoría 1.4)

def test_lamina_sobrecargada_segun_el_tipo():
    from memo import presupuesto_del_cuerpo
    tabla = {"id": "riesgos", "bloques": [{"tipo": "tabla", "datos": {"filas": [["a" * 600, "b" * 600]]}}]}
    assert presupuesto_del_cuerpo(tabla) == (1200, 1100, "solo_tabla")
    grafico = {"id": "trayectoria", "bloques": [{"tipo": "grafico", "datos": {"notas": "n" * 900}}],
               "banner": {"texto": "x" * 400}}
    assert presupuesto_del_cuerpo(grafico) == (400, 450, "con_grafico")                    # el gráfico no cuenta
    assert presupuesto_del_cuerpo({"id": "muestras", "bloques": []})[2] == "con_grafico"   # lo dibuja el render
    assert presupuesto_del_cuerpo({"id": "resumen", "bloques": []})[1] == 2000             # ocupa dos láminas
    assert presupuesto_del_cuerpo({"id": "divider_01"}) is None and presupuesto_del_cuerpo({"id": "portada"}) is None
    largo = _largo()
    largo["laminas"][1]["bloques"][0]["datos"]["items"].append("sin cifras " * 100)
    r = _auditar(largo)
    assert r["resumen"]["por_codigo"] == {"LAMINA_SOBRECARGADA": 1}, r["hallazgos"]


def test_topes_de_subtitulo_y_fuente():
    largo = _largo()
    largo["laminas"][0].update(subtitulo="s" * 161, fuente="f" * 191)
    r = _auditar(largo)
    assert r["resumen"]["por_codigo"] == {"TOPE_DE_LONGITUD": 2}, r["hallazgos"]
    largo["laminas"][0].update(subtitulo="s" * 160, fuente="f" * 190)
    assert _auditar(largo)["estado"] == "sin_hallazgos"
