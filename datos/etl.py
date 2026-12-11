import os
import pandas as pd
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise ValueError("Falta configurar MONGO_URI en la terminal o en .env")

client = MongoClient(MONGO_URI)
db_origen = client["mercabox"]
db_destino = client["mercabox_analitica"]

# 1. Leer colecciones desde mercabox
df_pedidos = pd.DataFrame(list(db_origen["pedidos"].find()))
df_clientes = pd.DataFrame(list(db_origen["clientes"].find()))
df_productos = pd.DataFrame(list(db_origen["productos"].find()))

print(
    f"Lectura inicial -> pedidos: {len(df_pedidos)} | "
    f"clientes: {len(df_clientes)} | productos: {len(df_productos)}"
)

# T4 (fecha y mes): Convertir fecha de pedido a tipo fecha y extraer mes AAAA-MM
df_pedidos["fecha_dt"] = pd.to_datetime(df_pedidos["fecha"], errors="coerce")
df_pedidos["mes"] = df_pedidos["fecha_dt"].dt.strftime("%Y-%m")

# T1: Eliminar pedidos duplicados (mismo cliente_id y misma fecha, conservando uno)
pedidos_antes_t1 = len(df_pedidos)
df_pedidos = df_pedidos.drop_duplicates(
    subset=["cliente_id", "fecha_dt"], keep="first"
).copy()
print(f"T1 (sin duplicados por cliente_id y fecha): {pedidos_antes_t1} -> {len(df_pedidos)}")

# T2: Normalizar región (sin espacios sobrantes y mayúscula inicial en cada palabra)
col_region = "region" if "region" in df_clientes.columns else "región"
df_clientes["region_limpia"] = (
    df_clientes[col_region]
    .astype(str)
    .str.strip()
    .str.title()
)
regiones_unicas = sorted(df_clientes["region_limpia"].dropna().unique().tolist())
print(f"T2 (regiones normalizadas - total {len(regiones_unicas)}): {regiones_unicas}")

# Detectar nombre y fecha de registro en clientes para cliente_nuevo (1 si se registró en 2025, si no 0)
col_cliente_nombre = "nombre" if "nombre" in df_clientes.columns else "cliente_nombre"
col_fecha_reg = next(
    (c for c in ["fecha_registro", "fechaRegistro", "created_at", "registro"] if c in df_clientes.columns),
    None,
)

if col_fecha_reg:
    anio_registro = pd.to_datetime(df_clientes[col_fecha_reg], errors="coerce").dt.year
    df_clientes["cliente_nuevo"] = (anio_registro == 2025).astype(int)
else:
    df_clientes["cliente_nuevo"] = 0

clientes_limpios = pd.DataFrame({
    "cliente_id": df_clientes["_id"],
    "cliente_nombre": df_clientes[col_cliente_nombre],
    "region": df_clientes["region_limpia"],
    "cliente_nuevo": df_clientes["cliente_nuevo"],
})

# Cruzar pedidos sin duplicados con clientes
pedidos_enriquecidos = df_pedidos.merge(clientes_limpios, on="cliente_id", how="left")

# Campaña: "Sin campaña" si no tiene
if "campana" in pedidos_enriquecidos.columns:
    campana_txt = pedidos_enriquecidos["campana"].fillna("Sin campaña").astype(str).str.strip()
    campana_txt = campana_txt.where(
        ~campana_txt.isin(["", "None", "nan", "NaN", "null"]),
        "Sin campaña",
    )
    pedidos_enriquecidos["campana_limpia"] = campana_txt
else:
    pedidos_enriquecidos["campana_limpia"] = "Sin campaña"

# T3 y T6: Convertir precio_unitario/cantidad a número y calcular métricas del pedido
pedidos_enriquecidos["completado"] = (pedidos_enriquecidos["estado"] == "Completado").astype(int)

