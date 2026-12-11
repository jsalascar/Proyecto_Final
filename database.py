import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

client = MongoClient(
    os.getenv("MONGO_URI"),
    serverSelectionTimeoutMS=5000
)

db = client[os.getenv("MONGO_DB")]

juntas = db["juntas"]
instituciones = db["instituciones"]
hogares = db["hogares"]
parametros = db["parametros"]
fondos = db["fondos"]
planes_inversion = db["planes_inversion"]
liquidaciones = db["liquidaciones"]
distribuciones = db["distribuciones"]

def crear_colecciones():
    colecciones = [
        "juntas",
        "instituciones",
        "hogares",
        "parametros",
        "fondos",
        "planes_inversion",
        "liquidaciones",
        "distribuciones"
    ]

    for nombre in colecciones:
        if nombre not in db.list_collection_names():
            db.create_collection(nombre)

    print("Base de datos y colecciones creadas correctamente")


if __name__ == "__main__":
    crear_colecciones()