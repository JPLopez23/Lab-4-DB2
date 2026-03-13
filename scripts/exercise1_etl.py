import os
import sys
import json
import sqlite3
import time
from prefect import flow, task, get_run_logger

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, 'db')
os.makedirs(DB_DIR, exist_ok=True)

SOURCE_DB = os.path.join(DB_DIR, 'lab04_source.db')
WAREHOUSE_DB = os.path.join(DB_DIR, 'lab04_warehouse.db')
MONGO_DIR = os.path.join(BASE_DIR, 'data', 'mongodb')


# ======================== EXTRACT ========================

@task(name="extract_sql_envejecimiento", retries=2, retry_delay_seconds=5)
def extract_sql_envejecimiento():
    """2.1 - Extraer datos de pais_envejecimiento desde SQLite."""
    logger = get_run_logger()
    logger.info("Extrayendo datos de pais_envejecimiento (SQL)...")

    conn = sqlite3.connect(SOURCE_DB)
    conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute("SELECT * FROM pais_envejecimiento;").fetchall()]
    conn.close()

    complete = sum(1 for r in rows if r['capital'] is not None)
    incomplete = sum(1 for r in rows if r['capital'] is None)
    logger.info(f"  Extraídos {len(rows)} registros. Completos: {complete}, Incompletos: {incomplete}")
    logger.info("  LIMPIEZA: Registros incompletos se conservan; se enriquecerán con datos NoSQL.")
    return rows


@task(name="extract_sql_poblacion", retries=2, retry_delay_seconds=5)
def extract_sql_poblacion():
    """2.1 - Extraer datos de pais_poblacion desde SQLite."""
    logger = get_run_logger()
    logger.info("Extrayendo datos de pais_poblacion (SQL)...")

    conn = sqlite3.connect(SOURCE_DB)
    conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute("SELECT * FROM pais_poblacion;").fetchall()]
    conn.close()

    logger.info(f"  Extraídos {len(rows)} registros.")
    return rows


