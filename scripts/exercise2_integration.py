import os
import json
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, 'db')
SOURCE_DB = os.path.join(DB_DIR, 'lab04_source.db')
WAREHOUSE_DB = os.path.join(DB_DIR, 'lab04_warehouse.db')
MONGO_DIR = os.path.join(BASE_DIR, 'data', 'mongodb')


# ================================================================
# 2.1 - Ingestar datos de la base de datos relacional
# ================================================================
def ingest_sql_data():
    """Extraer y limpiar datos de SQLite."""
    print("\n" + "=" * 60)
    print("2.1 - Ingesta de datos desde SQLite (SQL)")
    print("=" * 60)

    conn = sqlite3.connect(SOURCE_DB)

    # Leer pais_envejecimiento
    df_env = pd.read_sql("SELECT * FROM pais_envejecimiento;", conn)
    print(f"\npais_envejecimiento: {len(df_env)} registros")
    print(f"  Columnas: {list(df_env.columns)}")
    nulls = df_env.isnull().sum()
    for col, count in nulls.items():
        if count > 0:
            print(f"  [LIMPIEZA] {col}: {count} valores nulos ({count/len(df_env)*100:.1f}%)")

    # Limpieza
    df_env['nombre_pais'] = df_env['nombre_pais'].str.strip()
    df_env['tasa_de_envejecimiento'] = pd.to_numeric(df_env['tasa_de_envejecimiento'], errors='coerce')
    df_env['poblacion'] = pd.to_numeric(df_env['poblacion'], errors='coerce')
    print(f"  [LIMPIEZA] Tipos numéricos verificados, espacios eliminados.")

    # Leer pais_poblacion
    df_pob = pd.read_sql("SELECT * FROM pais_poblacion;", conn)
    print(f"\npais_poblacion: {len(df_pob)} registros")
    print(f"  Columnas: {list(df_pob.columns)}")
    df_pob['pais'] = df_pob['pais'].str.strip()
    print(f"  [LIMPIEZA] Campos de texto normalizados.")

    conn.close()
    print(f"\n[OK] Datos SQL extraídos y limpiados.")
    return df_env, df_pob


# ================================================================
# 2.2 - Ingestar datos de la base de datos no relacional
# ================================================================
def ingest_nosql_data():
    """Extraer y limpiar datos de archivos JSON (NoSQL)."""
    print("\n" + "=" * 60)
    print("2.2 - Ingesta de datos desde JSON (NoSQL)")
    print("=" * 60)

    # --- Costos turísticos ---
    print("\ncostos_turisticos:")
    files = [
        'costos_turisticos_africa.json',
        'costos_turisticos_america.json',
        'costos_turisticos_asia.json',
        'costos_turisticos_europa.json',
    ]

    all_docs = []
    for filename in files:
        with open(os.path.join(MONGO_DIR, filename), 'r', encoding='utf-8') as f:
            docs = json.load(f)
        all_docs.extend(docs)
        print(f"  {filename}: {len(docs)} documentos")

    # Aplanar y limpiar
    costos_flat = []
    for doc in all_docs:
        costos = doc.get('costos_diarios_estimados_en_dólares', {})
        flat = {
            'pais': doc.get('país', '').strip(),
            'continente_mongo': doc.get('continente', '').strip(),
            'region_mongo': doc.get('región', '').strip(),
            'capital_mongo': doc.get('capital', '').strip(),
            'poblacion_mongo': doc.get('población'),
            'hospedaje_bajo_usd': costos.get('hospedaje', {}).get('precio_bajo_usd'),
            'hospedaje_promedio_usd': costos.get('hospedaje', {}).get('precio_promedio_usd'),
            'hospedaje_alto_usd': costos.get('hospedaje', {}).get('precio_alto_usd'),
            'comida_bajo_usd': costos.get('comida', {}).get('precio_bajo_usd'),
            'comida_promedio_usd': costos.get('comida', {}).get('precio_promedio_usd'),
            'comida_alto_usd': costos.get('comida', {}).get('precio_alto_usd'),
            'transporte_bajo_usd': costos.get('transporte', {}).get('precio_bajo_usd'),
            'transporte_promedio_usd': costos.get('transporte', {}).get('precio_promedio_usd'),
            'transporte_alto_usd': costos.get('transporte', {}).get('precio_alto_usd'),
            'entretenimiento_bajo_usd': costos.get('entretenimiento', {}).get('precio_bajo_usd'),
            'entretenimiento_promedio_usd': costos.get('entretenimiento', {}).get('precio_promedio_usd'),
            'entretenimiento_alto_usd': costos.get('entretenimiento', {}).get('precio_alto_usd'),
        }
        costos_flat.append(flat)

    df_costos = pd.DataFrame(costos_flat)
    print(f"  [LIMPIEZA] JSON anidado aplanado a {len(df_costos)} registros tabulares.")

    # --- Big Mac ---
    print(f"\nbig_mac_index:")
    with open(os.path.join(MONGO_DIR, 'paises_mundo_big_mac.json'), 'r', encoding='utf-8') as f:
        docs_bm = json.load(f)

    bm_data = [{'pais': d.get('país', '').strip(), 'precio_big_mac_usd': d.get('precio_big_mac_usd')} for d in docs_bm]
    df_bigmac = pd.DataFrame(bm_data)
    df_bigmac['precio_big_mac_usd'] = pd.to_numeric(df_bigmac['precio_big_mac_usd'], errors='coerce')
    print(f"  {len(df_bigmac)} documentos. [LIMPIEZA] Precios convertidos a numérico.")

    print(f"\n[OK] Datos NoSQL extraídos y limpiados.")
    return df_costos, df_bigmac


