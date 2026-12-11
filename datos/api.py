import os
from flask import Flask, jsonify
from pymongo import MongoClient

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise ValueError("Falta configurar MONGO_URI en la terminal o en .env")

client = MongoClient(MONGO_URI)
db_analitica = client["mercabox_analitica"]


@app.route("/", methods=["GET"])
def index():
    return jsonify(
        {
            "mensaje": "API MercaBox operativa",
            "endpoints_disponibles": ["/kpis", "/top-productos"],
        }
    )


@app.route("/kpis", methods=["GET"])
def get_kpis():
    pedidos_limpios = db_analitica["pedidos_limpios"]

    # Ventas totales y ticket promedio: pedidos con estado "Completado"
    res_completados = list(
        pedidos_limpios.aggregate(
            [
                {"$match": {"estado": "Completado"}},
                {
                    "$group": {
                        "_id": None,
                        "ventas_totales": {"$sum": {"$toDouble": "$total"}},
                        "ticket_promedio": {"$avg": {"$toDouble": "$total"}},
                    }
                },
            ]
        )
    )

    # Tasa de conversión % y pedidos de clientes nuevos % sobre pedidos_limpios
    res_tasas = list(
        pedidos_limpios.aggregate(
            [
                {
                    "$group": {
                        "_id": None,
                        "tasa_conversion_pct": {
                            "$avg": {"$multiply": [{"$toDouble": "$completado"}, 100]}
                        },
                        "pedidos_clientes_nuevos_pct": {
                            "$avg": {"$multiply": [{"$toDouble": "$cliente_nuevo"}, 100]}
                        },
                    }
                }
            ]
        )
    )

    ventas_totales = res_completados[0]["ventas_totales"] if res_completados else 0
    ticket_promedio = res_completados[0]["ticket_promedio"] if res_completados else 0
    tasa_conversion = res_tasas[0]["tasa_conversion_pct"] if res_tasas else 0
    clientes_nuevos = res_tasas[0]["pedidos_clientes_nuevos_pct"] if res_tasas else 0

    return jsonify(
        {
            "ventas_totales": round(ventas_totales, 2),
            "ticket_promedio": round(ticket_promedio, 2),
            "tasa_conversion_pct": round(tasa_conversion, 2),
            "pedidos_clientes_nuevos_pct": round(clientes_nuevos, 2),
        }
    )


@app.route("/top-productos", methods=["GET"])
def get_top_productos():
    detalle_ventas = db_analitica["detalle_ventas"]

    pipeline = [
        {
            "$group": {
                "_id": "$producto",
                "monto_total": {"$sum": {"$toDouble": "$monto"}},
                "unidades_vendidas": {"$sum": {"$toDouble": "$cantidad"}},
            }
        },
        {"$sort": {"monto_total": -1}},
        {"$limit": 5},
        {
            "$project": {
                "_id": 0,
                "producto": "$_id",
                "monto_total": {"$round": ["$monto_total", 2]},
                "unidades_vendidas": 1,
            }
        },
    ]

    top_5 = list(detalle_ventas.aggregate(pipeline))
    return jsonify({"top_productos": top_5})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)