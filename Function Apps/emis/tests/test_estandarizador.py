"""Pruebas del estandarizador. Correr con:  python -m pytest -q"""

import json
import os

import pytest

from emis_estandarizador import ErrorEntrada, Estandarizador, estandarizar

DATOS = os.path.join(os.path.dirname(__file__), "datos")


def _cargar(nombre):
    with open(os.path.join(DATOS, nombre), encoding="utf-8") as f:
        return json.load(f)


def _fila(filas, id_):
    return next(f for f in filas if f["id"] == id_)


@pytest.fixture(scope="module")
def empresa_b():
    return estandarizar(_cargar("cifras_emis_empresa_b.json"))


@pytest.fixture(scope="module")
def empresa_d():
    return estandarizar(_cargar("cifras_emis_empresa_d_simulado.json"))


# ---------------------------------------------------------------- Empresa B (inglés, salida de DI anonimizada)

def test_empresa_b_metadata_y_empresa(empresa_b):
    assert empresa_b["metadata"]["idioma_reporte"] == "en"
    assert empresa_b["empresa"]["nit"] == "900000002"
    assert empresa_b["empresa"]["emis_id"] == "1000002"
    assert empresa_b["empresa"]["fecha_constitucion"] == "2005-03-14"
    assert "Mosquera" in empresa_b["empresa"]["sede"]


def test_empresa_b_estados_completos(empresa_b):
    ef = empresa_b["estados_financieros"]
    assert len(ef["estado_resultados"]) == 19
    assert len(ef["balance_general"]) == 41
    assert len(ef["flujo_de_caja"]) == 22
    assert _fila(ef["estado_resultados"], "gross_profit")["valores"]["2025"] == 13784.82
    assert empresa_b["filas_no_reconocidas"] == []


def test_empresa_b_provisiones_por_padre(empresa_b):
    balance = empresa_b["estados_financieros"]["balance_general"]
    assert _fila(balance, "non_current_provisions")["valores"]["2020"] == 220.12
    assert _fila(balance, "current_provisions")["valores"]["2025"] == 829.0


def test_empresa_b_tasas_por_estado(empresa_b):
    p2025 = next(p for p in empresa_b["estados_financieros"]["periodos"] if p["anio"] == 2025)
    assert p2025["tasa_resultados"] == 4052.71
    assert p2025["tasa_balance"] == 3757.08
    assert p2025["inicio"] == "2025-01-01" and p2025["fin"] == "2025-12-31"


def test_empresa_b_porcentajes_como_fraccion(empresa_b):
    margen = _fila(empresa_b["ratios"]["rentabilidad"], "ebitda_margin")
    assert margen["valores"]["2021"] == pytest.approx(0.1689)
    tendencia = _fila(empresa_b["ratios"]["tendencias_de_crecimiento"], "net_sales_revenue_trend")
    assert tendencia["valores"]["2023"] is None


def test_empresa_b_fila_partida_reparada(empresa_b):
    partida = next(p for p in empresa_b["empresas_similares"] if p["nombre"].endswith("Sucursal Colombia"))
    assert partida["nombre"] == "Comparable 5 Sucursal Colombia"
    assert partida["roe"] == pytest.approx(0.5379)
    assert partida["anio_fiscal"] == 2025
    assert len(empresa_b["empresas_similares"]) == 10


def test_empresa_b_calidad(empresa_b):
    calidad = empresa_b["calidad"]
    assert calidad["anios_faltantes"] == [2022]
    caja = next(v for v in calidad["validaciones"] if v["id"] == "caja_final")
    assert caja["fallas"] == ["2021"]          # dato dudoso del propio EMIS
    assert calidad["estado"] == "error"
    resumen = next(v for v in calidad["validaciones"] if v["id"] == "resumen_vs_estados")
    assert resumen["fallas"] == []


# --------------------------------------------------- Empresa D (español, entrada simulada)

def test_empresa_d_idioma_y_empresa(empresa_d):
    assert empresa_d["metadata"]["idioma_reporte"] == "es"
    assert empresa_d["empresa"]["fecha_constitucion"] == "2012-10-17"
    assert empresa_d["empresa"]["nit"] == "900000004"


def test_empresa_d_secciones_ausentes(empresa_d):
    assert "flujo_de_caja" in empresa_d["calidad"]["secciones_ausentes"]
    assert empresa_d["estados_financieros"]["flujo_de_caja"] == []
    assert len(empresa_d["estados_financieros"]["estado_resultados"]) == 12


def test_empresa_d_textos_normalizados(empresa_d):
    detalles = empresa_d["estados_financieros"]["detalles_reporte"]
    assert detalles["statement_type"]["valores"]["2025"] == "anual_individual"
    assert detalles["units"]["valores"]["2025"] == "usd_miles"


# ------------------------------------------------------------------------ entrada inválida

def test_entrada_sin_tablas():
    with pytest.raises(ErrorEntrada):
        estandarizar({"archivo_origen": "x.pdf", "tablas": []})


# ------------------------------------------------------------- cambios v1.1

