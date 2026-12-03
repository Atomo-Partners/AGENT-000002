"""Pruebas de la Function 3. Correr con:  python -m pytest -q

Datos: cifras_compactas generadas con el estandarizador 1.2 a partir de los reportes EMIS reales de
Empresa A (español, 2021-2025) y Empresa B (inglés, sin 2022).
"""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import configuracion  # noqa: E402
from kpi_engine import ErrorFormula, calcular_todo, compilar, decidir_industria, expandir  # noqa: E402
from preparar import preparar  # noqa: E402
from scorecard import armar_scorecard  # noqa: E402

DATOS = os.path.join(os.path.dirname(__file__), "datos")
SECTOR_EMPRESA_A = "Maquinaria equipos eléctricos y autopartes"


def _cargar(nombre):
    with open(os.path.join(DATOS, nombre), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def cfg():
    return configuracion.cargar()


@pytest.fixture(scope="module")
def empresa_a():
    return _cargar("cifras_compactas_empresa_a.json")


@pytest.fixture(scope="module")
def empresa_b():
    return _cargar("cifras_compactas_empresa_b.json")


@pytest.fixture(scope="module")
def kpis_empresa_a(cfg, empresa_a):
    salida = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": []}, cfg)
    return salida, {k["indicador_id"]: k for k in salida["kpis"]}


# ------------------------------------------------------------------ configuración
def test_config_completa(cfg):
    assert len(cfg.industrias) == 10
    assert sum(len(i["filas"]) for i in cfg.cortes["industrias"].values()) == 181
    sin_formula = [i["indicador_id"] for i in cfg.catalogo["indicadores"] if i["indicador_id"] not in cfg.formulas["kpis"]]
    assert sin_formula == []
    for id_, d in cfg.formulas["kpis"].items():
        for f in [d["formula"]] + list(d.get("alternativas") or []):
            for candidata in expandir(f, cfg.formulas["macros"], "{EBITDA}"):
                compilar(candidata)  # no lanza


def test_conf_dias_inventario_corregido_a_confecciones(cfg):
    generales = {i["indicador_id"] for i in cfg.kpis_en_alcance("Maquinaria y autopartes") if i["alcance"] == "general"}
    assert "conf_dias_inventario" not in generales
    assert "conf_dias_inventario" in {i["indicador_id"] for i in cfg.kpis_en_alcance("Confecciones y apparel")}


def test_cortes_traducidos(cfg):
    fila = cfg.filas_scorecard("Distribucion y retail especializado")["dist_ingreso_por_empleado"]
    assert (fila["corte_inferior"], fila["corte_superior"], fila["unidad_rango"]) == (100000, 200000, "usd")
    fondeo = cfg.filas_scorecard("Servicios financieros especializados")["fin_costo_fondeo"]
    assert fondeo["interpretable"] is False and fondeo["motivo"] == "depende_de_dato_externo"


# ------------------------------------------------------------------ preparar
def test_preparar_industria_desde_sector(cfg, empresa_a):
    p = preparar({"sector_priorizado": SECTOR_EMPRESA_A, "cifras": empresa_a}, cfg)
    assert p["industria_catalogo"]["valor"] == "Maquinaria y autopartes"
    assert p["industria_catalogo"]["metrica_ancla_catalogo"] == "EBITDA"
    assert p["bloqueo"]["grave"] is False
    assert p["cifras_agentes"]["moneda_calculo"] == "usd"
    assert len(p["catalogo"]) == 55


def test_preparar_sector_desconocido(cfg, empresa_a):
    p = preparar({"sector_priorizado": "Turismo", "cifras": empresa_a}, cfg)
    assert p["industria_catalogo"]["tipo"] == "ninguna"


def test_bloqueo_grave_sin_ingresos(cfg, empresa_a):
    sin_ingresos = json.loads(json.dumps(empresa_a))
    for k in ("total_operating_revenue", "net_sales_revenue"):
        sin_ingresos["estados"].pop(k)
    p = preparar({"sector_priorizado": SECTOR_EMPRESA_A, "cifras": sin_ingresos}, cfg)
    assert p["bloqueo"]["grave"] is True
    assert any("ingresos" in m for m in p["bloqueo"]["motivos"])


# ------------------------------------------------------------------ cálculo
def test_crecimiento_real_en_pesos_compuesto_anual(kpis_empresa_a):
    salida, k = kpis_empresa_a
    r = k["crecimiento_real"]
    # Notion, 2026-11-26: fila "Tendencia de los ingresos netos" de EMIS (en pesos) de t-2, t-1 y t (34,52 %,
    # 7,20 %, 9,59 %), deflactada con el IPC DANE a diciembre (9,28 %, 5,20 %, 5,10 %) y compuesta: 9,4 % anual.
    esperado = ((1.3452 * 1.072 * 1.0959) / (1.0928 * 1.052 * 1.051)) ** (1 / 3) - 1
    assert r["valor_serie"] == pytest.approx(esperado * 100, abs=1e-3)
    assert r["valor_serie"] == pytest.approx(9.36, abs=0.01)
    assert r["medida_crecimiento"] == "compuesto_anual" and r["moneda_crecimiento"] == "local"
    assert "net_sales_revenue_trend" in r["formula_calculo"]
    assert "USD" in r["nota_moneda"]
    assert not any("por año" in a for a in r["advertencias"])
    assert r["deflactado"] is True and r["anios_serie"] == [2023, 2024, 2025]
    assert r["deflactor"]["pais"] == "Colombia" and r["deflactor"]["medida"] == "variacion_dic"
    assert r["deflactor"]["estado"] == "empalmado"          # serie de índices del DANE, oct-2026
    assert not any("provisional" in a for a in r["advertencias"])
    assert salida["ipc"]["pais"] == "Colombia"


def test_pais_sin_ipc_no_deflacta(cfg, empresa_a):
    k = {r["indicador_id"]: r for r in calcular_todo(
        {"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": [], "pais": "Perú"}, cfg)["kpis"]}
    r = k["crecimiento_real"]
    assert r["deflactado"] is False and "Sin IPC" in r["motivo_serie"]


def test_pais_del_deal_resuelve_moneda_local(cfg, empresa_a, empresa_b):
    # Empresa A: la Function 2 ya lee 'COP Miles' de los párrafos del EMIS en español.
    p = preparar({"sector_priorizado": SECTOR_EMPRESA_A, "cifras": empresa_a, "pais": "colombia"}, cfg)
    assert p["moneda_local"]["codigo"] == "COP" and p["moneda_local"]["origen"].startswith("EMIS")
    # Sin la fila de unidades originales, la moneda sale del país del deal.
    sin_moneda = dict(empresa_a, moneda_original=None)
    q = preparar({"sector_priorizado": SECTOR_EMPRESA_A, "cifras": sin_moneda, "pais": "colombia"}, cfg)
    assert q["moneda_local"]["codigo"] == "COP" and "País del deal" in q["moneda_local"]["origen"]
    assert p["cifras_agentes"]["ipc_calculo"]["por_anio"]["2023"] == 9.28          # IPC DANE a diciembre
    assert p["cifras_agentes"]["ipc_calculo"]["medida"] == "variacion_dic"
    d = preparar({"sector_priorizado": SECTOR_EMPRESA_A, "cifras": empresa_b, "pais": "Colombia"}, cfg)
    assert d["moneda_local"]["codigo"] == "COP" and d["moneda_local"]["origen"].startswith("EMIS")


def test_alertas_resueltas_por_la_function(cfg, empresa_a):
    selector = [
        {"indicador_id": "deuda_ebitda", "estado": "calculable",
         "alerta_ambiguedad": {"hay": True, "tipo": "moneda", "descripcion": "tasa de cierre vs promedio"}},
        {"indicador_id": "gasto_sga_sobre_ventas", "estado": "calculable",
         "alerta_ambiguedad": {"hay": True, "tipo": "concepto_aproximado", "descripcion": "solo administración"}},
        {"indicador_id": "patrimonio_sobre_capital_pagado", "estado": "calculable",
         "alerta_ambiguedad": {"hay": True, "tipo": "otro", "descripcion": "acciones propias"}},
    ]
    salida = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": selector}, cfg)
    k = {r["indicador_id"]: r for r in salida["kpis"]}
    assert k["deuda_ebitda"]["alerta_ambiguedad"]["resuelta"] is True
    assert k["gasto_sga_sobre_ventas"]["alerta_ambiguedad"]["resuelta"] is True   # la Function lo dejó no_aplica
    assert k["patrimonio_sobre_capital_pagado"]["alerta_ambiguedad"]["resuelta"] is False
    assert salida["con_alerta_ambiguedad"] == ["patrimonio_sobre_capital_pagado"]


def test_volatilidad_de_crecimiento_con_cuatro_datos_es_ventana_completa(kpis_empresa_a):
    _, k = kpis_empresa_a
    r = k["maq_volatilidad_ingresos"]
    assert r["anios_serie"] == [2022, 2023, 2024, 2025] and r["ventana_incompleta"] is False


def test_ancla_del_plan_manda_en_el_scorecard(cfg, kpis_empresa_a):
    salida, _ = kpis_empresa_a
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"],
                         "metrica_ancla_usada": "EBITDA", "metrica_ancla_plan": "EBIT"}, cfg)
    assert s["ancla_distinta"] is True
    fila = next(f for f in s["filas"] if f["indicador_id"] == "deuda_neta_sobre_ancla")
    assert fila["ancla_distinta"] is True