# ================================================================
# 2.3 - Integrar ambos datos en memoria
# ================================================================
def integrate_in_memory(df_env, df_pob, df_costos, df_bigmac):
    """Integrar datos SQL + NoSQL en memoria con pandas."""
    print("\n" + "=" * 60)
    print("2.3 - Integración de datos en memoria (pandas)")
    print("=" * 60)

    # Paso 1: Merge tablas SQL
    print("\nPaso 1: Merge tablas SQL (envejecimiento + poblacion)...")
    df_sql = pd.merge(df_env, df_pob, left_on='nombre_pais', right_on='pais', how='outer', suffixes=('_env', '_pob'))
    df_sql['nombre_pais_unif'] = df_sql['nombre_pais'].fillna(df_sql['pais'])
    df_sql.drop(columns=['pais'], errors='ignore', inplace=True)
    print(f"  Resultado: {len(df_sql)} registros")

    # Paso 2: Merge con costos NoSQL
    print("Paso 2: Merge con costos turísticos (NoSQL)...")
    df_merged = pd.merge(df_sql, df_costos, left_on='nombre_pais_unif', right_on='pais', how='outer', suffixes=('', '_costos'))
    df_merged['nombre_pais_unif'] = df_merged['nombre_pais_unif'].fillna(df_merged['pais'])
    df_merged.drop(columns=['pais'], errors='ignore', inplace=True)
    print(f"  Resultado: {len(df_merged)} registros")

    # Paso 3: Merge con Big Mac
    print("Paso 3: Merge con índice Big Mac (NoSQL)...")
    df_final = pd.merge(df_merged, df_bigmac, left_on='nombre_pais_unif', right_on='pais', how='outer', suffixes=('', '_bm'))
    df_final['nombre_pais_unif'] = df_final['nombre_pais_unif'].fillna(df_final['pais'])
    df_final.drop(columns=['pais'], errors='ignore', inplace=True)
    print(f"  Resultado: {len(df_final)} registros")

    # Consolidar: helper para buscar columnas con posibles sufijos
    def get_col(df, name, fallbacks=None):
        if name in df.columns:
            s = df[name]
        else:
            s = pd.Series(index=df.index, dtype='object')
        if fallbacks:
            for fb in fallbacks:
                if fb in df.columns:
                    s = s.fillna(df[fb])
        return s

    df_result = pd.DataFrame()
    df_result['nombre_pais'] = df_final['nombre_pais_unif']
    df_result['capital'] = get_col(df_final, 'capital', ['capital_mongo', 'capital_costos'])
    df_result['continente'] = get_col(df_final, 'continente', ['continente_mongo', 'continente_costos', 'continente_env', 'continente_pob'])
    df_result['region'] = get_col(df_final, 'region', ['region_mongo', 'region_costos'])
    df_result['poblacion'] = get_col(df_final, 'poblacion', ['poblacion_mongo', 'poblacion_costos', 'poblacion_env', 'poblacion_pob'])
    df_result['tasa_de_envejecimiento'] = get_col(df_final, 'tasa_de_envejecimiento')

    for col in ['costo_bajo_hospedaje', 'costo_promedio_comida', 'costo_bajo_transporte', 'costo_promedio_entretenimiento']:
        df_result[col + '_sql'] = get_col(df_final, col)

    for col in ['hospedaje_bajo_usd', 'hospedaje_promedio_usd', 'hospedaje_alto_usd',
                'comida_bajo_usd', 'comida_promedio_usd', 'comida_alto_usd',
                'transporte_bajo_usd', 'transporte_promedio_usd', 'transporte_alto_usd',
                'entretenimiento_bajo_usd', 'entretenimiento_promedio_usd', 'entretenimiento_alto_usd']:
        df_result[col] = get_col(df_final, col)

    df_result['precio_big_mac_usd'] = get_col(df_final, 'precio_big_mac_usd')
    df_result['fuente_sql'] = get_col(df_final, 'nombre_pais').notna() | get_col(df_final, 'tasa_de_envejecimiento').notna()
    df_result['fuente_mongo'] = get_col(df_final, 'hospedaje_bajo_usd').notna() | get_col(df_final, 'precio_big_mac_usd').notna()

    # Deduplicar
    df_result = df_result.drop_duplicates(subset='nombre_pais', keep='first')
    df_result = df_result[df_result['nombre_pais'].notna() & (df_result['nombre_pais'] != '')]

    print(f"\n[RESUMEN DE INTEGRACIÓN]")
    print(f"  Total: {len(df_result)} registros integrados")
    print(f"  Ambas fuentes: {(df_result['fuente_sql'] & df_result['fuente_mongo']).sum()}")
    print(f"  Solo SQL: {(df_result['fuente_sql'] & ~df_result['fuente_mongo']).sum()}")
    print(f"  Solo NoSQL: {(~df_result['fuente_sql'] & df_result['fuente_mongo']).sum()}")

    print(f"\n[OK] Integración en memoria completada.")
    return df_result


