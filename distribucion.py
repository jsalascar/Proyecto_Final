from database import db
from datetime import date
import unicodedata


porcentajes_instituciones = {
    "deportes del canton": 5,
    "limpieza playa": 4,
    "imas": 2,
    "ccss": 2,
    "bomberos": 2,
    "ict": 1.5,
    "catup": 1.5,
    "mopt": 1.5,
    "casa cultura": 2,
    "parque marino": 10,
    "cruz roja": 1,
    "mantenimiento vial": 10,
    "museo maritimo": 2,
    "biblioteca cantonal": 1.5
}


def normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto))

    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    ).lower().strip()


def fecha_valida(fecha, inicio, limite):
    try:
        return (
            date.fromisoformat(inicio)
            <= date.fromisoformat(fecha)
            <= date.fromisoformat(limite)
        )
    except (ValueError, TypeError):
        return False


def validar_beneficiario(beneficiario, tipo, anio, parametros):
    id = str(beneficiario["_id"])

    plan = db.planes_inversion.find_one({
        "beneficiario_id": id,
        "anio": anio
    })

    liquidacion = db.liquidaciones.find_one({
        "beneficiario_id": id,
        "anio": anio - 1
    })

    motivos = []

    if not plan:
        motivos.append("No presento plan de inversion")

    elif not fecha_valida(
        plan.get("fecha_presentacion"),
        parametros["inicio_plan"],
        parametros["limite_plan"]
    ):
        motivos.append("Plan de inversion fuera de plazo")

    if not liquidacion:
        motivos.append("No presento informe de liquidacion")

    elif not fecha_valida(
        liquidacion.get("fecha_presentacion"),
        parametros["inicio_liquidacion"],
        parametros["limite_liquidacion"]
    ):
        motivos.append("Liquidacion fuera de plazo")

    try:
        vencimiento = date.fromisoformat(
            beneficiario["vencimiento"]
        )

        if vencimiento < date(anio, 1, 1):
            motivos.append("Personeria juridica vencida")

    except (ValueError, KeyError):
        motivos.append("Personeria juridica no valida")

    if tipo == "juntas":
        if beneficiario.get("anio_matricula") != anio:
            motivos.append("Matricula del anio incorrecto")

        if int(beneficiario.get("estudiantes", 0)) <= 0:
            motivos.append("Cantidad de estudiantes incorrecta")

    if tipo == "hogares":
        if int(beneficiario.get("poblacion", 0)) <= 0:
            motivos.append("Poblacion incorrecta")

    return plan, motivos


def distribuir_juntas(beneficiarios, monto):
    total = sum(
        int(b["estudiantes"])
        for b in beneficiarios
    )

    if total == 0:
        return []

    return [
        monto * int(b["estudiantes"]) / total
        for b in beneficiarios
    ]


def distribuir_instituciones(beneficiarios, monto):
    asignaciones = [0.0] * len(beneficiarios)

    for categoria, porcentaje in porcentajes_instituciones.items():
        indices = [
            i for i, b in enumerate(beneficiarios)
            if normalizar(b.get("clasificacion", "")) == categoria
        ]

        if indices:
            cantidad = monto * porcentaje / 100

            for i in indices:
                asignaciones[i] += cantidad / len(indices)

    sobrante = monto - sum(asignaciones)

    if beneficiarios:
        adicional = sobrante / len(beneficiarios)

        asignaciones = [
            cantidad + adicional
            for cantidad in asignaciones
        ]

    return asignaciones


def distribuir_hogares(beneficiarios, monto, parametros):
    if not beneficiarios:
        return []

    porcentaje_personas = float(
        parametros.get("porcentaje_personas", 70)
    )

    fondo_personas = monto * porcentaje_personas / 100

    total_personas = sum(
        int(b["poblacion"])
        for b in beneficiarios
    )

    asignaciones = []

    for b in beneficiarios:
        puntos = int(b.get("puntos", 1))
        disponibilidad = int(b.get("disponibilidad", 1))

        porcentaje_puntos = 1 + (puntos - 1) * 0.5

        porcentaje_disponibilidad = (
            1 + (disponibilidad - 1) * 0.5
        )

        por_puntos = monto * porcentaje_puntos / 100

        por_disponibilidad = (
            monto * porcentaje_disponibilidad / 100
        )

        por_personas = (
            fondo_personas
            * int(b["poblacion"])
            / total_personas
        )

        asignaciones.append(
            por_puntos + por_disponibilidad + por_personas
        )

    total_asignado = sum(asignaciones)

    if total_asignado > monto:
        raise ValueError(
            "Los porcentajes de hogares superan su presupuesto"
        )

    sobrante = monto - total_asignado

    return [
        cantidad + sobrante / len(beneficiarios)
        for cantidad in asignaciones
    ]


def calcular_distribucion(anio):
    fondo = db.fondos.find_one({"anio": anio})

    parametros = db.parametros.find_one({
        "anio": anio
    })

    if not fondo:
        raise ValueError(
            "No existen fondos registrados para ese anio"
        )

    if not parametros:
        raise ValueError(
            "No existen parametros para ese anio"
        )

    monto_total = float(fondo["monto"])

    resultados = []
    rechazados = []
    pendientes = []

    tipos = [
        ("juntas", "porcentaje_juntas"),
        ("instituciones", "porcentaje_instituciones"),
        ("hogares", "porcentaje_hogares")
    ]

    for tipo, campo in tipos:
        monto = round(
            monto_total * float(parametros[campo]) / 100,
            2
        )

        beneficiarios = []

        for b in db[tipo].find():
            plan, motivos = validar_beneficiario(
                b, tipo, anio, parametros
            )

            if motivos:
                rechazados.append({
                    "codigo": b["codigo"],
                    "nombre": b["nombre"],
                    "tipo": tipo,
                    "motivo": "; ".join(motivos)
                })

            else:
                b["monto_solicitado"] = float(
                    plan["monto_solicitado"]
                )

                beneficiarios.append(b)

        if not beneficiarios:
            pendientes.append({
                "tipo": tipo,
                "monto": monto
            })

            continue

        if tipo == "juntas":
            asignaciones = distribuir_juntas(
                beneficiarios, monto
            )

        elif tipo == "instituciones":
            asignaciones = distribuir_instituciones(
                beneficiarios, monto
            )

        else:
            asignaciones = distribuir_hogares(
                beneficiarios, monto, parametros
            )

        asignaciones = [
            round(cantidad, 2)
            for cantidad in asignaciones
        ]

        diferencia = round(
            monto - sum(asignaciones), 2
        )

        asignaciones[-1] = round(
            asignaciones[-1] + diferencia, 2
        )

        for b, otorgado in zip(
            beneficiarios, asignaciones
        ):
            resultados.append({
                "beneficiario_id": str(b["_id"]),
                "codigo": b["codigo"],
                "nombre": b["nombre"],
                "tipo": tipo,
                "anio": anio,
                "monto_solicitado": b["monto_solicitado"],
                "monto_otorgado": otorgado
            })

    total_otorgado = round(
        sum(r["monto_otorgado"] for r in resultados),
        2
    )

    documento = {
        "anio": anio,
        "monto_total": monto_total,
        "total_otorgado": total_otorgado,
        "saldo_pendiente": round(
            monto_total - total_otorgado, 2
        ),
        "resultados": resultados,
        "rechazados": rechazados,
        "pendientes": pendientes
    }

    db.distribuciones.replace_one(
        {"anio": anio},
        documento,
        upsert=True
    )

    documento.pop("_id", None)

    return documento