def test_balance_llevado_a_tasa_promedio(kpis_empresa_a, empresa_a):
    _, k = kpis_empresa_a
    r = k["rotacion_activos"]
    assert r["ajuste_tasa_balance"] is True
    t = empresa_a["tasas"]["2025"]
    activos_ajustados = empresa_a["estados"]["total_assets"]["2025"] * t["balance"] / t["resultados"]
    v2025 = next(p["valor"] for p in r["serie"] if p["anio"] == 2025)
    assert v2025 == pytest.approx(empresa_a["estados"]["net_sales_revenue"]["2025"] / activos_ajustados, abs=1e-4)
    assert k["capex_venta"]["ajuste_tasa_balance"] is False  # flujo / resultados: misma tasa


def test_no_aplica_sin_inventarios_ni_costo(kpis_empresa_a):
    _, k = kpis_empresa_a
    assert k["margen_bruto"]["estado"] == "no_aplica"
    assert k["ciclo_conversion_efectivo"]["estado"] == "no_aplica"
    assert k["maq_dias_inventario"]["estado"] == "no_aplica"


def test_cobertura_y_signos(kpis_empresa_a, empresa_a):
    _, k = kpis_empresa_a
    e = empresa_a["estados"]
    assert k["cobertura_intereses"]["valor_serie"] == pytest.approx(
        e["operating_profit"]["2025"] / -e["finance_expenses"]["2025"], abs=1e-4)
    assert k["capex_venta"]["valor_serie"] > 0