# ================================================================
# 2.4 - Cargar datos integrados en el Data Warehouse
# ================================================================
def load_to_warehouse(df_result):
    """Cargar DataFrame integrado en SQLite (Data Warehouse)."""
    print("\n" + "=" * 60)
    print("2.4 - Carga al Data Warehouse (SQLite)")
    print("=" * 60)

    conn = sqlite3.connect(WAREHOUSE_DB)

    # Crear tabla
    ddl_path = os.path.join(BASE_DIR, 'sql', '02_warehouse_ddl.sql')
    with open(ddl_path, 'r', encoding='utf-8') as f:
        ddl = f.read()
    ddl = ddl.replace('SERIAL PRIMARY KEY', 'INTEGER PRIMARY KEY AUTOINCREMENT')
    ddl = ddl.replace('NUMERIC(5,2)', 'REAL')
    ddl = ddl.replace('NUMERIC(10,2)', 'REAL')
    ddl = ddl.replace('NUMERIC', 'REAL')
    ddl = ddl.replace('BOOLEAN', 'INTEGER')
    ddl = ddl.replace('TIMESTAMP', 'TEXT')
    ddl = ddl.replace('DEFAULT CURRENT_TIMESTAMP', "DEFAULT (datetime('now'))")
    conn.executescript(ddl)

    # Cargar datos
    conn.execute("DELETE FROM pais_integrado;")

    for _, row in df_result.iterrows():
        vals = {k: (None if pd.isna(v) else v) for k, v in row.to_dict().items()}
        vals['fuente_sql'] = 1 if vals.get('fuente_sql') else 0
        vals['fuente_mongo'] = 1 if vals.get('fuente_mongo') else 0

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
        """, vals)

    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM pais_integrado;").fetchone()[0]
    print(f"  {total} registros cargados en el Data Warehouse.")
    conn.close()

    print(f"\n[OK] Datos cargados exitosamente.")


# ================================================================
# MAIN
# ================================================================
def main():
    print("*" * 60)
    print("EJERCICIO 2: Integración con lenguaje de programación")
    print("Lenguaje: Python | Librerías: sqlite3, json, pandas")
    print("*" * 60)

    df_env, df_pob = ingest_sql_data()
    df_costos, df_bigmac = ingest_nosql_data()
    df_integrated = integrate_in_memory(df_env, df_pob, df_costos, df_bigmac)
    load_to_warehouse(df_integrated)

    print("\n" + "*" * 60)
    print("EJERCICIO 2 COMPLETADO")
    print("*" * 60)
    return df_integrated


if __name__ == '__main__':
    main()