def test_coma_decimal_se_rechaza():
    from emis_estandarizador.utilidades import parsear_numero
    assert parsear_numero("49,86%") is None
    assert parsear_numero("1.234,56") is None
    assert parsear_numero("1,234.56") == (1234.56, "")
    assert parsear_numero("2,345") == (2345.0, "")


def test_cifras_compactas(empresa_b):
    c = empresa_b["cifras_compactas"]
    assert c["estados"]["gross_profit"]["2025"] == 13784.82
    assert c["ratios"]["ebitda_margin"]["2021"] == pytest.approx(0.1689)
    assert c["anios_faltantes"] == [2022]
    assert c["calidad"]["fallas"]["caja_final"] == ["2021"]


# ------------------------------------------------------------- cambios v1.2 (catálogo 1.1)

@pytest.fixture(scope="module")
def empresa_a():
    return estandarizar(_cargar("cifras_emis_empresa_a.json"))


def test_empresa_a_espanol_sin_filas_de_estados_perdidas(empresa_a):
    """El reporte EMIS en español dejaba 112 filas sin reconocer (deuda, caja, gastos financieros, flujo)."""
    assert empresa_a["metadata"]["idioma_reporte"] == "es"
    assert empresa_a["calidad"]["filas_estados_no_reconocidas"] == 0
    assert empresa_a["calidad"]["cuentas_clave_faltantes"] == []
    e = empresa_a["cifras_compactas"]["estados"]
    assert e["finance_expenses"]["2025"] == -25575.04
    assert e["current_loans_and_borrowings"]["2025"] == 93531.08
    assert e["share_premium"]["2025"] == 13137.24
    assert e["purchase_of_ppe"]["2025"] == -101060.20
    assert e["net_cash_flow_operating"]["2023"] == 57575.76


def test_empresa_a_ceros_de_flujo_sin_detalle(empresa_a):
    e = empresa_a["cifras_compactas"]["estados"]
    assert e["purchase_of_ppe"]["2021"] is None      # EMIS trae 0.00 con inversión total distinta de cero
    assert e["net_cash_flow_investing"]["2021"] == -44492.40
    # Bloque vacío: efectivo generado por la operación y sus ajustes en 0.00, con flujo operativo distinto de cero
    assert e["cash_generated_from_operations"]["2021"] is None
    assert e["adj_depreciation_impairment_ppe"]["2021"] is None
    assert e["cf_net_profit"]["2021"] == 6706.84
    # Un 0.00 suelto con detalle alrededor se respeta
    assert e["repayment_of_borrowings"]["2022"] == 0.0


def test_empresa_a_bloques_en_parrafos(empresa_a):
    """El EMIS en español trae moneda, accionistas, filiales y ejecutivos como párrafos, no como tabla."""
    assert empresa_a["cifras_compactas"]["moneda_original"] == "cop_miles"
    info = empresa_a["informacion_basica"]
    assert info["accionistas"] == ["Accionista 1"]
    assert info["subsidiarias"] == ["Subsidiaria 1 S.A.S"]            # sufijo partido en dos párrafos
    assert info["revisor_fiscal"][0].startswith("Firma Auditora")
    ejecutivos = empresa_a["ejecutivos_clave"]
    assert len(ejecutivos) == 16                                   # el bloque cruza un salto de página
    assert all("Copyright" not in e["nombre"] and "EMIS" not in e["nombre"] for e in ejecutivos)
    assert ejecutivos[0] == {"nombre": "Persona 1", "cargo": "Representante Legal"}


def test_empresa_a_ficha_y_descripcion(empresa_a):
    """Ficha con varios 'etiqueta: valor' pegados en un párrafo; descripción y productos en una tabla de dos
    columnas; ejecutivos en tablas: nada queda como fila no reconocida."""
    e = empresa_a["empresa"]
    assert e["emis_id"] == "1000001" and e["nit"] == "900000001"
    assert e["forma_legal"] == "S.A.S." and e["estado_operacional"] == "Operacional"
    assert e["fecha_constitucion"] == "2001-02-03"
    assert e["sede"].startswith("Calle 1 # 2 - 3") and not e["sede"].endswith("Mapa")
    assert e["telefono"] == "+57-60-1-000-0001" and e["email"] == "contacto@empresa-a.example"
    d = empresa_a["descripcion_negocio"]
    assert d["descripcion"].startswith("Empresa A es filial") and d["descripcion"].endswith("bien.")
    assert d["productos_principales"].startswith("Alquiler de maquinaria pesada")
    assert empresa_a["informacion_basica"]["capital_registrado"] == "COP 4,055,160,000 (2024)"
    assert empresa_a["filas_no_reconocidas"] == []


def test_parrafos_con_titulo_partido_y_pares_pegados():
    entrada = {"tablas": [], "parrafos": [
        "Forma Legal: S.A.S. Estatus Operacional: Operacional EMISid: 123 CO-NIT: 900 Fecha de Incorporación: 1 de enero de 2010",
        "Company Tear Sheet -", "Key Executives", "Ana Perez", "Legal Representative", "FISCAL PERIOD"]}
    est = Estandarizador()
    est._reiniciar()
    est._procesar_parrafos(entrada["parrafos"])
    assert est.empresa["nit"] == "900" and est.empresa["fecha_constitucion"] == "2010-01-01"
    assert est.textos["ejecutivos_clave"] == [{"nombre": "Ana Perez", "cargo": "Legal Representative"}]