def test_ultimo_anio_con_dato_y_desfase(cfg, empresa_a):
    sin_2025 = json.loads(json.dumps(empresa_a))
    sin_2025["estados"]["finance_expenses"]["2025"] = None
    k = {r["indicador_id"]: r for r in calcular_todo({"cifras": sin_2025, "industria": "Maquinaria y autopartes",
                                                       "kpis": []}, cfg)["kpis"]}
    r = k["cobertura_intereses"]
    assert r["anio_ultimo"] == 2024 and r["anio_desfasado"] is True and r["valor_serie"] is not None


def test_selector_no_aplica_queda_como_advertencia(cfg, empresa_a):
    """H4: el LLM no decide no calcular. Su estado queda como advertencia al lado del resultado."""
    kpis = [{"indicador_id": "roa_operativo", "estado": "no_aplica", "motivo": "prueba"}]
    salida = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": kpis}, cfg)
    k = {r["indicador_id"]: r for r in salida["kpis"]}
    r = k["roa_operativo"]
    assert r["estado"] == "calculado" and r["valor_serie"] is not None
    assert r["advertencia_selector"]["estado"] == "no_aplica" and r["advertencia_selector"]["calculado_igual"] is True
    assert any("La Function lo calculó" in a and "prueba" in a for a in r["advertencias"])
    assert salida["con_advertencia_selector"] == ["roa_operativo"]


def test_selector_no_apaga_un_eliminatorio(cfg, empresa_a):
    kpis = [{"indicador_id": "cobertura_intereses", "estado": "no_aplica", "motivo": "no tiene deuda relevante"}]
    salida = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": kpis}, cfg)
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"]}, cfg)
    fila = next(f for f in s["filas"] if f["indicador_id"] == "cobertura_intereses")
    assert fila["bandera"] == "roja" and fila["advertencia_selector"]["estado"] == "no_aplica"
    alerta = next(a for a in s["alertas_eliminatorias"] if a["indicador_id"] == "cobertura_intereses")
    assert "no tiene deuda relevante" in alerta["advertencia_selector"]["texto"]
    assert s["con_advertencia_selector"] == ["cobertura_intereses"]


def test_selector_y_function_coinciden_en_no_aplica(cfg, empresa_a):
    """Empresa A no tiene costo de ventas: la regla fija de config deja margen_bruto en no_aplica, con o sin el selector."""
    kpis = [{"indicador_id": "margen_bruto", "estado": "no_aplica", "motivo": "sin costo de ventas"}]
    k = {r["indicador_id"]: r for r in calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes",
                                                       "kpis": kpis}, cfg)["kpis"]}
    assert k["margen_bruto"]["estado"] == "no_aplica"
    assert k["margen_bruto"]["advertencia_selector"]["calculado_igual"] is False


def test_kpis_como_texto_json(cfg, empresa_a):
    """Logic Apps a veces manda listas como texto."""
    salida = calcular_todo({"cifras": json.dumps(empresa_a), "industria": "Maquinaria y autopartes",
                            "kpis": json.dumps([])}, cfg)
    assert salida["resumen"]["calculado"] > 0


def test_empleados_desactualizados_piden_al_target(cfg, empresa_b):
    con_2012 = json.loads(json.dumps(empresa_b))
    con_2012["empleados"] = {"valor": 65, "anio": 2012, "texto": "65 (2012)"}
    k = {r["indicador_id"]: r for r in calcular_todo({"cifras": con_2012, "industria": "Veterinarias y mascotas",
                                                       "kpis": []}, cfg)["kpis"]}
    assert k["vet_ingreso_por_empleado"]["estado"] == "pedir_al_target"
    assert "2012" in k["vet_ingreso_por_empleado"]["motivo"]


def test_empleados_vigentes_en_usd(cfg, empresa_a):
    k = {r["indicador_id"]: r for r in calcular_todo({"cifras": empresa_a, "industria": "Veterinarias y mascotas",
                                                       "kpis": []}, cfg)["kpis"]}
    r = k["vet_ingreso_por_empleado"]
    assert r["valor_serie"] == pytest.approx(empresa_a["estados"]["net_sales_revenue"]["2025"] * 1000 / 65, abs=1e-2)


def test_empresa_b_sin_2022_crecimiento_sin_dato(cfg, empresa_b):
    """Empresa B no trae 2022: EMIS no puede dar la tendencia de 2023 y el compuesto t-2..t queda sin dato."""
    k = {r["indicador_id"]: r for r in calcular_todo({"cifras": empresa_b, "industria": "Construccion liviana y fertilizantes",
                                                       "kpis": []}, cfg)["kpis"]}
    assert k["crecimiento_real"]["valor_serie"] is None
    assert "2023" in k["crecimiento_real"]["motivo_serie"]
    v = k["cons_volatilidad_ingresos"]                     # solo 2024 y 2025 en la ventana t-3..t
    assert v["valor_serie"] is None and v["ventana_incompleta"] is True


def test_complementario_con_formula_del_selector(cfg, empresa_a):
    comp = [{"indicador_id": "comp_margen_neto", "nombre": "Margen neto", "alcance": "complementario", "eje": "Rentabilidad",
             "unidad": "%", "serie": "promedio_3_años", "estado": "calculable",
             "formula_calculo": "{net_profit} / {total_operating_revenue} * 100"}]
    salida = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": [], "complementarios": comp}, cfg)
    r = next(x for x in salida["kpis"] if x["indicador_id"] == "comp_margen_neto")
    assert r["origen"] == "complementario" and r["estado"] == "calculado"


