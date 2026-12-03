"""Pruebas del Excel del modelo de valoración (ruta exportar_excel). Correr con:  python -m pytest -q"""
import base64
import io
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import configuracion  # noqa: E402
from excel_modelo import exportar_excel  # noqa: E402

DATOS = os.path.join(os.path.dirname(__file__), "datos", "excel_empresa_c.json")


@pytest.fixture(scope="module")
def salida():
    with open(DATOS, encoding="utf-8") as f:
        payload = json.load(f)
    return exportar_excel(payload, configuracion.cargar())


def test_tres_hojas_y_resumen(salida):
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(base64.b64decode(salida["xlsx_base64"])))
    assert wb.sheetnames == ["Guía", "Supuestos", "Valoración", "Retornos"]
    assert salida["nombre"] == "Empresa_C_modelo_valoracion.xlsx"
    r = salida["resumen"]
    assert r["palancas_con_formula"] == ["P1", "P2", "P3", "P4"] and r["palancas_con_delta_fijo"] == []
    assert len(r["escenarios_de_retorno"]) == 6
    # El puente del EBITDA es una fórmula viva sobre Supuestos, no un número copiado.
    ws = wb["Valoración"]
    formulas_puente = [c.value for fila in ws.iter_rows() for c in fila
                       if isinstance(c.value, str) and c.value.startswith("=MAX(0,")]
    assert len(formulas_puente) == 4 and all("Supuestos!" in f for f in formulas_puente)


def test_los_controles_cuadran_con_la_function(salida, tmp_path):
    formulas = pytest.importorskip("formulas")
    ruta = tmp_path / "modelo.xlsx"
    ruta.write_bytes(base64.b64decode(salida["xlsx_base64"]))
    sol = formulas.ExcelModel().loads(str(ruta)).finish().calculate()
    assert salida["controles"]
    for c in salida["controles"]:
        hoja, celda = c["celda"].rsplit("!", 1)
        v = sol[f"'[modelo.xlsx]{hoja.strip(chr(39)).upper()}'!{celda.replace('$', '')}"].value[0][0]
        tolerancia = 1e-5 if c["descripcion"].startswith("TIR") else 0.1
        assert abs(v) <= tolerancia, (c["descripcion"], v)


def test_sin_retorno_no_hay_modelo():
    with open(DATOS, encoding="utf-8") as f:
        payload = json.load(f)
    payload["valoracion"]["calculo"]["retorno"] = {}
    with pytest.raises(ValueError):
        exportar_excel(payload, configuracion.cargar())
