import os
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)
db = client["mercabox"]

pedidos = db["pedidos"]
productos = db["productos"]
clientes = db["clientes"]

# Q1: Filtro y proyección -> pedidos con estado "Completado" de un cliente_id específico,
# mostrando solo fecha y estado (y ocultando _id para que salga limpio)
cliente_objetivo = "cli_27" 
q1_resultado = list(
    pedidos.find(
        {"cliente_id": cliente_objetivo, "estado": "Completado"},
        {"_id": 0, "fecha": 1, "estado": 1},
    )
)
print("=== Q1: Pedidos Completados de un cliente (solo fecha y estado) ===")
for doc in q1_resultado:
    print(doc)

# Q2: $unwind de items para obtener los 5 productos con más unidades vendidas
q2_pipeline = [
    {"$unwind": "$items"},
    {
        "$group": {
            "_id": "$items.producto_id",
            "total_unidades": {"$sum": {"$toDouble": "$items.cantidad"}},
        }
    },
    {"$sort": {"total_unidades": -1}},
    {"$limit": 5},
    {
        "$lookup": {
            "from": "productos",
            "localField": "_id",
            "foreignField": "_id",  
            "as": "producto_info",
        }
    },
    {"$unwind": {"path": "$producto_info", "preserveNullAndEmptyArrays": True}},
    {
        "$project": {
            "_id": 0,
            "producto_id": "$_id",
            "nombre_producto": {"$ifNull": ["$producto_info.nombre", "$producto_info.producto", "Sin nombre"]},
            "total_unidades": 1,
        }
    },
]
print("\n=== Q2: Top 5 productos con más unidades vendidas ===")
for doc in pedidos.aggregate(q2_pipeline):
    print(doc)

# Q3: $group para obtener el total vendido por mes
# Como fecha suele venir como texto (ej. "2025-03-15..."), tomamos los primeros 7 caracteres "AAAA-MM"
# y convertimos precio_unitario a double por si hay valores en texto.
q3_pipeline = [
    {"$unwind": "$items"},
    {
        "$addFields": {
            "mes": {
                "$cond": [
                    {"$eq": [{"$type": "$fecha"}, "date"]},
                    {"$dateToString": {"format": "%Y-%m", "date": "$fecha"}},
                    {"$substrBytes": [{"$toString": "$fecha"}, 0, 7]},
                ]
            },
            "subtotal_item": {
                "$multiply": [
                    {"$toDouble": "$items.cantidad"},
                    {"$toDouble": "$items.precio_unitario"},
                ]
            },
        }
    },
    {
        "$group": {
            "_id": "$mes",
            "total_vendido": {"$sum": "$subtotal_item"},
        }
    },
    {"$sort": {"_id": 1}},
    {"$project": {"_id": 0, "mes": "$_id", "total_vendido": 1}},
]
print("\n=== Q3: Total vendido por mes ===")
for doc in pedidos.aggregate(q3_pipeline):
    print(doc)

# Q4: $lookup entre pedidos y clientes para contar pedidos por región
q4_pipeline = [
    {
        "$lookup": {
            "from": "clientes",
            "localField": "cliente_id",
            "foreignField": "_id",  
            "as": "cliente_info",
        }
    },
    {"$unwind": {"path": "$cliente_info", "preserveNullAndEmptyArrays": True}},
    {
        "$group": {
            "_id": {"$ifNull": ["$cliente_info.region", "Sin región"]},
            "cantidad_pedidos": {"$sum": 1},
        }
    },
    {"$sort": {"cantidad_pedidos": -1}},
    {"$project": {"_id": 0, "region": "$_id", "cantidad_pedidos": 1}},
]
print("\n=== Q4: Cantidad de pedidos por región ===")
for doc in pedidos.aggregate(q4_pipeline):
    print(doc)

client.close()