def test_formula_peligrosa_rechazada():
    with pytest.raises(ErrorFormula):
        compilar("__import__('os').system('x') + {total_assets}")
    with pytest.raises(ErrorFormula):
        compilar("{total_assets} ** 2")


# ------------------------------------------------------------------ scorecard
def test_scorecard_empresa_a(cfg, empresa_a, kpis_empresa_a):
    salida, _ = kpis_empresa_a
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"], "calidad": empresa_a["calidad"],
                         "anios_faltantes": empresa_a["anios_faltantes"], "metrica_ancla_usada": "EBITDA"}, cfg)
    assert s["estado_scorecard"] == "ok"
    filas = {f["indicador_id"]: f for f in s["filas"]}
    assert filas["cobertura_intereses"]["bandera"] == "roja"
    assert any(a["indicador_id"] == "cobertura_intereses" for a in s["alertas_eliminatorias"])
    assert filas["margen_bruto"]["banda"] == "no_aplica"
    assert s["ancla_distinta"] is False


def test_scorecard_marca_industria_proxy(cfg, kpis_empresa_a):
    """Renting no está en el catálogo: el selector usa Maquinaria como proxy y el scorecard lo dice en todo lado."""
    salida, _ = kpis_empresa_a
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"], "industria_tipo": "proxy",
                         "industria_selector": "Maquinaria y autopartes",
                         "industria_sensibilidad": "Servicios financieros especializados",
                         "industria_evidencia": "Alquiler de maquinaria y flotas (renting)"}, cfg)
    p = s["industria_proxy"]
    assert p["es_proxy"] is True and "INDUSTRIA PROXY" in p["aviso"] and "Servicios financieros" in p["aviso"]
    assert "INDUSTRIA PROXY" in s["motivo_estado"]
    assert all(f["benchmark_proxy"] for f in s["filas"] if f["banda"] != "sin_benchmark")
    exacta = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"],
                              "industria_tipo": "exacta"}, cfg)
    assert exacta["industria_proxy"]["es_proxy"] is False and exacta["motivo_estado"] == ""
    distinta = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"],
                                "industria_tipo": "exacta", "industria_selector": "Servicios financieros especializados"}, cfg)
    assert distinta["industria_proxy"]["es_proxy"] is True and "revisar" in distinta["industria_proxy"]["aviso"]


def test_scorecard_industria_mal_escrita_no_parece_limpio(cfg, kpis_empresa_a):
    salida, _ = kpis_empresa_a
    s = armar_scorecard({"industria": "Maquinaria", "kpis": salida["kpis"]}, cfg)
    assert s["estado_scorecard"] == "sin_scorecard"


def test_borde_cae_en_medio(cfg):
    kpi = {"indicador_id": "cobertura_intereses", "unidad": "x (multiplo)", "estado": "calculado", "valor_serie": 2.0}
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": [kpi]}, cfg)
    fila = next(f for f in s["filas"] if f["indicador_id"] == "cobertura_intereses")
    assert fila["banda"] == "medio"


# ------------------------------------------------------------------ revisión de fórmulas (2026-11-24)
def test_ebitda_negativo_es_rojo_no_verde(cfg, empresa_a):
    """Deuda / EBITDA negativo daría un múltiplo negativo, que con 'Menor es mejor' saldría verde."""
    c = json.loads(json.dumps(empresa_a))
    c["estados"]["ebitda"]["2025"] = -1000.0
    salida = calcular_todo({"cifras": c, "industria": "Maquinaria y autopartes", "kpis": []}, cfg)
    k = {r["indicador_id"]: r for r in salida["kpis"]}
    for id_ in ("deuda_ebitda", "deuda_neta_sobre_ancla", "conversion_a_caja"):
        assert k[id_]["no_significativo"] is True, id_
        assert k[id_]["valor_serie"] is None and k[id_]["anio_ultimo"] == 2025  # no salta a 2024
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"]}, cfg)
    filas = {f["indicador_id"]: f for f in s["filas"]}
    assert filas["deuda_ebitda"]["bandera"] == "roja"
    assert any(a["indicador_id"] == "deuda_neta_sobre_ancla" for a in s["alertas_eliminatorias"])


def test_opcional_faltante_no_anula_el_indicador(cfg, empresa_b):
    """Empresa B no trae prima de emisión: patrimonio / capital se calcula con el capital suscrito."""
    k = {r["indicador_id"]: r for r in calcular_todo(
        {"cifras": empresa_b, "industria": "Construccion liviana y fertilizantes", "kpis": []}, cfg)["kpis"]}
    e = empresa_b["estados"]
    assert k["patrimonio_sobre_capital_pagado"]["valor_serie"] == pytest.approx(
        e["total_equity"]["2025"] / e["issued_capital"]["2025"], abs=1e-3)


def test_sin_ninguna_cuenta_de_deuda_queda_sin_datos(cfg, empresa_a):
    c = json.loads(json.dumps(empresa_a))
    for clave in ("current_loans_and_borrowings", "non_current_loans_and_borrowings"):
        del c["estados"][clave]
    k = {r["indicador_id"]: r for r in calcular_todo(
        {"cifras": c, "industria": "Maquinaria y autopartes", "kpis": []}, cfg)["kpis"]}
    assert k["deuda_ebitda"]["estado"] == "sin_datos"


