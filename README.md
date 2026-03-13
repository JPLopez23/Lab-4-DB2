# Laboratorio 04 - SQL + NoSQL
**CC3089 Base de Datos 2 | UVG | Semestre I 2026**

## Tecnologías

| Componente | Tecnología |
|---|---|
| BD Relacional | SQLite  |
| BD NoSQL | Archivos JSON  |
| Data Warehouse | SQLite |
| Herramienta ETL | Prefect |
| Lenguaje | Python 3.11 |
| Análisis | pandas + matplotlib |

## Requisitos

- Python 3.11+
- pip

## Ejecución

```bash
cd 

# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Cargar datos en la BD relacional (SQLite)
python scripts/00_load_sql_data.py

# 3. Verificar datos NoSQL (JSON)
python scripts/01_load_mongo_data.py

# 4. Ejercicio 1 - ETL con Prefect
python scripts/exercise1_etl.py
# Con scheduling: python scripts/exercise1_etl.py --schedule

# 5. Ejercicio 2 - Integración con Python
python scripts/exercise2_integration.py

# 6. Ejercicio 3 - Insights
python scripts/exercise3_insights.py
```

Los gráficos se guardan en `output/`.
