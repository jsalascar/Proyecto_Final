from flask import Flask, jsonify, request
from flask_cors import CORS
from database import client, db
from bson import ObjectId
from bson.errors import InvalidId
from excel_utils import leer_plan, leer_liquidacion
from datetime import date
from distribucion import calcular_distribucion

app = Flask(__name__)
CORS(app)

colecciones = [
    "juntas",
    "instituciones",
    "hogares",
    "parametros",
    "fondos",
    "planes_inversion",
    "liquidaciones"
]


@app.route("/", methods=["GET"])
def inicio():
    return jsonify({
        "mensaje": "API Sistema Ley Caldera funcionando"
    })


@app.route("/prueba-db", methods=["GET"])
def prueba_db():
    try:
        client.admin.command("ping")
        return jsonify({
            "mensaje": "Conexion exitosa",
            "base_datos": db.name
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/<coleccion>", methods=["GET"])
def consultar(coleccion):
    if coleccion not in colecciones:
        return jsonify({"error": "Coleccion no valida"}), 404

    datos = list(db[coleccion].find())

    for dato in datos:
        dato["_id"] = str(dato["_id"])

    return jsonify(datos)


@app.route("/<coleccion>", methods=["POST"])
def registrar(coleccion):
    if coleccion not in colecciones:
        return jsonify({"error": "Coleccion no valida"}), 404

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict) or not datos.get("nombre"):
        return jsonify({"error": "Datos incompletos"}), 400

    datos.pop("_id", None)

    resultado = db[coleccion].insert_one(datos)

    return jsonify({
        "mensaje": "Registro guardado correctamente",
        "id": str(resultado.inserted_id)
    }), 201


@app.route("/<coleccion>/<id>", methods=["PUT"])
def modificar(coleccion, id):
    if coleccion not in colecciones:
        return jsonify({"error": "Coleccion no valida"}), 404

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict) or not datos.get("nombre"):
        return jsonify({"error": "Datos incompletos"}), 400

    datos.pop("_id", None)

    try:
        resultado = db[coleccion].update_one(
            {"_id": ObjectId(id)},
            {"$set": datos}
        )
    except InvalidId:
        return jsonify({"error": "ID no valido"}), 400

    if resultado.matched_count == 0:
        return jsonify({"error": "Registro no encontrado"}), 404

    return jsonify({
        "mensaje": "Registro actualizado correctamente"
    })


@app.route("/<coleccion>/<id>", methods=["DELETE"])
def eliminar(coleccion, id):
    if coleccion not in colecciones:
        return jsonify({"error": "Coleccion no valida"}), 404

    try:
        resultado = db[coleccion].delete_one({
            "_id": ObjectId(id)
        })
    except InvalidId:
        return jsonify({"error": "ID no valido"}), 400

    if resultado.deleted_count == 0:
        return jsonify({"error": "Registro no encontrado"}), 404

    return jsonify({
        "mensaje": "Registro eliminado correctamente"
    })

def buscar_beneficiario(codigo):
    for tipo in ["juntas", "instituciones", "hogares"]:
        beneficiario = db[tipo].find_one({
            "codigo": codigo
        })

        if beneficiario:
            return tipo, beneficiario

    return None, None


def cargar_documento(lector, coleccion):
    try:
        archivo = request.files.get("archivo")
        fecha = request.form.get("fecha_presentacion", "")

        if not archivo:
            raise ValueError("Seleccione un archivo Excel")

        if not archivo.filename.lower().endswith(".xlsx"):
            raise ValueError("El archivo debe ser XLSX")

        date.fromisoformat(fecha)

        datos = lector(archivo.stream)

        tipo, beneficiario = buscar_beneficiario(
            datos["codigo"]
        )

        if not beneficiario:
            raise ValueError(
                "El beneficiario no esta registrado: "
                + datos["codigo"]
            )

        datos["tipo"] = tipo
        datos["beneficiario_id"] = str(beneficiario["_id"])
        datos["nombre"] = beneficiario["nombre"]
        datos["fecha_presentacion"] = fecha
        datos["archivo"] = archivo.filename

        existente = db[coleccion].find_one({
            "beneficiario_id": datos["beneficiario_id"],
            "anio": datos["anio"]
        })

        if existente:
            raise ValueError(
                "Ya existe un documento para ese beneficiario y anio"
            )

        resultado = db[coleccion].insert_one(datos)

        datos["_id"] = str(resultado.inserted_id)

        return jsonify({
            "mensaje": "Documento cargado correctamente",
            "datos": datos
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/cargar-plan", methods=["POST"])
def cargar_plan():
    return cargar_documento(
        leer_plan,
        "planes_inversion"
    )


@app.route("/cargar-liquidacion", methods=["POST"])
def cargar_liquidacion():
    return cargar_documento(
        leer_liquidacion,
        "liquidaciones"
    )

@app.route("/distribuir/<int:anio>", methods=["POST"])
def distribuir(anio):
    try:
        resultado = calcular_distribucion(anio)

        return jsonify(resultado)

    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/distribucion/<int:anio>", methods=["GET"])
def consultar_distribucion(anio):
    documento = db.distribuciones.find_one(
        {"anio": anio},
        {"_id": 0}
    )

    if not documento:
        return jsonify({
            "error": "No existe distribucion para ese anio"
        }), 404

    return jsonify(documento)


@app.route("/rechazados/<int:anio>", methods=["GET"])
def consultar_rechazados(anio):
    documento = db.distribuciones.find_one(
        {"anio": anio}
    )

    if not documento:
        return jsonify({
            "error": "Primero realice la distribucion"
        }), 404

    return jsonify(documento["rechazados"])


@app.route("/consulta-liquidaciones/<int:anio>", methods=["GET"])
def consulta_liquidaciones(anio):
    resultados = []

    for liquidacion in db.liquidaciones.find({"anio": anio}):
        plan = db.planes_inversion.find_one({
            "beneficiario_id": liquidacion["beneficiario_id"],
            "anio": anio
        })

        solicitado = 0

        if plan:
            solicitado = plan["monto_solicitado"]

        otorgado = liquidacion["monto_asignado"]

        distribucion = db.distribuciones.find_one({
            "anio": anio
        })

        if distribucion:
            for registro in distribucion["resultados"]:
                if registro["beneficiario_id"] == liquidacion["beneficiario_id"]:
                    otorgado = registro["monto_otorgado"]
                    break

        aplicado = liquidacion["monto_aplicado"]

        resultados.append({
            "tipo": liquidacion["tipo"],
            "nombre": liquidacion["nombre"],
            "solicitado": solicitado,
            "otorgado": otorgado,
            "aplicado": aplicado,
            "sin_usar": round(otorgado - aplicado, 2)
        })

    return jsonify(resultados)

if __name__ == "__main__":
    app.run(port=5000, debug=True)