def test_inventario_vs_ventas_en_pesos(cfg, empresa_b):
    """Notion, 2026-11-26: inventarios en pesos (cada cierre por la tasa del balance de su año) contra la tendencia
    de ingresos de EMIS (en pesos). Sin doble conversión: el motor no hace además su ajuste a tasa promedio."""
    salida = calcular_todo({"cifras": empresa_b, "industria": "Confecciones y apparel", "kpis": []}, cfg)
    r = next(x for x in salida["kpis"] if x["indicador_id"] == "conf_inventario_vs_ventas")
    e, t, tend = empresa_b["estados"], empresa_b["tasas"], empresa_b["ratios"]["net_sales_revenue_trend"]

    def inv(a):
        return e["inventories"][str(a)] * t[str(a)]["balance"]

    difs = [(inv(a) / inv(a - 1) - 1 - tend[str(a)]) * 100 for a in (2024, 2025)]
    assert r["valor_serie"] == pytest.approx(sum(difs) / 2, abs=1e-3)
    assert r["ajuste_tasa_balance"] is False and r["promedio_simple"] is True


def test_dscr_sin_reembolsos_se_pide_al_target(cfg, empresa_b):
    k = {r["indicador_id"]: r for r in calcular_todo(
        {"cifras": empresa_b, "industria": "Agroindustria y alimentos", "kpis": []}, cfg)["kpis"]}
    assert k["debt_service_coverage_ratio"]["estado"] == "pedir_al_target"


def test_dscr_advierte_reembolso_cero(cfg, empresa_a):
    k = {r["indicador_id"]: r for r in calcular_todo(
        {"cifras": empresa_a, "industria": "Agroindustria y alimentos", "kpis": []}, cfg)["kpis"]}
    r = k["debt_service_coverage_ratio"]
    assert r["estado"] == "calculado"
    assert any("repayment_of_borrowings" in a for a in r["advertencias"])


def test_sga_no_aplica_sin_costo_de_ventas(kpis_empresa_a, cfg, empresa_b):
    _, k = kpis_empresa_a
    assert k["gasto_sga_sobre_ventas"]["estado"] == "no_aplica"
    kd = {r["indicador_id"]: r for r in calcular_todo(
        {"cifras": empresa_b, "industria": "Construccion liviana y fertilizantes", "kpis": []}, cfg)["kpis"]}
    assert kd["gasto_sga_sobre_ventas"]["estado"] == "calculado"
    assert kd["gasto_sga_sobre_ventas"]["valor_serie"] > 0  # gastos negativos vuelven positivos


def test_crecimiento_real_anual_muestra_el_freno(kpis_empresa_a):
    """El compuesto de 3 años (9,4 %) lo arrastra 2023 (+23,1 %); la serie anual deja ver 2024 (+1,9 %) y 2025 (+4,3 %)."""
    _, k = kpis_empresa_a
    r = k["crecimiento_real"]
    anual = {p["anio"]: p["valor"] for p in r["crecimiento_real_anual"]}
    assert anual[2023] == pytest.approx((1.3452 / 1.0928 - 1) * 100, abs=1e-3)
    assert anual[2024] == pytest.approx((1.072 / 1.052 - 1) * 100, abs=1e-3)
    assert anual[2025] == pytest.approx((1.0959 / 1.051 - 1) * 100, abs=1e-3)
    assert r["crecimiento_real_ultimo_anio"] == anual[2025]
    assert anual[2023] > r["valor_serie"] > anual[2025] > anual[2024]


def test_volatilidad_de_ingresos_con_crecimientos_reales_en_pesos(kpis_empresa_a):
    """Desviación muestral de los 4 crecimientos reales (t-3 a t) de la tendencia de EMIS con IPC a diciembre."""
    import statistics
    _, k = kpis_empresa_a
    r = k["maq_volatilidad_ingresos"]
    tend = {2022: 0.4581, 2023: 0.3452, 2024: 0.072, 2025: 0.0959}
    ipc = {2022: 13.12, 2023: 9.28, 2024: 5.2, 2025: 5.1}
    reales = [((1 + tend[a]) / (1 + ipc[a] / 100) - 1) * 100 for a in sorted(tend)]
    assert r["valor_serie"] == pytest.approx(statistics.stdev(reales), abs=1e-3)
    assert r["anios_serie"] == [2022, 2023, 2024, 2025]


def test_crecimiento_sin_tendencia_usa_montos_por_tasa(cfg, empresa_a):
    """Si EMIS no trae la fila de tendencia, la alternativa lleva los ingresos a pesos con la tasa de cada año:
    es como EMIS calcula la tendencia, así que da el mismo resultado (salvo redondeo)."""
    c = json.loads(json.dumps(empresa_a))
    del c["ratios"]["net_sales_revenue_trend"]
    k = {r["indicador_id"]: r for r in calcular_todo({"cifras": c, "industria": "Maquinaria y autopartes", "kpis": []},
                                                      cfg)["kpis"]}
    r = k["crecimiento_real"]
    assert "tasa_resultados" in r["formula_calculo"]
    assert r["valor_serie"] == pytest.approx(9.36, abs=0.01)
    assert k["maq_volatilidad_ingresos"]["valor_serie"] == pytest.approx(13.47, abs=0.01)


