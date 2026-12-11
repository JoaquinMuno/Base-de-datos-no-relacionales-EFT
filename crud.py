import os
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise ValueError("Falta configurar MONGO_URI")

client = MongoClient(MONGO_URI)
db = client["mercabox"]

clientes = db["clientes"]
productos = db["productos"]

id_prueba = "cli_test_999"
precio_original = 42770

# Por si quedó uno de una prueba anterior
clientes.delete_one({"_id": "CLI-TEST-9999"})
clientes.delete_one({"_id": id_prueba})

# 1. CREAR: Insertar un cliente nuevo en clientes
nuevo_cliente = {
    "_id": id_prueba,
    "nombre": "Cliente Prueba MercaBox",
    "email" : "prueba.mercabox@example.com",
    "region": "Metropolitana",
    "fecha_registro": "2025-05-10",
}
insert_res = clientes.insert_one(nuevo_cliente)
print("1. CREATE -> Cliente insertado con _id:", insert_res.inserted_id)

# 2. LEER: Consultar y mostrar el cliente creado
cliente_leido = clientes.find_one({"_id": id_prueba})
print("2. READ -> Cliente encontrado:", cliente_leido)

# 3. ACTUALIZAR: Modificar el precio de un producto en productos
filtro_producto = {"_id": "prod_1"}
producto_antes = productos.find_one(filtro_producto)

print("3. UPDATE (antes) ->", producto_antes)
update_res = productos.update_one(
    filtro_producto,
    {"$set": {"precio": 49990}},
)
print("   Documentos modificados:", update_res.modified_count)
print("   UPDATE (después) ->", productos.find_one(filtro_producto))

# 4. ELIMINAR: Borrar el cliente creado anteriormente
delete_res = clientes.delete_one({"_id": id_prueba})
print("4. DELETE -> Documentos eliminados:", delete_res.deleted_count)
print("   Verificación tras borrar:", clientes.find_one({"_id": id_prueba}))

# Restaurar precio original exacto del producto
productos.update_one(filtro_producto, {"$set": {"precio": precio_original}})
print("   Precio de prod_1 restaurado a original:", productos.find_one(filtro_producto)["precio"])

client.close()