@task(name="extract_nosql_costos", retries=2, retry_delay_seconds=5)
def extract_nosql_costos():
    """2.2 - Extraer datos de costos turísticos desde archivos JSON (NoSQL)."""
    logger = get_run_logger()
    logger.info("Extrayendo costos turísticos (NoSQL - JSON)...")

    files = [
        'costos_turisticos_africa.json',
        'costos_turisticos_america.json',
        'costos_turisticos_asia.json',
        'costos_turisticos_europa.json',
    ]

    all_docs = []
    for filename in files:
        filepath = os.path.join(MONGO_DIR, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            docs = json.load(f)
        all_docs.extend(docs)
        logger.info(f"  {filename}: {len(docs)} documentos")

    # Limpieza: aplanar estructura anidada de JSON
    cleaned = []
    for doc in all_docs:
        if not doc.get('país'):
            continue
        costos = doc.get('costos_diarios_estimados_en_dólares', {})
        if not costos:
            continue
        flat = {
            'pais': doc['país'].strip(),
            'continente': doc.get('continente', '').strip(),
            'region': doc.get('región', '').strip(),
            'capital': doc.get('capital', '').strip(),
            'poblacion': doc.get('población'),
            'hospedaje_bajo': costos.get('hospedaje', {}).get('precio_bajo_usd'),
            'hospedaje_promedio': costos.get('hospedaje', {}).get('precio_promedio_usd'),
            'hospedaje_alto': costos.get('hospedaje', {}).get('precio_alto_usd'),
            'comida_bajo': costos.get('comida', {}).get('precio_bajo_usd'),
            'comida_promedio': costos.get('comida', {}).get('precio_promedio_usd'),
            'comida_alto': costos.get('comida', {}).get('precio_alto_usd'),
            'transporte_bajo': costos.get('transporte', {}).get('precio_bajo_usd'),
            'transporte_promedio': costos.get('transporte', {}).get('precio_promedio_usd'),
            'transporte_alto': costos.get('transporte', {}).get('precio_alto_usd'),
            'entretenimiento_bajo': costos.get('entretenimiento', {}).get('precio_bajo_usd'),
            'entretenimiento_promedio': costos.get('entretenimiento', {}).get('precio_promedio_usd'),
            'entretenimiento_alto': costos.get('entretenimiento', {}).get('precio_alto_usd'),
        }
        cleaned.append(flat)

    logger.info(f"  LIMPIEZA: Estructura JSON anidada aplanada. Total: {len(cleaned)} registros.")
    return cleaned


@task(name="extract_nosql_bigmac", retries=2, retry_delay_seconds=5)
def extract_nosql_bigmac():
    """2.2 - Extraer datos del índice Big Mac desde JSON (NoSQL)."""
    logger = get_run_logger()
    logger.info("Extrayendo índice Big Mac (NoSQL - JSON)...")

    filepath = os.path.join(MONGO_DIR, 'paises_mundo_big_mac.json')
    with open(filepath, 'r', encoding='utf-8') as f:
        docs = json.load(f)

    cleaned = {}
    for doc in docs:
        pais = doc.get('país', '').strip()
        precio = doc.get('precio_big_mac_usd')
        if pais and precio is not None:
            try:
                cleaned[pais] = float(precio)
            except (ValueError, TypeError):
                logger.warning(f"  Precio inválido para {pais}: {precio}")

    logger.info(f"  LIMPIEZA: {len(cleaned)} países con precio Big Mac válido.")
    return cleaned


# ======================== TRANSFORM & INTEGRATE ========================

@task(name="integrate_data")
def integrate_data(envejecimiento, poblacion, costos_nosql, bigmac):
    """2.3 - Integrar ambas fuentes de datos."""
    logger = get_run_logger()
    logger.info("Integrando datos SQL + NoSQL...")

    env_by_name = {r['nombre_pais'].strip(): r for r in envejecimiento}
    pob_by_name = {r['pais'].strip(): r for r in poblacion}
    costos_by_name = {r['pais']: r for r in costos_nosql}

    all_countries = set(env_by_name) | set(pob_by_name) | set(costos_by_name) | set(bigmac)
    logger.info(f"  Países únicos: {len(all_countries)}")

    integrated = []
    for pais in sorted(all_countries):
        env = env_by_name.get(pais, {})
        pob = pob_by_name.get(pais, {})
        cos = costos_by_name.get(pais, {})
        bm = bigmac.get(pais)

        record = {
            'nombre_pais': pais,
            'capital': env.get('capital') or cos.get('capital') or None,
            'continente': env.get('continente') or pob.get('continente') or cos.get('continente') or None,
            'region': env.get('region') or cos.get('region') or None,
            'poblacion': env.get('poblacion') or pob.get('poblacion') or cos.get('poblacion') or None,
            'tasa_de_envejecimiento': env.get('tasa_de_envejecimiento'),
            'costo_bajo_hospedaje_sql': pob.get('costo_bajo_hospedaje'),
            'costo_promedio_comida_sql': pob.get('costo_promedio_comida'),
            'costo_bajo_transporte_sql': pob.get('costo_bajo_transporte'),
            'costo_promedio_entretenimiento_sql': pob.get('costo_promedio_entretenimiento'),
            'hospedaje_bajo_usd': cos.get('hospedaje_bajo'),
            'hospedaje_promedio_usd': cos.get('hospedaje_promedio'),
            'hospedaje_alto_usd': cos.get('hospedaje_alto'),
            'comida_bajo_usd': cos.get('comida_bajo'),
            'comida_promedio_usd': cos.get('comida_promedio'),
            'comida_alto_usd': cos.get('comida_alto'),
            'transporte_bajo_usd': cos.get('transporte_bajo'),
            'transporte_promedio_usd': cos.get('transporte_promedio'),
            'transporte_alto_usd': cos.get('transporte_alto'),
            'entretenimiento_bajo_usd': cos.get('entretenimiento_bajo'),
            'entretenimiento_promedio_usd': cos.get('entretenimiento_promedio'),
            'entretenimiento_alto_usd': cos.get('entretenimiento_alto'),
            'precio_big_mac_usd': bm,
            'fuente_sql': 1 if (env or pob) else 0,
            'fuente_mongo': 1 if (cos or bm is not None) else 0,
        }
        integrated.append(record)

    both = sum(1 for r in integrated if r['fuente_sql'] and r['fuente_mongo'])
    only_sql = sum(1 for r in integrated if r['fuente_sql'] and not r['fuente_mongo'])
    only_nosql = sum(1 for r in integrated if not r['fuente_sql'] and r['fuente_mongo'])
    logger.info(f"  Resultado: {len(integrated)} registros integrados")
    logger.info(f"    Ambas fuentes: {both} | Solo SQL: {only_sql} | Solo NoSQL: {only_nosql}")

    return integrated


# ======================== LOAD ========================

@task(name="load_to_warehouse")
def load_to_warehouse(integrated_data):
    """2.4/2.5 - Cargar datos integrados en el Data Warehouse (SQLite)."""
    logger = get_run_logger()
    logger.info(f"Cargando en Data Warehouse: {WAREHOUSE_DB}")

    conn = sqlite3.connect(WAREHOUSE_DB)

    # Crear tabla
    ddl_path = os.path.join(BASE_DIR, 'sql', '02_warehouse_ddl.sql')
    with open(ddl_path, 'r', encoding='utf-8') as f:
        ddl = f.read()
    # Adaptar DDL de PostgreSQL a SQLite
    ddl = ddl.replace('SERIAL PRIMARY KEY', 'INTEGER PRIMARY KEY AUTOINCREMENT')
    ddl = ddl.replace('NUMERIC(5,2)', 'REAL')
    ddl = ddl.replace('NUMERIC(10,2)', 'REAL')
    ddl = ddl.replace('NUMERIC', 'REAL')
    ddl = ddl.replace('BOOLEAN', 'INTEGER')
    ddl = ddl.replace('TIMESTAMP', 'TEXT')
    ddl = ddl.replace('DEFAULT CURRENT_TIMESTAMP', "DEFAULT (datetime('now'))")
    ddl = ddl.replace('IF NOT EXISTS pais_integrado', 'IF NOT EXISTS pais_integrado')
    conn.executescript(ddl)

    # Limpiar y cargar
    conn.execute("DELETE FROM pais_integrado;")

    for record in integrated_data:
        conn.execute("""
            INSERT INTO pais_integrado (
                nombre_pais, capital, continente, region, poblacion,
                tasa_de_envejecimiento,
                costo_bajo_hospedaje_sql, costo_promedio_comida_sql,
                costo_bajo_transporte_sql, costo_promedio_entretenimiento_sql,
                hospedaje_bajo_usd, hospedaje_promedio_usd, hospedaje_alto_usd,
                comida_bajo_usd, comida_promedio_usd, comida_alto_usd,
                transporte_bajo_usd, transporte_promedio_usd, transporte_alto_usd,
                entretenimiento_bajo_usd, entretenimiento_promedio_usd, entretenimiento_alto_usd,
                precio_big_mac_usd,
                fuente_sql, fuente_mongo, fecha_carga
            ) VALUES (
                :nombre_pais, :capital, :continente, :region, :poblacion,
                :tasa_de_envejecimiento,
                :costo_bajo_hospedaje_sql, :costo_promedio_comida_sql,
                :costo_bajo_transporte_sql, :costo_promedio_entretenimiento_sql,
                :hospedaje_bajo_usd, :hospedaje_promedio_usd, :hospedaje_alto_usd,
                :comida_bajo_usd, :comida_promedio_usd, :comida_alto_usd,
                :transporte_bajo_usd, :transporte_promedio_usd, :transporte_alto_usd,
                :entretenimiento_bajo_usd, :entretenimiento_promedio_usd, :entretenimiento_alto_usd,
                :precio_big_mac_usd,
                :fuente_sql, :fuente_mongo, datetime('now')
            )
        """, record)

    conn.commit()

    total = conn.execute("SELECT COUNT(*) FROM pais_integrado;").fetchone()[0]
    logger.info(f"  {total} registros cargados en el Data Warehouse.")
    conn.close()


# ======================== FLUJO PRINCIPAL ========================

@flow(name="ETL_SQL_NoSQL_Lab04", log_prints=True)
def etl_pipeline():
    """
    Flujo ETL principal que integra datos SQL + NoSQL.
    Orquestado con Prefect.
    """
    logger = get_run_logger()
    logger.info("=" * 60)
    logger.info("INICIO DEL PROCESO ETL - Lab 04")
    logger.info("Herramienta ETL: Prefect")
    logger.info("=" * 60)

    # --- EXTRACT ---
    logger.info("\n--- FASE 1: EXTRACCIÓN (Extract) ---")
    envejecimiento = extract_sql_envejecimiento()
    poblacion = extract_sql_poblacion()
    costos_nosql = extract_nosql_costos()
    bigmac = extract_nosql_bigmac()

    # --- TRANSFORM & INTEGRATE ---
    logger.info("\n--- FASE 2: TRANSFORMACIÓN E INTEGRACIÓN (Transform) ---")
    integrated = integrate_data(envejecimiento, poblacion, costos_nosql, bigmac)

    # --- LOAD ---
    logger.info("\n--- FASE 3: CARGA AL DATA WAREHOUSE (Load) ---")
    load_to_warehouse(integrated)

    logger.info("\n" + "=" * 60)
    logger.info("ETL COMPLETADO EXITOSAMENTE")
    logger.info("=" * 60)

    return integrated


# ======================== SCHEDULING (2.4) ========================

def run_with_schedule():
    """
    2.4 - Ejecutar el ETL periódicamente (cada 5 minutos).
    Prefect permite configurar deployments con cron schedules.
    Aquí se muestra ejecución periódica simple.
    """
    print("=" * 60)
    print("ETL con ejecución programada (cada 5 minutos)")
    print("Herramienta: Prefect | Presione Ctrl+C para detener.")
    print("=" * 60)

    # Primera ejecución inmediata
    etl_pipeline()

    # Ejecuciones subsecuentes
    while True:
        print(f"\nEsperando 5 minutos para la siguiente ejecución...")
        time.sleep(300)
        etl_pipeline()


if __name__ == '__main__':
    if '--schedule' in sys.argv:
        run_with_schedule()
    else:
        etl_pipeline()