def test_indicadores_con_ancla_del_plan(cfg, empresa_a):
    salida = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": [],
                            "metrica_ancla_plan": "EBIT"}, cfg)
    k = {r["indicador_id"]: r for r in salida["kpis"]}
    r = k["deuda_neta_sobre_ancla"]
    assert r["valor_serie"] == pytest.approx(2.8081, abs=1e-3)                       # EBITDA: banda del catálogo
    assert r["valor_ancla_plan"]["metrica_ancla"] == "EBIT"
    assert r["valor_ancla_plan"]["valor_serie"] == pytest.approx(5.0473, abs=1e-3)   # EBIT: al lado
    assert "valor_ancla_plan" not in k["cobertura_intereses"]                          # no usa el ancla
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"],
                         "metrica_ancla_plan": "EBIT"}, cfg)
    fila = next(f for f in s["filas"] if f["indicador_id"] == "deuda_neta_sobre_ancla")
    assert fila["banda"] == "medio" and fila["valor_ancla_plan"]["valor_serie"] == pytest.approx(5.0473, abs=1e-3)


def test_misma_ancla_no_duplica(cfg, empresa_a):
    salida = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "kpis": [],
                            "metrica_ancla_plan": "EBITDA"}, cfg)
    assert salida["metrica_ancla_plan"] is None or salida["metrica_ancla_plan"] == "EBITDA"
    assert all("valor_ancla_plan" not in r for r in salida["kpis"])


# ------------------------------------------------------------------ industria fuera del catálogo (selector v1.5)
PROPIOS_RENTING = [
    {"indicador_id": "prop_ventas_sobre_activo_fijo", "nombre": "Ventas sobre activo fijo", "alcance": "industria_propia",
     "eje": "Eficiencia del capital", "unidad": "x (multiplo)", "serie": "promedio_3_años", "direccion": "Mayor es mejor",
     "por_que": "Cuánto ingreso genera cada dólar del parque", "estado": "calculable",
     "formula_calculo": "{net_sales_revenue} / {property_plant_equipment}"},
    {"indicador_id": "prop_depreciacion_sobre_ventas", "nombre": "Depreciación sobre ventas", "alcance": "industria_propia",
     "eje": "Operacion", "unidad": "%", "serie": "promedio_3_años", "direccion": "Menor es mejor",
     "por_que": "Costo económico del parque", "estado": "calculable",
     "formula_calculo": "{adj_depreciation_impairment_ppe} / {net_sales_revenue} * 100"},
    {"indicador_id": "prop_reinversion_parque", "nombre": "Compra de equipos sobre depreciación",
     "alcance": "industria_propia", "eje": "Eficiencia del capital", "unidad": "x (multiplo)", "serie": "promedio_3_años",
     "direccion": "Mayor es mejor", "por_que": "Si el parque se renueva o envejece", "estado": "calculable",
     "formula_calculo": "-{purchase_of_ppe} / {adj_depreciation_impairment_ppe}"},
    {"indicador_id": "prop_margen_ebit", "nombre": "Margen EBIT", "alcance": "industria_propia", "eje": "Rentabilidad",
     "unidad": "%", "serie": "ultimo_año", "direccion": "Mayor es mejor", "por_que": "Ancla del plan para renting",
     "estado": "calculable", "formula_calculo": "{operating_profit} / {net_sales_revenue} * 100"},
    {"indicador_id": "prop_utilizacion_parque", "nombre": "Utilización del parque", "alcance": "industria_propia",
     "eje": "Operacion", "unidad": "%", "serie": "ultimo_año", "direccion": "Mayor es mejor",
     "por_que": "Equipos alquilados sobre equipos disponibles", "estado": "pedir_al_target", "formula_calculo": "",
     "motivo": "EMIS no trae unidades alquiladas"},
]


def _empresa_a_fuera(cfg, empresa_a, propios=PROPIOS_RENTING, kpis_catalogo=()):
    return calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "industria_tipo": "fuera_de_catalogo",
                          "industria_propia": {"nombre": "Renting de maquinaria y flotas",
                                               "por_que_no_hay_industria_del_catalogo": "x"},
                          "kpis": list(kpis_catalogo) + list(propios)}, cfg)


def _ids_industria(cfg, industria):
    return [i["indicador_id"] for i in cfg.catalogo["indicadores"] if i.get("industria") == industria
            and i["alcance"] == "industria"]


def test_fuera_de_catalogo_usa_generales_y_propios(cfg, empresa_a):
    de_maquinaria = _ids_industria(cfg, "Maquinaria y autopartes")
    salida = _empresa_a_fuera(cfg, empresa_a, kpis_catalogo=[{"indicador_id": de_maquinaria[0], "estado": "calculable"}])
    k = {r["indicador_id"]: r for r in salida["kpis"]}
    generales = [i["indicador_id"] for i in cfg.catalogo["indicadores"] if i["alcance"] == "general"]
    assert all(g in k for g in generales)
    assert not any(i in k for i in de_maquinaria)                      # los de la referencia no se calculan
    u = salida["kpis_utilizados"]
    assert u["origen_kpis_industria"] == "propuestos_por_selector"
    assert u["industria_propia"] == "Renting de maquinaria y flotas"
    assert u["industria_referencia"] == "Maquinaria y autopartes"
    assert len(u["industria"]) == 5 and sorted(u["generales"]) == sorted(generales)
    assert salida["industria_tipo"] == "fuera_de_catalogo" and salida["advertencias"] == []
    p = k["prop_ventas_sobre_activo_fijo"]
    assert p["origen"] == "industria_propia" and p["estado"] == "calculado" and p["direccion"] == "Mayor es mejor"
    assert p["valor_serie"] is not None
    assert k["prop_utilizacion_parque"]["estado"] == "pedir_al_target"
    ign = {i["indicador_id"]: i["motivo"] for i in salida["ignorados"]}
    assert "fuera del catálogo" in ign[de_maquinaria[0]]