totales_pedido = []
items_convertidos_t3 = 0
for items in pedidos_enriquecidos["items"]:
    if not isinstance(items, list):
        totales_pedido.append(0.0)
        continue
    suma_pedido = 0.0
    for item in items:
        items_convertidos_t3 += 1
        cant = pd.to_numeric(item.get("cantidad", 0), errors="coerce")
        precio = pd.to_numeric(item.get("precio_unitario", 0), errors="coerce")
        cant_val = float(cant) if pd.notna(cant) else 0.0
        precio_val = float(precio) if pd.notna(precio) else 0.0
        suma_pedido += cant_val * precio_val
    totales_pedido.append(round(suma_pedido, 2))

pedidos_enriquecidos["total"] = totales_pedido
print(f"T3 & T6 (ítems procesados con conversión numérica y total calculado): {items_convertidos_t3}")

# Armar colección pedidos_limpios (un documento por pedido sin duplicados)
pedidos_limpios_df = pd.DataFrame({
    "pedido_id": pedidos_enriquecidos["_id"],
    "cliente_id": pedidos_enriquecidos["cliente_id"],
    "cliente_nombre": pedidos_enriquecidos["cliente_nombre"],
    "region": pedidos_enriquecidos["region"],
    "fecha": pedidos_enriquecidos["fecha_dt"],
    "mes": pedidos_enriquecidos["mes"],
    "estado": pedidos_enriquecidos["estado"],
    "campana": pedidos_enriquecidos["campana_limpia"],
    "total": pedidos_enriquecidos["total"],
    "completado": pedidos_enriquecidos["completado"],
    "cliente_nuevo": pedidos_enriquecidos["cliente_nuevo"],
})

# T5: Desanidar items de pedidos "Completado" y cruzar con productos
pedidos_completados = pedidos_enriquecidos[pedidos_enriquecidos["estado"] == "Completado"].copy()
print(f"T5 (pedidos 'Completado' a desanidar): {len(pedidos_completados)}")

exploded_df = pedidos_completados.explode("items").dropna(subset=["items"]).copy()
items_df = pd.json_normalize(exploded_df["items"])
items_df.index = exploded_df.index

# T3 en detalle: asegurar tipos numéricos
items_df["cantidad"] = pd.to_numeric(items_df["cantidad"], errors="coerce").fillna(0)
items_df["precio_unitario"] = pd.to_numeric(items_df["precio_unitario"], errors="coerce").fillna(0.0)

detalle_base = pd.concat(
    [
        exploded_df[["_id", "mes", "region", "campana_limpia"]].rename(
            columns={"_id": "pedido_id", "campana_limpia": "campana"}
        ),
        items_df[["producto_id", "cantidad", "precio_unitario"]],
    ],
    axis=1,
)

col_prod_nombre = "nombre" if "nombre" in df_productos.columns else "producto"
productos_limpios = df_productos[["_id", col_prod_nombre, "categoria"]].rename(
    columns={"_id": "producto_id", col_prod_nombre: "producto"}
)

detalle_merged = detalle_base.merge(productos_limpios, on="producto_id", how="left")
detalle_merged["monto"] = (detalle_merged["cantidad"] * detalle_merged["precio_unitario"]).round(2)

detalle_ventas_df = detalle_merged[[
    "pedido_id",
    "mes",
    "region",
    "campana",
    "producto",
    "categoria",
    "cantidad",
    "precio_unitario",
    "monto",
]].copy()

# Reemplazar colecciones en mercabox_analitica para evitar duplicados al re-ejecutar
db_destino["pedidos_limpios"].drop()
db_destino["detalle_ventas"].drop()

if len(pedidos_limpios_df) > 0:
    db_destino["pedidos_limpios"].insert_many(pedidos_limpios_df.to_dict(orient="records"))

if len(detalle_ventas_df) > 0:
    db_destino["detalle_ventas"].insert_many(detalle_ventas_df.to_dict(orient="records"))

print(
    f"Resultado final en mercabox_analitica -> "
    f"pedidos_limpios: {len(pedidos_limpios_df)} docs | "
    f"detalle_ventas: {len(detalle_ventas_df)} docs"
)

client.close()