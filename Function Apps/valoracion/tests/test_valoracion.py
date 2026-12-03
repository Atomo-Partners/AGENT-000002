"""Pruebas de la valoración (ruta calcular_valoracion). Correr con:  python -m pytest -q

Empresa A (reporte EMIS anonimizado, 2021-2025), ancla EBIT 2025 a la tasa promedio 4.052,71.
La selección del paso A y la tesis son ficticias: ejercitan el contrato, no son una valoración real.
"""
import copy
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import configuracion  # noqa: E402
from kpi_engine import calcular_todo  # noqa: E402
from scorecard import armar_scorecard  # noqa: E402
from tesis import evaluar_tesis, preparar_tesis  # noqa: E402
from test_tesis import _tesis_valida  # noqa: E402
from valoracion import _percentil, calcular_valoracion, config_valoracion, despejar_multiplo_maximo  # noqa: E402

DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "analisis", "tests", "datos")
TASA_RES, TASA_BAL = 4052.71, 3757.08   # 2025: promedio (resultados y flujo) y cierre (balance)


@pytest.fixture(scope="module")
def cfg():
    return configuracion.cargar()


@pytest.fixture(scope="module")
def empresa_a():
    with open(os.path.join(DATOS, "cifras_compactas_empresa_a.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def entrada(cfg, empresa_a):
    kpis = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": []}, cfg)
    sc = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": kpis["kpis"]}, cfg)
    base = preparar_tesis({"cifras": empresa_a, "kpis": kpis["kpis"], "filas": sc["filas"], "metrica_ancla_plan": "EBIT",
                           "metrica_ancla_kpis": kpis["metrica_ancla"],
                           "parametros": {"horizonte_anios": 4}, "pais": "Colombia"}, cfg)
    ev = evaluar_tesis({"tesis": _tesis_valida(), "base_tesis": base, "cifras": empresa_a, "intento": 2}, cfg)
    return {"cifras": empresa_a, "base_tesis": base, "tesis": ev["tesis"], "metrica_ancla_plan": "EBIT", "pais": "Colombia",
            "investigacion": {"mercado_para_valoracion": {"inflacion_lp": {"usa": 0.02, "pais": 0.03}}}}


def _seleccion():
    def bolsa(i, m, base="ebit", **ejes):
        return {"id": f"B{i}", "compania": f"Cotizada {i}", "pais": "Brasil", "multiplo": m, "base": base,
                "incluido": True, "ejes": ejes,
                "serie_multiplos": [{"anio": "2023", "multiplo": m - 1}, {"anio": "2024", "multiplo": m},
                                    {"anio": "2025", "multiplo": m + i}]}
    return {
        "version": "2.1", "paso": "A",
        "marco": {"moneda_valoracion": "COP",
                  "tasas_emis_por_anio": [{"anio": "2025", "promedio_resultados_y_flujo": 4052.71, "cierre_balance": 3757.08}],
                  "tasa_conversion_final": {"valor": 4000, "tipo": "spot", "fecha": "2026-11-27", "fuente": "x"}},
        "ancla": {"metrica": "EBIT", "concepto_emis": "operating_profit", "anio": "2025", "es_positiva": True},
        "comparables": {
            "techo_y_piso": {"techo": "bolsa", "piso": "transacciones", "muestra_de_referencia": "transacciones"},
            "bolsa": [bolsa(1, 8.0), bolsa(2, 10.0), bolsa(3, 12.0),
                      {"id": "B4", "compania": "Excluida", "multiplo": 30, "base": "ebit", "incluido": False}],
            "transacciones": [
                {"id": "T1", "target": "a", "multiplo": 6.0, "base": "ebit", "incluido": True},
                {"id": "T2", "target": "b", "multiplo": 7.0, "base": "EV/EBIT", "incluido": True},
                {"id": "T3", "target": "c", "multiplo": 4.0, "base": "ebitda", "incluido": True,
                 "ejes": {"margen_ebitda": 0.40, "margen_ebit": 0.20}},          # 4 × 0,40 / 0,20 = 8,0x EBIT
                {"id": "T4", "target": "d", "multiplo": "2,0x", "base": "ventas", "incluido": True, "ejes": {}}]},
        "corredor": {"piso": "p25", "techo": "p75", "medio": {"metodo": "percentil", "percentil": 0.5}},
        "puente_a_patrimonio": {
            "lineas": [
                {"concepto_emis": "non_current_loans_and_borrowings", "etiqueta": "Deuda LP", "anio": "2025", "signo": "-", "determinable": True},
                {"concepto_emis": "current_loans_and_borrowings", "etiqueta": "Deuda CP", "anio": "2025", "signo": "-", "determinable": True},
                {"concepto_emis": "cash_and_cash_equivalents", "etiqueta": "Caja", "anio": "2025", "signo": "+", "determinable": True},
                {"concepto_emis": "", "etiqueta": "Contingencias", "anio": "2025", "signo": "-", "determinable": False,
                 "que_documento_falta": "Informe de litigios"}],
            "ajuste_capital_trabajo": {"aplica": False}},
        "parametros_retorno": {
            "horizonte_anios": 4, "retorno_minimo": {"valor": 0.15, "moneda": "USD"},
            "razones_historicas": [
                {"razon": "capex_sobre_ventas", "formula_calculo": "(0 - {purchase_of_ppe}) / {net_sales_revenue}",
                 "anios_usados": ["2023", "2024", "2025"], "anios_excluidos": [{"anio": "2021", "por_que": "cero falso"}]},
                {"razon": "capital_trabajo_sobre_ventas",
                 "formula_calculo": "({current_trade_receivables} - {current_trade_payables}) / {net_sales_revenue}",
                 "anios_usados": ["2024", "2025"]},
                {"razon": "depreciacion_sobre_ventas", "formula_calculo": "{adj_depreciation_impairment_ppe} / {net_sales_revenue}",
                 "anios_usados": ["2024", "2025"]}]},
        "sensibilidad": {"paso_multiplo": 0.5, "pasos_multiplo_por_lado": 2, "paso_ancla_pct": 0.05, "pasos_ancla_por_lado": 1},
        "partidas_sensibles": [
            {"concepto_emis": "other_operating_income", "etiqueta": "Otros ingresos", "anio": "2025", "afecta": "ancla",
             "direccion_riesgo": "a_la_baja"},
            {"concepto_emis": "tax_receivables", "etiqueta": "Créditos fiscales", "anio": "2025", "afecta": "puente",
             "direccion_riesgo": "al_alza"}],
        "divergencia_historica": {"aplica": True, "ids": ["B1", "B2", "B3"]},
    }


def _calcular(entrada, cfg, seleccion=None, **cambios):
    payload = {**entrada, "seleccion": seleccion or _seleccion(), **cambios}
    return calcular_valoracion(payload, cfg)


@pytest.fixture(scope="module")
def resultado(entrada, cfg):
    return _calcular(entrada, cfg)


def test_percentil_como_excel():
    assert _percentil([6, 7, 8], 0.25) == pytest.approx(6.5)
    assert _percentil([6, 7, 8], 0.75) == pytest.approx(7.5)
    assert _percentil([5], 0.25) == 5 and _percentil([], 0.5) is None


def test_ancla_reexpresada_y_corredor(resultado, empresa_a):
    r = resultado
    assert r["evaluacion"]["estado"] == "calculada" and not r["evaluacion"]["pendientes"]
    g = r["estados_de_guarda"]
    assert not (g["ancla_no_positiva"] or g["moneda_tesis_inconsistente"] or g["flujo_no_determinable"])
    a0 = empresa_a["estados"]["operating_profit"]["2025"] * TASA_RES
    assert r["ancla"]["valor"]["moneda_valoracion"] == pytest.approx(a0, rel=1e-6)
    assert r["ancla"]["valor"]["usd"] == pytest.approx(a0 / 4000, rel=1e-6)      # tasa única declarada, no la de EMIS
    c = r["corredor"]                                   # transacciones: 6, 7, 8 y T4 con la estructura del target
    assert c["muestra_de_referencia"] == "transacciones" and c["piso"] <= c["medio"] <= c["techo"]
    assert r["valor_de_empresa"]["medio"]["moneda_valoracion"] == pytest.approx(c["medio"] * a0, rel=1e-6)


def test_traduccion_de_multiplos(resultado, empresa_a):
    t = {x["id"]: x for x in resultado["comparables"]["multiplos_traducidos"]}
    assert t["T1"]["regla"] == "misma_base" and t["T2"]["multiplo_traducido"] == 7.0
    assert t["T3"]["regla"] == "margen_del_comparable" and t["T3"]["multiplo_traducido"] == pytest.approx(8.0)
    e = empresa_a["estados"]
    esperado = 2.0 * e["net_sales_revenue"]["2025"] / e["operating_profit"]["2025"]
    assert t["T4"]["regla"] == "estructura_del_target" and t["T4"]["multiplo_traducido"] == pytest.approx(esperado, abs=1e-3)
    assert t["T4"]["advertencia"] and t["B4"]["multiplo_traducido"] is None
    assert resultado["comparables"]["estadisticos"]["bolsa"] == {
        "n": 3, "mediana": 10.0, "p25": 9.0, "p75": 11.0, "minimo": 8.0, "maximo": 12.0,
        "muestra_suficiente": True, "vacia": False}


def test_puente_con_tasa_de_cierre(resultado, empresa_a):
    """La deuda y la caja son de balance: se reexpresan con la tasa de cierre, no con la promedio del ancla."""
    e = empresa_a["estados"]
    neta = (-e["non_current_loans_and_borrowings"]["2025"] - e["current_loans_and_borrowings"]["2025"]
            + e["cash_and_cash_equivalents"]["2025"]) * TASA_BAL
    p = resultado["puente_a_patrimonio"]
    assert p["suma"] == pytest.approx(neta, rel=1e-6)
    assert [x["etiqueta"] for x in p["no_determinables"]] == ["Contingencias"]
    ev, pat = resultado["valor_de_empresa"]["medio"], resultado["patrimonio"]["medio"]
    assert pat["moneda_valoracion"] == pytest.approx(ev["moneda_valoracion"] + neta, rel=1e-6)


def test_flujo_y_retorno(resultado, empresa_a):
    r = resultado
    pr = r["parametros_retorno"]
    assert pr["retorno_minimo_en_moneda_valoracion"]["valor"] == pytest.approx(1.15 * 1.03 / 1.02 - 1, abs=1e-6)
    assert pr["tasa_impositiva_estatutaria"]["valor"] == 0.35
    e = empresa_a["estados"]
    capex = sum(-e["purchase_of_ppe"][a] / e["net_sales_revenue"][a] for a in ("2023", "2024", "2025")) / 3
    assert pr["razones_historicas"]["capex_sobre_ventas"]["valor"] == pytest.approx(capex, abs=1e-6)
    caso = r["retorno"]["senda_B"]["medio"]
    f1 = caso["flujos"][0]
    assert f1["anio"] == 2026
    assert f1["impuesto_sobre_ebit"] == pytest.approx(max(0.0, f1["ebitda"] - f1["depreciacion"]) * 0.35, rel=1e-6)
    assert f1["flujo_libre"] == pytest.approx(
        f1["ebitda"] - f1["impuesto_sobre_ebit"] - f1["capex"] - f1["variacion_capital_trabajo"], abs=0.02)
    v0 = e["net_sales_revenue"]["2025"] * TASA_RES
    kt = pr["razones_historicas"]["capital_trabajo_sobre_ventas"]["valor"]
    assert f1["variacion_capital_trabajo"] == pytest.approx((f1["ventas"] - v0) * kt, rel=1e-4)   # sobre el crecimiento
    assert f1["ancla"] == pytest.approx(r["ancla"]["valor"]["moneda_valoracion"] * 1.0565 * 1.03, rel=1e-5)  # real × inflación
    medio = caso["por_entrada"]["medio"]
    assert medio["valor_de_salida"] == pytest.approx(medio["multiplo"] * caso["ancla_salida"] + caso["caja_acumulada"], rel=1e-6)
    assert medio["tir"] == pytest.approx(medio["moic"] ** 0.25 - 1, abs=1e-5)
    assert set(r["retorno"]) == {"senda_A", "senda_B"} and set(r["retorno"]["senda_A"]) == {"bajo", "medio", "alto"}


def test_despeje_consistente_con_el_retorno(resultado):
    """Entrando al múltiplo máximo, la senda B media rinde exactamente el retorno mínimo."""
    d, caso = resultado["multiplo_maximo_de_entrada"], resultado["retorno"]["senda_B"]["medio"]
    k = (1 + resultado["parametros_retorno"]["retorno_minimo_en_moneda_valoracion"]["valor"]) ** 4
    a0 = resultado["ancla"]["valor"]["moneda_valoracion"]
    if d["estado"] in ("finito", "piso_por_quema_caja"):
        moic = (d["valor"] * caso["ancla_salida"] + caso["caja_acumulada"]) / (d["valor"] * a0)
        assert moic == pytest.approx(k, rel=1e-3)
    else:
        assert d["valor"] is None


@pytest.mark.parametrize("a0, an, caja, estado, valor", [
    (100, 130, 50, "finito", 50 / (100 * 1.15 ** 4 - 130)),
    (100, 130, -10, "inviable", None),
    (100, 130, 0, "inviable", None),
    (100, 200, 10, "sin_techo_finito", None),
    (100, 200, 0, "sin_techo_finito", None),
    (100, 200, -20, "piso_por_quema_caja", -20 / (100 * 1.15 ** 4 - 200)),
])
def test_los_cuatro_estados_del_despeje(a0, an, caja, estado, valor):
    d = despejar_multiplo_maximo(a0, an, caja, 0.15, 4)
    assert d["estado"] == estado and d["es_piso"] == (estado == "piso_por_quema_caja")
    assert d["valor"] == (pytest.approx(valor, abs=1e-3) if valor is not None else None)


def test_football_implicitos_y_partidas(resultado, empresa_a):
    r = resultado
    barras = {b["barra"]: b for b in r["football_field"]}
    assert {"bolsa", "transacciones"} <= set(barras) and not barras["bolsa"]["indicativa"]
    mi = r["multiplos_implicitos"]
    ev = r["valor_de_empresa"]["medio"]["moneda_valoracion"]
    assert mi["ev_sobre_ventas"] == pytest.approx(ev / (empresa_a["estados"]["net_sales_revenue"]["2025"] * TASA_RES), abs=1e-3)
    assert mi["ev_sobre_ebit"] == pytest.approx(r["corredor"]["medio"], abs=1e-3)
    p = {x["concepto_emis"]: x for x in r["partidas_sensibles"]}
    otros = empresa_a["estados"]["other_operating_income"]["2025"] * TASA_RES
    assert p["other_operating_income"]["impacto_ev"]["moneda_valoracion"] == pytest.approx(otros * r["corredor"]["medio"], rel=1e-5)
    assert p["tax_receivables"]["valor_partida"] == pytest.approx(empresa_a["estados"]["tax_receivables"]["2025"] * TASA_BAL, rel=1e-6)
    assert p["tax_receivables"]["direccion_riesgo"] == "al_alza"
    base = [c for c in r["sensibilidad"]["celdas"] if c["es_base"]]
    assert len(base) == 1 and base[0]["valor_de_empresa"] == pytest.approx(ev, rel=1e-6)
    assert len(r["sensibilidad"]["celdas"]) == 5 * 3
    assert r["divergencia_historica"]["aplica"] and len(r["divergencia_historica"]["series"]) == 3


def test_medio_en_palabras_es_pendiente_y_reintenta(entrada, cfg):
    s = _seleccion()
    s["corredor"]["medio"] = {"metodo": "un poco por debajo de la mediana"}
    r1 = _calcular(entrada, cfg, s, intento=1)
    assert r1["evaluacion"]["estado"] == "con_pendientes" and "MEDIO_NO_COMPUTABLE" in r1["evaluacion"]["motivo_reintento"]
    r2 = _calcular(entrada, cfg, s, intento=2)
    assert r2["evaluacion"]["estado"] == "calculada" and r2["evaluacion"]["pendientes"]
    assert r2["corredor"]["medio"] is not None          # sigue con la mediana de respaldo


def test_subgrupo_y_formula_invalida(entrada, cfg):
    s = _seleccion()
    s["corredor"]["medio"] = {"metodo": "subgrupo", "subgrupo_ids": ["T1", "T2"]}
    s["parametros_retorno"]["razones_historicas"][0]["formula_calculo"] = "{capex_inventado} / ventas"
    r = _calcular(entrada, cfg, s)
    assert r["corredor"]["medio"] == pytest.approx(6.5)
    assert [p["codigo"] for p in r["evaluacion"]["pendientes"]] == ["FORMULA_RAZON"]
    assert r["parametros_retorno"]["razones_historicas"]["capex_sobre_ventas"]["origen_formula"] == "respaldo_config"
    assert r["retorno"]                                 # el cálculo sigue con la fórmula de respaldo


def test_cambio_de_metrica_es_pendiente(entrada, cfg):
    s = _seleccion()
    s["ancla"]["metrica"] = "EBITDA"
    r = _calcular(entrada, cfg, s)
    assert "CAMBIO_DE_METRICA" in [p["codigo"] for p in r["evaluacion"]["pendientes"]]
    assert r["ancla"]["metrica"] == "EBIT"


def test_muestras_insuficiente_y_vacia(entrada, cfg):
    s = _seleccion()
    s["comparables"]["transacciones"] = s["comparables"]["transacciones"][:2]
    s["comparables"]["bolsa"] = []
    r = _calcular(entrada, cfg, s)
    assert r["corredor"]["indicativo"] and "transacciones" in r["estados_de_guarda"]["muestras_insuficientes"]
    barras = {b["barra"]: b for b in r["football_field"]}
    assert "bolsa" not in barras and barras["transacciones"]["indicativa"]
    s["comparables"]["transacciones"] = []
    r = _calcular(entrada, cfg, s)
    assert r["corredor"] is None and r["estados_de_guarda"]["sin_muestra"] and not r["football_field"][:-1]
    # Sin corredor no hay retorno por escenario de entrada, pero el flujo y el despeje no dependen de la muestra.
    assert r["retorno"]["senda_B"]["medio"]["por_entrada"] == {} and r["multiplo_maximo_de_entrada"]["estado"] != "no_aplica"


def test_guarda_ancla_no_positiva(entrada, cfg):
    cifras = copy.deepcopy(entrada["cifras"])
    cifras["estados"]["operating_profit"]["2025"] = -500.0
    base = copy.deepcopy(entrada["base_tesis"])
    base["base"]["valor_ancla"] = -500.0
    r = _calcular(entrada, cfg, cifras=cifras, base_tesis=base)
    assert r["estados_de_guarda"]["ancla_no_positiva"] and r["corredor"] is None
    assert not r["retorno"] and r["multiplo_maximo_de_entrada"]["estado"] == "no_aplica"
    assert r["puente_a_patrimonio"]["suma"] < 0         # el puente sí se calcula


def test_guarda_moneda_de_la_tesis(entrada, cfg):
    base = copy.deepcopy(entrada["base_tesis"])
    base["base"]["valor_ancla"] = 71436.0               # la tesis se armó sobre otra base (EBITDA)
    r = _calcular(entrada, cfg, base_tesis=base)
    assert r["estados_de_guarda"]["moneda_tesis_inconsistente"] and not r["retorno"]
    assert r["corredor"] is not None                    # el corredor sí


def test_flujo_no_determinable_sin_tasa_del_pais(entrada, cfg):
    r = _calcular(entrada, cfg, pais="Narnia")
    assert r["estados_de_guarda"]["flujo_no_determinable"] and not r["retorno"] and r["corredor"]


def test_sin_inflacion_no_convierte(entrada, cfg):
    r = _calcular(entrada, cfg, investigacion={})
    assert r["parametros_retorno"]["retorno_minimo_en_moneda_valoracion"]["valor"] == 0.15
    assert r["marco"]["tratamiento_sendas"] == "como_llegan"
    assert any("inflacion_lp" in a for a in r["evaluacion"]["advertencias"])


def test_salida_serializable(resultado):
    json.dumps(resultado, ensure_ascii=False, allow_nan=False)
    assert config_valoracion()["tasa_impositiva_estatutaria"]["paises"]["Colombia"]["valor"] == 0.35


def test_tabla_de_multiplos_con_rangos(resultado):
    # 1.1: lo que pagaríamos en cada escenario, en cada múltiplo, frente a los comparables en su base original.
    t = resultado["tabla_multiplos"]
    filas = {f["clave"]: f for f in t["filas"]}
    assert set(filas) == {"ev_sobre_ventas", "ev_sobre_ebitda", "ev_sobre_ebit", "patrimonio_sobre_utilidad_neta",
                          "patrimonio_sobre_libros"}
    ancla = [f for f in t["filas"] if f["es_ancla"]]
    assert len(ancla) == 1
    corredor = resultado["corredor"]
    for e in ("piso", "medio", "techo"):
        assert ancla[0]["target"][e] == pytest.approx(corredor[e], rel=1e-3)
    # El medio coincide con los múltiplos implícitos del punto medio.
    mi = resultado["multiplos_implicitos"]
    assert filas["ev_sobre_ventas"]["target"]["medio"] == pytest.approx(mi["ev_sobre_ventas"], rel=1e-3)
    # Los múltiplos sobre patrimonio no tienen comparables; los de valor de empresa traen las dos muestras.
    assert filas["patrimonio_sobre_libros"]["comparables"] is None
    assert set(filas["ev_sobre_ebitda"]["comparables"]) == {"bolsa", "transacciones"}
    for f in t["filas"]:
        if f["no_significativo"]:
            assert all(v is None for v in f["target"].values())