def test_fuera_de_catalogo_sin_propios_vuelve_al_catalogo(cfg, empresa_a):
    salida = _empresa_a_fuera(cfg, empresa_a, propios=[])
    ids = {r["indicador_id"] for r in salida["kpis"]}
    assert all(i in ids for i in _ids_industria(cfg, "Maquinaria y autopartes"))
    assert salida["kpis_utilizados"]["origen_kpis_industria"] == "catalogo"
    assert salida["advertencias"] and "no propuso KPIs propios" in salida["advertencias"][0]


def test_fuera_de_catalogo_avisa_si_no_son_cinco(cfg, empresa_a):
    salida = _empresa_a_fuera(cfg, empresa_a, propios=PROPIOS_RENTING[:3])
    assert any("propuso 3 KPIs propios" in a for a in salida["advertencias"])


def test_propios_ignorados_si_la_industria_es_exacta(cfg, empresa_a):
    salida = calcular_todo({"cifras": empresa_a, "industria": "Maquinaria y autopartes", "industria_tipo": "exacta",
                            "kpis": PROPIOS_RENTING}, cfg)
    assert not any(r["indicador_id"].startswith("prop_") for r in salida["kpis"])
    assert {i["indicador_id"] for i in salida["ignorados"]} >= {p["indicador_id"] for p in PROPIOS_RENTING}
    assert salida["kpis_utilizados"]["origen_kpis_industria"] == "catalogo"


def test_scorecard_fuera_de_catalogo(cfg, empresa_a):
    salida = _empresa_a_fuera(cfg, empresa_a)
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"],
                         "industria_tipo": "fuera_de_catalogo", "industria_propia": "Renting de maquinaria y flotas",
                         "industria_selector": "Maquinaria y autopartes"}, cfg)
    filas = {f["indicador_id"]: f for f in s["filas"]}
    de_maquinaria = _ids_industria(cfg, "Maquinaria y autopartes")
    assert not any(i in filas for i in de_maquinaria)                     # sin puntos ciegos falsos
    prop = filas["prop_ventas_sobre_activo_fijo"]
    assert prop["banda"] == "sin_benchmark" and prop["bandera"] is None and prop["direccion"] == "Mayor es mejor"
    assert "Renting de maquinaria y flotas" in prop["motivo"]
    assert filas["prop_utilizacion_parque"]["pedir_al_target"] is True
    assert filas["cobertura_intereses"]["bandera"] == "roja"              # generales con rangos de la referencia
    assert s["industria_tipo"] == "fuera_de_catalogo" and s["industria_propia"] == "Renting de maquinaria y flotas"
    assert "INDUSTRIA FUERA DEL CATÁLOGO" in s["motivo_estado"]
    assert not any(p["indicador_id"].startswith("prop_") for p in s["puntos_ciegos"])



# ------------------------------------------------------------------ quién decide la industria (H1, opción A)
def test_manda_el_selector_si_es_valido(cfg):
    ind, d = decidir_industria({"industria_selector": "servicios financieros especializados",
                                "industria_sector": "Maquinaria y autopartes",
                                "industria_plan": "Maquinaria y autopartes"}, cfg)
    assert ind == "Servicios financieros especializados" and d["origen"] == "selector"
    assert "Sector priorizado" in d["motivo"] and "Maquinaria y autopartes" in d["motivo"]


def test_selector_invalido_cae_al_sector(cfg):
    ind, d = decidir_industria({"industria_selector": "Renting", "industria_sector": "Maquinaria y autopartes",
                                "industria_plan": "Servicios financieros especializados"}, cfg)
    assert ind == "Maquinaria y autopartes" and d["origen"] == "sector"
    assert "no es una industria del catálogo" in d["motivo"]


def test_sin_selector_ni_sector_usa_el_plan(cfg):
    ind, d = decidir_industria({"industria_selector": "ninguna", "industria_sector": None,
                                "industria_plan": {"valor": "Veterinarias y mascotas", "tipo": "proxy"}}, cfg)
    assert ind == "Veterinarias y mascotas" and d["origen"] == "plan"


def test_ninguna_opinion_valida(cfg):
    ind, d = decidir_industria({"industria_selector": "", "industria_sector": "", "industria_plan": "ninguna",
                                "industria": "Maquinaria y autopartes"}, cfg)
    assert ind == "Maquinaria y autopartes" and d["origen"] == "industria_recibida"   # sin opiniones: campo antiguo
    ind, d = decidir_industria({"industria_selector": "x", "industria_sector": "y"}, cfg)
    assert ind is None and d["origen"] == "ninguna"


def test_empresa_a_referencia_del_selector_manda_en_rangos_y_ancla(cfg, empresa_a):
    """Empresa A: el sector dice Maquinaria; el selector la ve como renting fuera del catálogo y elige como
    referencia Servicios financieros. Los generales y la métrica ancla siguen a la referencia del selector."""
    salida = calcular_todo({"cifras": empresa_a, "industria_selector": "Servicios financieros especializados",
                            "industria_sector": "Maquinaria y autopartes", "industria_plan": "Maquinaria y autopartes",
                            "industria_tipo": "fuera_de_catalogo", "industria_propia": {"nombre": "Renting de maquinaria"},
                            "kpis": PROPIOS_RENTING}, cfg)
    assert salida["industria"] == "Servicios financieros especializados"
    assert salida["industria_decision"]["origen"] == "selector"
    assert salida["metrica_ancla"] == "Utilidad antes de impuestos"
    assert salida["kpis_utilizados"]["industria_referencia"] == "Servicios financieros especializados"
    s = armar_scorecard({"industria": salida["industria"], "kpis": salida["kpis"], "industria_tipo": "fuera_de_catalogo",
                         "industria_propia": "Renting de maquinaria",
                         "industria_selector": "Servicios financieros especializados"}, cfg)
    filas = {f["indicador_id"]: f for f in s["filas"]}
    assert filas["deuda_neta_sobre_ancla"]["banda"] == "no_aplica"    # rango N/A de la referencia
    assert "El selector eligió" not in s["motivo_estado"]               # misma industria: sin aviso de discrepancia


