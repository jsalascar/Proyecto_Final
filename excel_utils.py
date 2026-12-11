from openpyxl import load_workbook
import re


def obtener_anio(periodo):
    anios = re.findall(r"\d{4}", str(periodo))

    if not anios:
        raise ValueError("Periodo no valido")

    return int(anios[-1])


def leer_plan(archivo):
    libro = load_workbook(archivo, data_only=True)

    try:
        hoja = libro.active

        if "Solicitud de Fondos" not in str(hoja["A2"].value):
            raise ValueError("El archivo no es un plan de inversion")

        detalles = []

        for fila in range(15, hoja.max_row + 1):
            detalle = hoja.cell(fila, 1).value

            if not detalle:
                continue

            cantidad = hoja.cell(fila, 9).value
            precio = hoja.cell(fila, 10).value

            detalles.append({
                "detalle": str(detalle),
                "proveedor": str(hoja.cell(fila, 7).value or ""),
                "proforma": str(hoja.cell(fila, 8).value or ""),
                "cantidad": float(cantidad),
                "precio_unitario": float(precio),
                "subtotal": round(float(cantidad) * float(precio), 2)
            })

        if not detalles:
            raise ValueError("El plan no contiene detalles")

        return {
            "codigo": str(hoja["B5"].value or "").strip(),
            "nombre": str(hoja["B6"].value or ""),
            "encargado": str(hoja["B7"].value or ""),
            "periodo": str(hoja["B8"].value),
            "anio": obtener_anio(hoja["B8"].value),
            "descripcion": str(hoja["C10"].value or ""),
            "detalles": detalles,
            "monto_solicitado": round(
                sum(d["subtotal"] for d in detalles), 2
            )
        }

    finally:
        libro.close()


def leer_liquidacion(archivo):
    libro = load_workbook(archivo, data_only=True)

    try:
        hoja = libro.active

        if "Informe de liquidación" not in str(hoja["A2"].value):
            raise ValueError("El archivo no es una liquidacion")

        detalles = []

        for fila in range(17, hoja.max_row + 1):
            detalle = hoja.cell(fila, 1).value

            if not detalle:
                continue

            requerido = float(hoja.cell(fila, 9).value or 0)
            aplicado = float(hoja.cell(fila, 10).value or 0)

            detalles.append({
                "detalle": str(detalle),
                "proveedor": str(hoja.cell(fila, 7).value or ""),
                "factura": str(hoja.cell(fila, 8).value or ""),
                "requerido": requerido,
                "aplicado": aplicado,
                "faltante": round(requerido - aplicado, 2)
            })

        if not detalles:
            raise ValueError("La liquidacion no contiene detalles")

        asignado = float(hoja["B9"].value)

        aplicado = round(
            sum(d["aplicado"] for d in detalles), 2
        )

        return {
            "codigo": str(hoja["B5"].value or "").strip(),
            "nombre": str(hoja["B6"].value or ""),
            "encargado": str(hoja["B7"].value or ""),
            "periodo": str(hoja["B8"].value),
            "anio": obtener_anio(hoja["B8"].value),
            "descripcion": str(hoja["C11"].value or ""),
            "detalles": detalles,
            "monto_asignado": asignado,
            "monto_aplicado": aplicado,
            "sobrante": round(asignado - aplicado, 2)
        }

    finally:
        libro.close()