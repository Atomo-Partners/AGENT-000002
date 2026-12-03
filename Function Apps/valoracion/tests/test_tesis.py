"""Pruebas de tesis y palancas (rutas preparar_tesis y evaluar_tesis). Correr con:  python -m pytest -q

Empresa A (reporte EMIS anonimizado, 2021-2025): el plan elige EBIT. Margen EBIT 2025 = 37,2 %; mejor margen propio 44,6 % (2023).
La tesis de ejemplo es ficticia: sirve para ejercitar el contrato, no es una tesis real.
"""
import copy
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import configuracion  # noqa: E402
from kpi_engine import calcular_todo  # noqa: E402
from scorecard import armar_scorecard  # noqa: E402
from tesis import evaluar_tesis, preparar_tesis  # noqa: E402

DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "analisis", "tests", "datos")


@pytest.fixture(scope="module")
def cfg():
    return configuracion.cargar()


@pytest.fixture(scope="module")
def empresa_a():
    with open(os.path.join(DATOS, "cifras_compactas_empresa_a.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def contexto(cfg, empresa_a):
    kpis = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": []}, cfg)
    sc = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": kpis["kpis"]}, cfg)
    base = preparar_tesis({"cifras": empresa_a, "kpis": kpis["kpis"], "filas": sc["filas"], "metrica_ancla_plan": "EBIT",
                           "metrica_ancla_kpis": kpis["metrica_ancla"],
                           "parametros": {"horizonte_anios": 4, "retorno_minimo": "15%", "origen": "supuesto"},
                           "pais": "Colombia"}, cfg)
    return kpis, sc, base


def _tesis_valida():
    return {
        "version": "1.0",
        "base": {"metrica_ancla": "EBIT"},
        "brechas": [
            {"id": "G1", "indicador_id": "margen_metrica_ancla",
             "referente": {"tipo": "mejor_anio_propio", "nivel": 0.446, "anio": "2023", "fuente": "serie propia"},
             "tipo_de_brecha": "nivel_propio_anterior",
             "tamano": {"concepto_base": "net_sales_revenue", "anio_base": "2025",
                        "formula_calculo": "{net_sales_revenue} * ([margen_ref] - [margen_hoy])",
                        "parametros": [{"nombre": "margen_ref", "valor": 0.4459}, {"nombre": "margen_hoy", "valor": 0.372}],
                        "valor": None}},
        ],
        "familias_evaluadas": [
            {"familia": "Utilización o precio", "aplica": True},
            {"familia": "Disciplina de gasto", "aplica": True},
            {"familia": "Mezcla y crecimiento", "aplica": False, "por_que_no_aplica": "una sola línea"},
            {"familia": "Transformación de operaciones", "aplica": True},
        ],
        "palancas": [
            {"id": "P1", "nombre": "Volver al margen de 2023", "familia": "Disciplina de gasto",
             "cierra": [{"brecha": "G1", "pct_capturado": 0.6}], "origen": {"indicador_id": "margen_metrica_ancla", "anio": "2025"},
             "cuantificacion": {"formula_calculo": "{net_sales_revenue} * ([margen_ref] - [margen_hoy]) * [captura]",
                                "parametros": [{"nombre": "margen_ref", "valor": 0.4459},
                                               {"nombre": "margen_hoy", "valor": 0.372},
                                               {"nombre": "captura", "valor": 0.6}], "delta": None},
             "iniciativas": [{"iniciativa": "a", "peso": 0.5}, {"iniciativa": "b", "peso": 0.5}],
             "madurez": "PROBADA", "tiempo_a_maduracion_meses": 12, "exige": {"inversion": ""}},
            {"id": "P2", "nombre": "Mantenimiento predictivo", "familia": "Transformación de operaciones",
             "cierra": [{"brecha": "G1", "pct_capturado": 0.3}], "origen": {"indicador_id": "margen_metrica_ancla", "anio": "2025"},
             "cuantificacion": {"formula_calculo": "{net_sales_revenue} * ([margen_ref] - [margen_hoy]) * [captura]",
                                "parametros": {"margen_ref": 0.4459, "margen_hoy": 0.372, "captura": 0.3}, "delta": None},
             "iniciativas": [{"iniciativa": "a", "peso": 1}],
             "madurez": "NO PROBADA · TRANSFORMACIÓN", "tiempo_a_maduracion_meses": 24,
             "no_doble_conteo": "P1 recupera gasto, P2 reduce mantenimiento"},
            {"id": "P3", "nombre": "Tarifa indexada", "familia": "Utilización o precio",
             "cierra": [{"brecha": "G1", "pct_capturado": 0.1}], "origen": {"indicador_id": "rotacion_activos", "anio": "2025"},
             "cuantificacion": {"formula_calculo": "{net_sales_revenue} * [alza] * [margen_hoy]",
                                "parametros": [{"nombre": "alza", "valor": 0.02}, {"nombre": "margen_hoy", "valor": 0.372}]},
             "iniciativas": [{"iniciativa": "a", "peso": 60}, {"iniciativa": "b", "peso": 40}],
             "madurez": "NO PROBADA · RECUPERACIÓN", "tiempo_a_maduracion_meses": 6, "exige": {"inversion": "ninguna"}},
        ],
        "palancas_fuera_del_puente": [
            {"id": "F1", "nombre": "Amortizar deuda con la caja operativa", "origen": {"indicador": "cobertura_intereses"},
             "opera_sobre": "deuda_neta", "formula_calculo": "{net_cash_flow_operating} * [pct_caja]",
             "parametros": [{"nombre": "pct_caja", "valor": 0.3}]},
        ],
        "puente": {"orden": [{"palanca": "P1", "aplicado_sobre": "base_original"},
                             {"palanca": "P2", "aplicado_sobre": "base_original"},
                             {"palanca": "P3", "aplicado_sobre": "base_original"}],
                   "ventas_implicitas_anio_n": {"formula_calculo": "{net_sales_revenue} * [factor]",
                                                "parametros": [{"nombre": "factor", "valor": 1.1}]},
                   "veredicto": "recupera"},
        "sendas": [{"senda": "A_continuidad", "tasas_anuales": {"bajo": 0.0, "medio": 0.02, "alto": 0.04}},
                   {"senda": "B_tesis_de_valor", "tasas_anuales": {"bajo": 0.03, "medio": 0.0565, "alto": 0.08}}],
        "entrega_a_valoracion": {"lectura_honesta": "x", "plan_en_una_frase": "y"},
    }


def test_preparar_tesis_base_en_ancla_del_plan(contexto):
    _, _, base = contexto
    b = base["base"]
    assert b["metrica_ancla"] == "EBIT" and b["anio_base"] == 2025 and b["anio_n"] == 2029
    assert b["valor_ancla"] == pytest.approx(39745.64, abs=0.01)
    assert b["margen_ancla"] == pytest.approx(0.372, abs=1e-3)
    mm = base["serie_ancla"]["mejor_margen"]
    assert mm["anio"] == 2023 and mm["valor"] == pytest.approx(0.4459, abs=1e-3)
    assert "administrative_expenses" in base["conceptos_negativos"]
    assert any("EBITDA" in a and "EBIT" in a for a in base["advertencias"])   # ancla del catálogo vs. la del plan


def test_continuidad_en_pesos(contexto, empresa_a):
    """EBIT 2022 -> 2025 llevado a pesos con la tasa de resultados de cada año y deflactado con el IPC a
    diciembre (9,28 %, 5,20 %, 5,10 %): 4,37 % real anual. En USD daría 6,08 %."""
    _, _, base = contexto
    e, t = empresa_a["estados"]["operating_profit"], empresa_a["tasas"]
    razon = (e["2025"] * t["2025"]["resultados"]) / (e["2022"] * t["2022"]["resultados"])
    esperado = (razon / (1.0928 * 1.052 * 1.051)) ** (1 / 3) - 1
    c = base["continuidad"]
    assert c["crecimiento_real_ancla_anual"] == pytest.approx(esperado, abs=1e-5)
    assert c["crecimiento_real_ancla_anual"] == pytest.approx(0.0437, abs=1e-3)
    assert c["moneda_crecimiento"] == "local"


def test_preparar_tesis_convierte_unidades(contexto):
    _, _, base = contexto
    r = {x["indicador_id"]: x for x in base["referentes"]}
    m = r["margen_metrica_ancla"]                              # 67,1 en el motor -> 0,671 para el agente
    assert m["unidad_entregada"] == "fraccion" and m["valor_hoy"] == pytest.approx(0.671, abs=1e-3)
    assert all(p["valor"] is None or abs(p["valor"]) < 1.5 for p in m["serie"])
    assert m["mejor_anio_propio"]["anio"] == 2022              # mayor es mejor: el margen EBITDA más alto
    assert r["cobertura_intereses"]["unidad_entregada"] != "fraccion"     # múltiplos sin convertir
    c = r["crecimiento_real"]
    assert c["valor_hoy"] < 1 and "crecimiento real" in c["nota_serie"]   # serie anual de crecimiento, no niveles


def test_tesis_valida_se_evalua(cfg, empresa_a, contexto):
    _, sc, base = contexto
    out = evaluar_tesis({"tesis": _tesis_valida(), "base_tesis": base, "cifras": empresa_a, "scorecard": sc,
                         "intento": 1}, cfg)
    ev, t = out["evaluacion"], out["tesis"]
    assert ev["estado"] == "evaluada" and ev["pendientes"] == [] and ev["motivo_reintento"] == ""
    g1 = t["brechas"][0]["tamano"]["valor"]
    assert g1 == pytest.approx(106855.88 * (0.4459 - 0.372), abs=0.5)
    p = {x["id"]: x for x in t["palancas"]}
    assert p["P1"]["cuantificacion"]["delta"] == pytest.approx(g1 * 0.6, abs=0.5)
    assert p["P3"]["iniciativas"][0]["aporte"] == pytest.approx(p["P3"]["cuantificacion"]["delta"] * 0.6, abs=0.05)
    assert t["puente"]["cierra_aritmeticamente"] is True
    assert t["puente"]["punto_de_partida"] == pytest.approx(39745.64, abs=0.01)
    assert t["madurez_agregada"]["palancas_transformacion"] == ["P2"]
    assert t["palancas_fuera_del_puente"][0]["magnitud"] == pytest.approx(68659.96 * 0.3, abs=0.5)
    assert len(t["sendas"][0]["trayectoria"]["medio"]) == 4
    assert ev["evidencia"] in ("solida", "especulativa")
    codigos = {c["codigo"] for c in ev["advertencias_conceptuales"]}
    assert "USD_CONSTANTES" in codigos
    assert "INVERSION_NO_DECLARADA" not in codigos           # P3 (utilización) sí declara su inversión
    assert "INTENSIDAD_DE_CAPITAL" in codigos                # Empresa A compró equipos por ~95 % de sus ventas
    aj = out["lecturas_function"]["senda_B_ajustada"]
    assert aj["bajo"]["trayectoria"][-1]["valor"] <= aj["medio"]["trayectoria"][-1]["valor"] <= aj["alto"]["trayectoria"][-1]["valor"]


def test_pendientes_disparan_reintento_con_motivo(cfg, empresa_a, contexto):
    _, sc, base = contexto
    t = _tesis_valida()
    t["palancas"][1]["cuantificacion"]["formula_calculo"] = "{gasto_sga} * [captura]"      # concepto inexistente
    t["palancas"][0]["cierra"][0]["pct_capturado"] = 0.9                                     # G1 al 130 %
    t["palancas"][0]["iniciativas"][0]["peso"] = 0.7                                          # pesos 1,2
    t["familias_evaluadas"] = t["familias_evaluadas"][:3]                                    # falta transformación
    out = evaluar_tesis({"tesis": t, "base_tesis": base, "cifras": empresa_a, "scorecard": sc, "intento": 1,
                         "max_intentos": 2}, cfg)
    ev = out["evaluacion"]
    assert ev["estado"] == "con_pendientes"
    codigos = {p["codigo"] for p in ev["pendientes"]}
    assert {"FORMULA_PALANCA", "CAPTURA", "INICIATIVAS", "FAMILIA"} <= codigos
    assert "intento 2 de 2" in ev["motivo_reintento"] and "gasto_sga" in ev["motivo_reintento"]
    assert all(p["regla_del_prompt"] and p["que_corregir"] for p in ev["pendientes"])
    # Último intento: no se vuelve a reintentar; los pendientes pasan a brechas materiales.
    final = evaluar_tesis({"tesis": t, "base_tesis": base, "cifras": empresa_a, "scorecard": sc, "intento": 2,
                           "max_intentos": 2}, cfg)["evaluacion"]
    assert final["estado"] == "evaluada" and final["evidencia"] == "insuficiente"
    assert any(m["tipo"] == "pendiente_sin_resolver" for m in final["brechas_materiales"])


def test_supera_el_pico_lo_marca_la_function_sin_reintento(cfg, empresa_a, contexto):
    # Prompt v1.2: el veredicto lo pone la Function; superar el pico no es pendiente del paso A (lo revisa el
    # paso B o, sin él, una persona). La comparación por nivel desapareció.
    _, sc, base = contexto
    t = _tesis_valida()
    out = evaluar_tesis({"tesis": t, "base_tesis": base, "cifras": empresa_a, "scorecard": sc, "intento": 1}, cfg)
    assert out["tesis"]["puente"]["veredicto"] == "recupera"
    assert not any("mejor nivel" in a for a in out["evaluacion"]["advertencias"])
    t["puente"]["ventas_implicitas_anio_n"]["parametros"] = [{"nombre": "factor", "valor": 0.5}]   # margen > pico
    out = evaluar_tesis({"tesis": t, "base_tesis": base, "cifras": empresa_a, "scorecard": sc, "intento": 1}, cfg)
    ev = out["evaluacion"]
    assert out["tesis"]["puente"]["veredicto"] == "supera_el_pico"
    assert not any(p["codigo"] == "SUPERA_PICO" for p in ev["pendientes"]) and ev["estado"] == "evaluada"
    assert any(m["tipo"] == "supera_pico" for m in ev["brechas_materiales"])


def _tesis_v12():
    """Tesis con la forma del prompt v1.2: clases, donde_cae, capa adicional y continuidad declarada."""
    t = _tesis_valida()
    t["version_prompt"] = "tesis v1.2 · 2026-11-27"
    t["brechas"][0]["donde_cae"] = "resultado"
    t["brechas"].append(
        {"id": "G2", "indicador_id": "dias_cartera", "donde_cae": "caja",
         "referente": {"tipo": "mejor_anio_propio", "anio": "2022"},
         "tamano": {"formula_calculo": "{net_sales_revenue} * [dias] / 365", "parametros": {"dias": 10}}})
    for p in t["palancas"]:
        p["clase"] = "recuperacion"
    t["palancas"].append(
        {"id": "P4", "nombre": "Medir el gasto comercial por canal", "familia": "Transformación de operaciones",
         "clase": "mecanismo", "cierra": [], "origen": {"indicador_id": "", "anio": "", "lectura": ""},
         "hecho_que_la_soporta": {"dato": "El gasto de ventas creció más que las ventas 2023-2025", "anio_o_fuente": "EMIS"},
         "cuantificacion": {"tipo": "mecanismo", "formula_calculo": "-{administrative_expenses} * [pct_reasignado] * [rendimiento]",
                            "parametros": [{"nombre": "pct_reasignado", "valor": 0.1}, {"nombre": "rendimiento", "valor": 0.5}]},
         "iniciativas": [{"iniciativa": "a", "peso": 1}],
         "madurez": "PROBADA", "tiempo_a_maduracion_meses": 18})
    t["puente"]["orden"].append({"palanca": "P4", "aplicado_sobre": "base_original"})
    t["capa_adicional"] = [
        {"id": "K1", "nombre": "Venezuela", "llaves_de_ejercicio": ["licencia", "socio local"],
         "cuantificacion": {"formula_calculo": "{net_sales_revenue} * [pct_nuevo_mercado] * [margen]",
                            "parametros": {"pct_nuevo_mercado": 0.05, "margen": 0.3}}}]
    t["sendas"][0]["continuidad"] = {"tasa_function": 0.0437, "tasa_propia": 0.02, "razon_de_la_diferencia": "ventana"}
    return t


def test_prompt_v12_se_acepta_sin_reintento(cfg, empresa_a, contexto):
    _, sc, base = contexto
    t = _tesis_v12()
    out = evaluar_tesis({"tesis": t, "base_tesis": base, "cifras": empresa_a, "scorecard": sc, "intento": 1,
                         "rango_de_palancas": [4, 6]}, cfg)
    ev, res = out["evaluacion"], out["tesis"]
    assert ev["pendientes"] == [] and ev["estado"] == "evaluada"
    # El premio suma solo la brecha que cae en el resultado; la de caja va aparte.
    g1, g2 = res["brechas"][0]["tamano"]["valor"], res["brechas"][1]["tamano"]["valor"]
    assert res["premio_maximo_teorico"] == pytest.approx(g1, abs=0.01)
    assert ev["resumen"]["brechas_fuera_del_resultado"]["caja"] == pytest.approx(g2, abs=0.01)
    # Mecanismo: sin origen en kpis y con cierra vacío no es pendiente; PROBADA se reclasifica.
    p4 = {p["id"]: p for p in res["palancas"]}["P4"]
    assert p4["cuantificacion"]["delta"] > 0 and p4["madurez_verificada"] == "TRANSFORMACION"
    assert ev["resumen"]["palancas_por_clase"] == {"recuperacion": 3, "mecanismo": 1}
    # Capa adicional: se cuantifica y no entra al puente.
    k1 = res["capa_adicional"][0]["cuantificacion"]["delta"]
    assert k1 == pytest.approx(106855.88 * 0.05 * 0.3, abs=0.5) and ev["resumen"]["capa_adicional_delta"] == k1
    assert res["puente"]["punto_de_llegada"] == pytest.approx(
        39745.64 + sum(p["cuantificacion"]["delta"] for p in res["palancas"]), abs=0.05)
    codigos = {c["codigo"] for c in ev["advertencias_conceptuales"]}
    assert "PALANCAS_FUERA_DE_RANGO" not in codigos and "SIN_PALANCA_DE_MECANISMO" not in codigos
    assert "CONTINUIDAD_FUERA_DEL_PUENTE" not in codigos
    assert not any(m["tipo"] == "tesis_especulativa" for m in ev["brechas_materiales"])


def test_mecanismo_sin_hecho_y_referente_posterior_son_pendientes(cfg, empresa_a, contexto):
    _, sc, base = contexto
    t = _tesis_v12()
    t["palancas"][3]["hecho_que_la_soporta"] = {"dato": ""}
    t["brechas"][0]["referente"]["anio"] = "2026"                         # posterior al año base 2025
    ev = evaluar_tesis({"tesis": t, "base_tesis": base, "cifras": empresa_a, "scorecard": sc, "intento": 1}, cfg)["evaluacion"]
    pend = {(p["codigo"], p["elemento"]) for p in ev["pendientes"]}
    assert ("ORIGEN", "P4") in pend and ("REFERENTE_POSTERIOR", "G1") in pend


def test_rango_y_mecanismo_se_reportan(cfg, empresa_a, contexto):
    _, sc, base = contexto
    ev = evaluar_tesis({"tesis": _tesis_valida(), "base_tesis": base, "cifras": empresa_a, "scorecard": sc,
                        "intento": 1}, cfg)["evaluacion"]       # 3 palancas, todas de recuperación; rango de config
    codigos = {c["codigo"] for c in ev["advertencias_conceptuales"]}
    assert {"PALANCAS_FUERA_DE_RANGO", "SIN_PALANCA_DE_MECANISMO"} <= codigos
    assert ev["evidencia"] != "insuficiente"                     # 3 palancas siguen siendo evidencia suficiente


def test_senda_a_alta_sobre_b_media_es_pendiente(cfg, empresa_a, contexto):
    _, sc, base = contexto
    t = _tesis_v12()
    t["sendas"][0]["tasas_anuales"]["alto"] = 0.20
    ev = evaluar_tesis({"tesis": t, "base_tesis": base, "cifras": empresa_a, "scorecard": sc, "intento": 1}, cfg)["evaluacion"]
    assert any(p["codigo"] == "SENDA_INCOHERENTE" for p in ev["pendientes"])


def test_ventas_y_ebitda_por_anio(cfg, empresa_a, contexto):
    # D2. Empresa A ancla EBIT: EBITDA = EBIT + (D&A / ventas del año base) × ventas del año.
    _, sc, base = contexto
    res = evaluar_tesis({"tesis": _tesis_v12(), "base_tesis": base, "cifras": empresa_a, "scorecard": sc,
                         "intento": 1}, cfg)["tesis"]
    a, b = res["sendas"]
    ventas_n = res["puente"]["ventas_implicitas_anio_n"]["valor"]
    assert b["ventas_por_anio"]["medio"][-1]["valor"] == pytest.approx(ventas_n, abs=0.5)
    margen = base["base"]["margen_ancla"]                                    # senda A: margen constante
    assert a["ventas_por_anio"]["medio"][0]["valor"] == pytest.approx(a["trayectoria"]["medio"][0]["valor"] / margen, abs=0.5)
    m_b = b["trayectoria"]["medio"][1]["valor"] / b["ventas_por_anio"]["medio"][1]["valor"]
    assert b["trayectoria"]["alto"][1]["valor"] / b["ventas_por_anio"]["alto"][1]["valor"] == pytest.approx(m_b, abs=1e-6)
    e, v = empresa_a["estados"], base["base"]["ventas"]
    da = e["adj_depreciation_impairment_ppe"]["2025"] / v
    p = b["ebitda_por_anio"]["medio"][0]
    assert p["valor"] == pytest.approx(b["trayectoria"]["medio"][0]["valor"] + da * b["ventas_por_anio"]["medio"][0]["valor"], abs=1)


def test_referentes_traen_calidad(contexto):
    _, _, base = contexto
    r = base["referentes"][0]
    assert {"falla_calidad", "ventana_incompleta", "anio_desfasado"} <= set(r)


def test_formula_que_mezcla_balance_usa_tasa_promedio(cfg, empresa_a, contexto):
    # La tesis evalúa cartera / ventas con la cartera llevada a la tasa promedio, como el motor de KPIs.
    from tesis import evaluar_expresion
    from kpi_engine import Cifras
    c = Cifras(empresa_a)
    clave = next(k for k, s in c.secciones.items() if s == "balance" and k in c.series and c.series[k].get(2025))
    t = c.tasas[2025]
    v, *_ = evaluar_expresion("{%s} / {net_sales_revenue}" % clave, {}, c, cfg.formulas.get("macros"), "{operating_profit}", 2025)
    crudo = c.series[clave][2025] / c.series["net_sales_revenue"][2025]
    assert v == pytest.approx(crudo * t["balance"] / t["resultados"], rel=1e-9)


def test_advertencias_conceptuales(cfg, empresa_a, contexto):
    _, sc, base = contexto
    t = _tesis_valida()
    t["palancas"] = t["palancas"][:2]                                     # menos de 3
    t["palancas"][0]["familia"] = "Mezcla y crecimiento"                  # crecimiento sin inversión declarada
    t["palancas_fuera_del_puente"] = []                                   # cobertura de intereses sin respuesta
    t["brechas"][0]["referente"]["anio"] = "2023"
    for s in t["sendas"]:
        s["tasas_anuales"]["medio"] = 0.0 if s["senda"].startswith("B") else 0.05   # B queda bajo A
    ev = evaluar_tesis({"tesis": t, "base_tesis": base, "cifras": empresa_a, "scorecard": sc, "intento": 2}, cfg)["evaluacion"]
    codigos = {c["codigo"] for c in ev["advertencias_conceptuales"]}
    assert {"MENOS_DE_TRES_PALANCAS", "INVERSION_NO_DECLARADA", "BANDERA_NO_ATENDIDA", "SENDA_B_BAJO_A",
            "USD_CONSTANTES"} <= codigos
    assert ev["evidencia"] == "insuficiente"
    assert any(m["tipo"] == "bandera_no_atendida" and "cobertura_intereses" in m["detalle"] for m in ev["brechas_materiales"])


def test_tesis_no_se_modifica(cfg, empresa_a, contexto):
    _, sc, base = contexto
    t = _tesis_valida()
    original = copy.deepcopy(t)
    evaluar_tesis({"tesis": t, "base_tesis": base, "cifras": empresa_a, "scorecard": sc}, cfg)
    assert t == original                                                  # la entrada no se muta


def test_ancla_del_plan_como_id_de_emis(cfg, empresa_a, contexto):
    # Empresa A 26-nov: el plan escribió "operating_profit" y la base cayó a EBITDA. Ahora se reconoce como EBIT.
    kpis, sc, _ = contexto
    base = preparar_tesis({"cifras": empresa_a, "kpis": kpis["kpis"], "filas": sc["filas"],
                           "metrica_ancla_plan": "operating_profit", "metrica_ancla_kpis": kpis["metrica_ancla"],
                           "parametros": {"horizonte_anios": 4}, "pais": "Colombia"}, cfg)
    assert base["base"]["metrica_ancla"] == "EBIT"
    assert base["base"]["valor_ancla"] == pytest.approx(39745.64)