# ------------------------------------------------------------- 26-nov: corridas de Empresa A y Empresa C en Azure

def test_ancla_del_plan_como_id_de_emis(cfg):
    # El planificador escribió la ancla con el id de EMIS (Empresa A: "operating_profit", Empresa C: "ebitda").
    assert cfg.ancla_desde_texto("operating_profit")[0] == "EBIT"
    assert cfg.ancla_desde_texto("ebitda")[0] == "EBITDA"
    assert cfg.ancla_desde_texto("profit_before_income_tax")[0] == "Utilidad antes de impuestos"
    assert cfg.ancla_desde_texto("Utilidad operacional")[0] == "EBIT"
    assert cfg.ancla_desde_texto("EBIT")[0] == "EBIT"


def test_ancla_id_llega_al_motor_y_al_scorecard(cfg, empresa_a):
    salida = calcular_todo({"cifras": empresa_a, "kpis": [], "industria_sector": "Maquinaria y autopartes",
                            "metrica_ancla_plan": "operating_profit"}, cfg)
    assert salida["metrica_ancla_plan"] == "EBIT"
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"],
                         "metrica_ancla_plan": "operating_profit"}, cfg)
    assert s["ancla_distinta"] is True            # EBIT del plan contra EBITDA del scorecard


@pytest.fixture(scope="module")
def empresa_c():
    return _cargar("cifras_compactas_empresa_c.json")


@pytest.fixture(scope="module")
def kpis_empresa_c(cfg, empresa_c):
    return calcular_todo({"cifras": empresa_c, "kpis": [], "industria_sector": "Aseo cosmeticos y pharma",
                          "metrica_ancla_plan": "ebitda"}, cfg)


def test_anio_abreviado_no_entra_como_cero(kpis_empresa_c):
    k = {x["indicador_id"]: x for x in kpis_empresa_c["kpis"]}["gasto_sga_sobre_ventas"]
    # 2025 viene abreviado en EMIS (gastos en 0.00): el promedio usa 2022-2024 y no 2023-2025 con un cero.
    assert k["anios_serie"] == [2022, 2023, 2024]
    assert k["anio_desfasado"] is True
    assert k["valor_serie"] == pytest.approx(41.4, abs=0.2)


def test_anio_abreviado_cambia_la_bandera_falsa(cfg, empresa_c, kpis_empresa_c):
    s = armar_scorecard({"industria": "Aseo cosmeticos y pharma", "kpis": kpis_empresa_c["kpis"],
                         "calidad": empresa_c["calidad"], "anios_faltantes": empresa_c["anios_faltantes"]}, cfg)
    fila = {f["indicador_id"]: f for f in s["filas"]}
    assert fila["gasto_sga_sobre_ventas"]["bandera"] == "amarilla"   # era verde con el cero de 2025


def test_falla_calidad_solo_en_kpis_que_usan_las_cuentas(cfg, empresa_c, kpis_empresa_c):
    s = armar_scorecard({"industria": "Aseo cosmeticos y pharma", "kpis": kpis_empresa_c["kpis"],
                         "calidad": empresa_c["calidad"], "anios_faltantes": empresa_c["anios_faltantes"]}, cfg)
    fila = {f["indicador_id"]: f for f in s["filas"]}
    # Días de cartera usa 2022-2024 y no toca la caja: la falla de caja de esos años no lo marca.
    assert fila["pharma_dias_cartera"]["falla_calidad"] is False
    # Conversión a caja usa el flujo operativo, que sí está en la regla de caja que falla en 2022-2024.
    assert fila["conversion_a_caja"]["falla_calidad"] is True
    # 2025 es un año abreviado: todo KPI que lo usa queda marcado.
    assert fila["margen_bruto"]["falla_calidad"] is True


def test_scorecard_explica_cada_bandera(cfg, kpis_empresa_a):
    # 2.6: qué mide cada indicador (catálogo) y por qué tiene su bandera (plantilla fija, sin agente).
    salida, _ = kpis_empresa_a
    s = armar_scorecard({"industria": "Maquinaria y autopartes", "kpis": salida["kpis"]}, cfg)
    con_bandera = [f for f in s["filas"] if f["bandera"]]
    assert con_bandera
    for f in con_bandera:
        if f["origen"] == "catalogo":
            assert f["que_mide"] and f["como_se_calcula"], f["indicador_id"]
        assert f["justificacion_bandera"].startswith(("Vale ", "No significativo")), f["indicador_id"]
    for f in s["filas"]:
        if f["bandera"] == "roja" and not f.get("no_significativo"):
            assert "corte" in f["justificacion_bandera"]
    sin = [f for f in s["filas"] if not f["bandera"]]
    assert all(f["justificacion_bandera"] is None for f in sin)
