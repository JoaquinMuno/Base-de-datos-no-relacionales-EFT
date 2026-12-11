# MercaBox — Solución Analítica NoSQL y Dashboard de Ventas (BDY0101)

Solución de datos no relacionales desarrollada para la Evaluación Final Transversal de **Bases de Datos No Relacionales (BDY0101)**. El proyecto implementa almacenamiento operacional y analítico en **MongoDB Atlas**, procesamiento y limpieza de datos en **Python (PyMongo, Pandas)**, una **API REST en Flask** y visualización interactiva en **Atlas Charts**.

---

## Arquitectura del Proyecto

```text
Archivos JSON ──► MongoDB Atlas (mercabox) ──► Python ETL (etl.py) ──► MongoDB Atlas (mercabox_analitica)
                        │                                                        ├──► Atlas Charts (Dashboard)
                        └──► consultas.py / crud.py / agregar_pedidos.py         └──► Flask API (api.py)

Base operativa (mercabox): clientes (200), productos (60) y pedidos (1.525 registros iniciales con ítems anidados).

Base analítica (mercabox_analitica):

pedidos_limpios: 1.500 pedidos únicos sin duplicados, con métricas calculadas a nivel de orden.

detalle_ventas: 2.103 ítems desanidados de pedidos "Completado", enriquecidos con producto, categoría, región normalizada, campaña y mes.

Requisitos e Instalación
Clonar el repositorio:
git clone https://github.com/JoaquinMuno/Base-de-datos-no-relacionales-EFT.git
cd Base-de-datos-no-relacionales-EFT

Crear y activar entorno virtual (opcional recomendado):

python -m venv .venv
# En Windows PowerShell:
.venv\Scripts\Activate.ps1
Instalar dependencias:

pip install pymongo pandas flask python-dotenv

Configurar variables de entorno:
MONGO_URI="mongodb+srv://<usuario>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority"

Ejecución Paso a Paso
Desde la carpeta donde se encuentran los scripts (datos/):Carga inicial de datos operativos (mercabox):
python cargar.py
Consultas diagnósticas Q1–Q4 y operaciones CRUD:
python consultas.py
python crud.py
Ejecución del pipeline ETL (T1 a T6 → mercabox_analitica):
python etl.py

T1: Elimina pedidos duplicados por (cliente_id, fecha) (1.525 → 1.500).T2: Normaliza regiones (strip y title), consolidando 17 representaciones (10 variantes inconsistentes + 7 formas base) en las 7 regiones oficiales.T3: Convierte precio_unitario de texto a numérico (2.601 ítems procesados).T4: Convierte fecha a formato fecha y extrae mes (AAAA-MM).T5: Desanida items de pedidos "Completado" (1.219) y cruza con productos y clientes (2.103 documentos en detalle_ventas).T6: Calcula total, completado, cliente_nuevo y normaliza campana ("Sin campaña").

Levantar la API REST en Flask:
python api.py
Endpoints disponibles en http://127.0.0.1:5000:
[GET /kpis](http://127.0.0.1:5000/kpis) — Indicadores clave (ventas_totales, ticket_promedio, tasa_conversion_pct, pedidos_clientes_nuevos_pct).
[GET /top-productos](http://127.0.0.1:5000/top-productos) — Top 5 productos por monto vendido.

Prueba de actualización incremental :
python agregar_pedidos.py
python etl.py

Resultados Principales (Tras Actualización)Indicador / MétricaMetaResultadoEstadoVentas totales≥ $110.000.000$119.065.900CumpleTicket promedio≥ $100.000$96.880,31Bajo metaTasa de conversión %≥ 80%81,39%CumplePedidos de clientes nuevos %≥ 25%21,72%Bajo meta