def test_empresa_a_tasas_secciones_y_empleados(empresa_a):
    c = empresa_a["cifras_compactas"]
    assert c["tasas"]["2023"] == {"resultados": 4325.05, "balance": 3822.05, "flujo": 4325.05}
    assert c["secciones"]["total_assets"] == "balance"
    assert c["secciones"]["operating_profit"] == "resultados"
    assert c["secciones"]["purchase_of_ppe"] == "flujo"
    assert c["empleados"] == {"valor": 65.0, "anio": 2026, "texto": "65 (2026)"}


def test_empresa_a_patrimonio_con_prima_cuadra(empresa_a):
    regla = next(v for v in empresa_a["calidad"]["validaciones"] if v["id"] == "patrimonio")
    assert regla["evaluados"] == 5 and regla["fallas"] == []


def test_cuentas_clave_faltantes_se_reportan(empresa_d):
    assert "deuda_financiera" in empresa_d["calidad"]["cuentas_clave_faltantes"]
    assert any(a["codigo"] == "cuentas_clave_faltantes" for a in empresa_d["calidad"]["advertencias"])


# ------------------------------------------------------------- cambios v1.3: año abreviado por EMIS

@pytest.fixture(scope="module")
def empresa_c():
    return estandarizar(_cargar("cifras_emis_empresa_c.json"))


def test_empresa_c_2025_abreviado_pasa_ceros_a_null(empresa_c):
    c = empresa_c["cifras_compactas"]
    assert list(c["calidad"]["anios_parciales"]) == ["2025"]
    for id_ in ("selling_and_distribution_expenses", "administrative_expenses", "property_plant_equipment",
                "income_tax"):
        assert c["estados"][id_]["2025"] is None, id_
        assert c["estados"][id_]["2024"] not in (None, 0)
    # Los totales y las cuentas con dato real de 2025 se conservan.
    assert c["estados"]["total_assets"]["2025"] == pytest.approx(24920.07)
    assert c["estados"]["operating_profit"]["2025"] == pytest.approx(10783.56)
    assert c["estados"]["net_sales_revenue"]["2025"] == pytest.approx(49688.19)
    # Las validaciones quedan como las reportó EMIS.
    assert empresa_c["calidad"]["estado"] == "error"
    assert "2025" in c["calidad"]["fallas"]["activo_total"]
    assert any(a["codigo"] == "anio_abreviado" for a in empresa_c["calidad"]["advertencias"])
    assert any(x["tipo"] == "anio_abreviado" for x in empresa_c["calidad"]["correcciones"])


def test_cuentas_por_regla_solo_de_reglas_con_falla(empresa_c):
    cuentas = empresa_c["cifras_compactas"]["calidad"]["cuentas_por_regla"]
    assert set(cuentas) == set(empresa_c["cifras_compactas"]["calidad"]["fallas"])
    assert "total_assets" in cuentas["activo_total"]
    assert "property_plant_equipment" in cuentas["activo_total"]   # cuelga de non_current_assets
    assert "net_sales_revenue" not in cuentas["activo_total"]


def test_empresa_b_ceros_reales_no_se_anulan(empresa_b):
    # Empresa B 2021 no cuadra la caja final, pero su balance sí cuadra: sus ceros son datos.
    assert empresa_b["cifras_compactas"]["calidad"]["anios_parciales"] == {}
    assert empresa_b["cifras_compactas"]["estados"]["current_provisions"]["2021"] == 0


def test_empresa_a_sin_anio_abreviado(empresa_a):
    assert empresa_a["cifras_compactas"]["calidad"]["anios_parciales"] == {}
    assert empresa_a["cifras_compactas"]["calidad"]["cuentas_por_regla"] == {}


# ------------------------------------------------------------- 2026-12-01: años de una tabla continuada

def test_empresa_c_flujo_alineado_por_caja(empresa_c):
    # El flujo de efectivo (pág. 8) viene sin fila de años y con una columna menos: cubre 2021-2024, no 2022-2025.
    c = empresa_c["cifras_compactas"]
    assert "caja_flujo_vs_balance" not in c["calidad"]["fallas"]
    assert c["estados"]["dividends_paid"]["2021"] == pytest.approx(-1292.7)
    assert "2025" not in c["estados"]["cash_end_of_period"]
    assert any(x["tipo"] == "anios_alineados_por_caja" for x in empresa_c["calidad"]["correcciones"])


def test_empresa_b_sin_realinear_por_caja(empresa_b):
    # La falla de caja de Empresa B 2021 no viene de una tabla continuada: no se toca.
    assert not any(x["tipo"] == "anios_alineados_por_caja" for x in empresa_b["calidad"]["correcciones"])
