"""Genera un JSON con la forma de Document Intelligence a partir de las tablas del reporte EMIS de Empresa D (español).
Sirve solo para probar el idioma y una empresa con menos cuentas; no reemplaza una extracción real."""
import json

def tabla(pagina, filas):
    ncols = max(len(f) for f in filas)
    cells = []
    for r, f in enumerate(filas):
        for c in range(ncols):
            txt = f[c] if c < len(f) else ""
            cells.append({"rowIndex": r, "columnIndex": c, "content": txt, "kind": "content"})
    return {"rowCount": len(filas), "columnCount": ncols, "cells": cells, "boundingRegions": [{"pageNumber": pagina}]}

A5 = ["NOMBRE", "2021", "2022", "2023", "2024", "2025"]
def fila(txt):
    partes = txt.split("|")
    return [p.strip() for p in partes]

tablas = [
 tabla(2, [["Hoja Resumen de Compañía", "3"], ["Información de Contacto", "3"], ["Datos Financieros Claves", "3"], ["Ratios", "8"], ["Limitaciones de Responsabilidad", "11"]]),
 tabla(3, [["Hoja Resumen de Compañía - Información de Contacto", ""], ["Nombre Completo: Empresa D S.A.S.", "Casa Matriz"], ["", "Carrera 1 2 B 3 Oficina 4 Medellín; Antioquia; Colombia;"],
           ["Estado: No cotizada", "Mapa"], ["Forma Legal: S.A.S.", "Teléfono: +57-60-1-000-0004"], ["Estatus Operacional: Operacional", "Correo Electrónico: contacto@empresa-d.example"],
           ["EMISid: 1000004", ""], ["CO-NIT: 900000004", ""], ["Fecha de Incorporación: 17 de octubre de 2012", ""]]),
 tabla(3, [fila(x) for x in """PERÍODO FISCAL|Y-2022 INDIV.|Y-2023 INDIV.|Y-2024 INDIV.|Y-2025 INDIV.
||||
Total Ingreso Operativo|8,692|8,705|6,980|5,744
Ingresos netos por ventas|8,692|8,705|6,980|5,744
Utilidad bruta|4,334|5,038|3,406|2,963
Margen De Ganancia Bruta|49.86%|57.88%|48.80%|51.59%
Ganancia operativa (EBIT)|-141|561|138|-187
Margen Operacional|-1.62%|6.45%|1.98%|-3.26%
Ganancia (Pérdida) Neta|-151|369|-146|-187
Margen Neto|-1.73%|4.24%|-2.10%|-3.26%
Activos Totales|1,559|2,303|2,044|2,757""".split("\n")]),
 tabla(4, [fila(x) for x in """PERÍODO FISCAL|Y-2022 INDIV.|Y-2023 INDIV.|Y-2024 INDIV.|Y-2025 INDIV.
||||
Activos Corrientes|1,382|2,155|1,995|2,432
Pasivos Totales|1,034|1,225|770|2,142
Deuda Neta|0|0|0|0
Proveedor|Medellin Chamber of Commerce|Medellin Chamber of Commerce|Medellin Chamber of Commerce|Medellin Chamber of Commerce""".split("\n")]),
 tabla(4, [fila(x) for x in """COMPAÑÍA|TOTAL INGRESO OPERATIVO|GANANCIA OPERATIVA (EBIT)|GANANCIA (PÉRDIDA) NETA|RENDIMIENTO SOBRE LOS ACTIVOS (%)|RENDIMIENTO SOBRE EL CAPITAL (%)|UTILIDAD POR ACCIÓN|FECHA DE REFERENCIA DEL PRECIO|AÑO FISCAL
Comparable 1|3,127,440|0|564|101.70|N/D|||2022
Comparable 2|1,606,952|72,172|35,632|2.10|6.79|||2025
Comparable 3|1,184,392|0|0|N/D|N/D|||2025
Comparable 4|1,140,124|81,460|36,096|3.50|8.06|||2025
Comparable 5|1,010,324|95,164|4,888|0.32|1.04|||2025
Comparable 6|867,784|54,136|-3,524|-0.49|-1.60|||2025
Comparable 7|764,252|89,828|31,860|6.40|8.80|||2025
Comparable 8|701,172|76,436|42,932|11.43|20.88|||2025
Comparable 9|629,780|39,736|-2,668|-0.76|236.79|||2025""".split("\n")]),
 tabla(5, [["Comparable 10", "608,688", "4,484", "-3,124", "-4.24", "-53.12", "2025"]]),
 tabla(6, [A5] + [fila(x) for x in """Tipo de Estado Financiero|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.
Fecha final del período|2021-12-31|2022-12-31|2023-12-31|2024-12-31|2025-12-31
Proveedor|Medellin Chamber of Commerce|Medellin Chamber of Commerce|Medellin Chamber of Commerce|Medellin Chamber of Commerce|Medellin Chamber of Commerce
Unidades|Miles USD|Miles USD|Miles USD|Miles USD|Miles USD""".split("\n")]),
 tabla(6, [["", "", "", "", "", ""], ["Estado de Resultados", "", "", "", "", ""], A5] + [fila(x) for x in """Tipo de Moneda utilizado para la conversión de la moneda (IFRS)|3,743.09|4,255.44|4,325.05|4,071.35|4,052.71
Total Ingreso Operativo|6,484.00|8,692.24|8,704.64|6,980.40|5,743.68
Ingresos netos por ventas|6,484.00|8,692.24|8,704.64|6,980.40|5,743.68
Costo de mercancías vendidas|-2,814.60|-4,358.56|-3,666.64|-3,574.12|-2,780.60
Utilidad bruta|3,669.36|4,333.68|5,038.00|3,406.28|2,963.08
Gastos de venta y distribución|-3,406.96|-4,351.00|-4,202.44|-4,061.20|-4,461.20
Ganancia operativa (EBIT)|169.20|-140.92|561.12|138.28|-187.12
Otros resultados no operativos netos|-93.24|-123.60|24.48|508.60|1,311.04
Otros ingresos|154.32|272.08|107.48|729.16|1,557.44
Otros gastos|-247.56|-395.68|-83.00|-220.60|-246.44
Ganancias antes de impuestos|105.44|-150.68|369.16|-146.32|-187.12
Ganancias después de impuestos|105.44|-150.68|369.16|-146.32|-187.12
Ganancia (Pérdida) Neta|105.44|-150.68|369.16|-146.32|-187.12""".split("\n")]),
 tabla(6, [A5] + [fila(x) for x in """Tipo de Moneda utilizado para la conversión de la moneda (IFRS)|3,981.16|4,810.20|3,822.05|4,409.15|3,757.08
Activos Totales|2,162.40|1,558.84|2,302.88|2,044.28|2,757.44
Activos no corrientes|215.32|176.92|147.88|48.92|325.12
Propiedad, planta y equipo|215.32|176.92|147.88|48.92|325.12
Activos Corrientes|1,947.08|1,381.88|2,155.04|1,995.36|2,432.36
Total de patrimonio y pasivos|2,162.40|1,558.84|2,302.88|2,044.28|2,757.44
Total de patrimonio|795.00|524.68|1,078.04|1,273.92|615.56
Pasivos Totales|1,367.40|1,034.16|1,224.88|770.32|2,141.88
Pasivos no corrientes|644.36|480.24|297.24|164.24|0.00
Pasivos Corrientes|723.04|553.92|927.64|606.12|2,141.88""".split("\n")]),
 tabla(7, [A5] + [fila(x) for x in """Tipo de Estado Financiero|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.
Fecha inicial del periodo de reporte|2021-01-01|2022-01-01|2023-01-01|2024-01-01|2025-01-01
Fecha final del período|2021-12-31|2022-12-31|2023-12-31|2024-12-31|2025-12-31
Unidades originales como se reportó|COP Miles|COP Miles|COP Miles|COP Miles|COP Miles
Fuente|C.C. Medellin - EEFF|C.C. Medellin - EEFF|C.C. Medellin - EEFF|C.C. Medellin - EEFF|C.C. Medellin - EEFF""".split("\n")]),
 tabla(8, [A5] + [fila(x) for x in """Tipo de Estado Financiero|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.
Fecha final del período|2021-12-31|2022-12-31|2023-12-31|2024-12-31|2025-12-31
Proveedor|Medellin Chamber of Commerce|Medellin Chamber of Commerce|Medellin Chamber of Commerce|Medellin Chamber of Commerce|Medellin Chamber of Commerce
Unidades|Miles USD|Miles USD|Miles USD|Miles USD|Miles USD""".split("\n")]),
 tabla(8, [A5] + [fila(x) for x in """Tipo de Moneda utilizado para la conversión de la moneda (IFRS)|3,743.09|4,255.44|4,325.05|4,071.35|4,052.71
Ratios de Rentabilidad|||||
Rendimiento Sobre Los Activos (ROA)|4.58%|-8.55%|18.14%|-6.61%|-7.32%
Rendimiento Sobre Activos Anualizado|4.58%|-8.55%|18.14%|-6.61%|-7.32%
Rendimiento Sobre El Patrimonio (ROE)|12.47%|-25.41%|38.75%|-10.61%|-32.79%
Rendimiento Sobre El Patrimonio Anualizado|12.47%|-25.41%|38.75%|-10.61%|-32.79%
Rendimiento Sobre El Capital Empleado|11.05%|-12.41%|46.17%|8.88%|-32.79%
Margen De Ganancia Bruta|56.59%|49.86%|57.88%|48.80%|51.59%
Margen Operacional|2.61%|-1.62%|6.45%|1.98%|-3.26%
Margen Neto|1.63%|-1.73%|4.24%|-2.10%|-3.26%
ROA Operativo|7.36%|-8.00%|27.57%|6.25%|-7.32%
Ratios de Eficiencia|||||
Rotación Del Activo Corriente|3.13x|5.56x|4.57x|3.23x|2.55x
Rotación Del Activo No Corriente|28.31x|43.46x|66.61x|131.74x|19.06x
Rotación De Activos|2.82x|4.93x|4.28x|3.15x|2.25x
Rotación Del Capital De Trabajo|4.98x|9.29x|8.03x|4.64x|21.33x
Proporción De Exportación|0.00%|0.00%|0.00%|0.00%|0.00%
Cifras de valoración|||||
Efectivo Neto|-1,454.36|-1,169.00|-1,082.40|-834.24|-1,985.64
Capital De Trabajo|1,301.88|935.92|1,084.64|1,504.52|269.28
Capital Empleado|1,530.88|1,135.92|1,215.32|1,557.48|570.68
Ratios de Liquidez|||||
Razón De Liquidez|2.69x|2.49x|2.32x|3.29x|1.14x
Modelo Z-Score de Altman|4.63|3.44|5.64|5.75|0.50""".split("\n")]),
 tabla(9, [fila(x) for x in """Pasivos Corrientes / Pasivos No Corrientes|1.12x|1.15x|3.12x|3.69x|
Deuda / Activos|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Deuda/Capital|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Deuda Largo Plazo/Capital Empleado|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Activos/Patrimonio|272.00%|297.11%|213.62%|160.47%|447.95%
Ratios de Tendencia de Crecimiento|||||
Tendencia De Los Ingresos Netos|68.21%|52.41%|1.78%|-24.51%|-18.09%
Tendencia De Los Ingresos Operacionales|68.21%|52.41%|1.78%|-24.51%|-18.09%
Tendencia De La Utilidad Bruta|64.49%|34.27%|18.15%|-36.35%|-13.41%
Tendencia De La Utilidad Operacional|2,251.81%|-194.69%|-504.70%|-76.80%|-234.71%
Tendencia De La Utilidad Neta|305.04%|-262.49%|-348.97%|-137.32%|27.29%
Tendencia Propiedad, Planta Y Equipo Neto (PP&E)|-33.44%|-0.72%|-33.59%|-61.83%|466.23%
Tendencia De Los Activos Totales|27.84%|-12.90%|17.38%|2.41%|14.94%
Tendencia Del Patrimonio Neto|14.25%|-20.26%|63.26%|36.33%|-58.83%
Ratios de rendimiento|||||
Razón Flujo De Caja Operativo/Ingresos|0.00%|0.00%|0.00%|0.00%|0.00%
Razón Flujo De Caja Operativo/Activos|0.00%|0.00%|0.00%|0.00%|0.00%
Razón Flujo De Caja Operativo/Patrimonio|0.00%|0.00%|0.00%|0.00%|0.00%
Razón Flujo De Caja Operativo/Utilidad Operacional|0.00%|0.00%|0.00%|0.00%|0.00%
Proporciones de tamaño común|||||
Relación Efectivo/Total Activos|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Cuentas Por Cobrar/Activos Totales|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Inventario/Total Activos|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Activo fijo/Total activo|9.96%|11.35%|6.42%|2.39%|11.79%
Relación Pasivo Corriente/Pasivo total|52.88%|53.56%|75.73%|78.68%|100.00%
Razón Salarios Y Prestaciones Laborales/ Ventas|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Gastos Administrativos/Ventas|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Depreciación Y Amortización/Ventas|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Intereses Pagados/Ventas|0.00%|0.00%|0.00%|0.00%|0.00%
Relación Impuesto A La Renta/Ventas|0.00%|0.00%|0.00%|0.00%|0.00%
Más Inforciones|||||""".split("\n")] + [A5] + [fila(x) for x in """Todos los ratios calculados por EMIS|||||
Tipo de Estado Financiero|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.|Anual, Indiv.""".split("\n")]),
 tabla(10, [fila(x) for x in """Fecha inicial del periodo de reporte|2021-01-01|2022-01-01|2023-01-01|2024-01-01|2025-01-01
Fecha final del período|2021-12-31|2022-12-31|2023-12-31|2024-12-31|2025-12-31
Unidades originales como se reportó|COP Miles|COP Miles|COP Miles|COP Miles|COP Miles
Fuente|C.C. Medellin - EEFF|C.C. Medellin - EEFF|C.C. Medellin - EEFF|C.C. Medellin - EEFF|C.C. Medellin - EEFF""".split("\n")]),
]
salida = {"archivo_origen": "EMPRESA_D_EMIS.pdf", "fecha_extraccion": "simulado", "modelo": "prebuilt-layout", "tablas": tablas}
json.dump(salida, open("tests/datos/cifras_emis_empresa_d_simulado.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("tablas", len(tablas))
