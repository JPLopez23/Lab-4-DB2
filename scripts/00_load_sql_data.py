import os
import csv
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, 'db')
os.makedirs(DB_DIR, exist_ok=True)

SOURCE_DB = os.path.join(DB_DIR, 'lab04_source.db')


def get_connection():
    conn = sqlite3.connect(SOURCE_DB)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables(conn):
    """Ejecutar DDL para crear tablas fuente."""
    ddl_path = os.path.join(BASE_DIR, 'sql', '01_source_ddl.sql')
    with open(ddl_path, 'r', encoding='utf-8') as f:
        ddl = f.read()
    conn.executescript(ddl)
    print("[OK] Tablas fuente creadas en SQLite.")


def load_pais_envejecimiento(conn):
    """Cargar pais_envejecimiento.csv con limpieza de datos."""
    csv_path = os.path.join(BASE_DIR, 'data', 'sql', 'pais_envejecimiento.csv')
    inserted = 0
    datos_incompletos = 0

    conn.execute("DELETE FROM pais_envejecimiento;")

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Limpieza: convertir campos vacíos a None
            id_pais = int(row['id_pais']) if row['id_pais'].strip() else None
            nombre_pais = row['nombre_pais'].strip() if row['nombre_pais'].strip() else None
            capital = row['capital'].strip() if row['capital'].strip() else None
            continente = row['continente'].strip() if row['continente'].strip() else None
            region = row['region'].strip() if row['region'].strip() else None
            poblacion = float(row['poblacion']) if row['poblacion'].strip() else None
            tasa = float(row['tasa_de_envejecimiento']) if row['tasa_de_envejecimiento'].strip() else None

            if not nombre_pais:
                continue

            if capital is None:
                datos_incompletos += 1

            conn.execute("""
                INSERT OR REPLACE INTO pais_envejecimiento
                (id_pais, nombre_pais, capital, continente, region, poblacion, tasa_de_envejecimiento)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (id_pais, nombre_pais, capital, continente, region, poblacion, tasa))
            inserted += 1

    conn.commit()
    print(f"[OK] pais_envejecimiento: {inserted} registros insertados.")
    print(f"     LIMPIEZA: {datos_incompletos} registros con campos vacíos (capital, continente, region, poblacion).")
    print(f"     Estos datos se conservan y se enriquecerán con datos de la fuente NoSQL.")


def load_pais_poblacion(conn):
    """Cargar pais_poblacion.csv con limpieza de datos."""
    csv_path = os.path.join(BASE_DIR, 'data', 'sql', 'pais_poblacion.csv')
    inserted = 0

    conn.execute("DELETE FROM pais_poblacion;")

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            _id = row['_id'].strip()
            continente = row['continente'].strip() if row['continente'].strip() else None
            pais = row['pais'].strip() if row['pais'].strip() else None
            poblacion = float(row['poblacion']) if row['poblacion'].strip() else None
            hospedaje = float(row['costo_bajo_hospedaje']) if row['costo_bajo_hospedaje'].strip() else None
            comida = float(row['costo_promedio_comida']) if row['costo_promedio_comida'].strip() else None
            transporte = float(row['costo_bajo_transporte']) if row['costo_bajo_transporte'].strip() else None
            entretenimiento = float(row['costo_promedio_entretenimiento']) if row['costo_promedio_entretenimiento'].strip() else None

            conn.execute("""
                INSERT OR REPLACE INTO pais_poblacion
                (_id, continente, pais, poblacion, costo_bajo_hospedaje,
                 costo_promedio_comida, costo_bajo_transporte, costo_promedio_entretenimiento)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (_id, continente, pais, poblacion, hospedaje, comida, transporte, entretenimiento))
            inserted += 1

    conn.commit()
    print(f"[OK] pais_poblacion: {inserted} registros insertados.")


def main():
    print("=" * 60)
    print("Cargando datos CSV en SQLite (base de datos relacional)...")
    print(f"Base de datos: {SOURCE_DB}")
    print("=" * 60)

    conn = get_connection()
    try:
        create_tables(conn)
        load_pais_envejecimiento(conn)
        load_pais_poblacion(conn)

        # Verificación
        row1 = conn.execute("SELECT COUNT(*) as c FROM pais_envejecimiento;").fetchone()
        row2 = conn.execute("SELECT COUNT(*) as c FROM pais_envejecimiento WHERE capital IS NULL;").fetchone()
        row3 = conn.execute("SELECT COUNT(*) as c FROM pais_poblacion;").fetchone()
        print(f"\n[VERIFICACIÓN]")
        print(f"  pais_envejecimiento: {row1['c']} registros ({row2['c']} con datos incompletos)")
        print(f"  pais_poblacion: {row3['c']} registros")
    finally:
        conn.close()

    print("\n[COMPLETADO] Datos SQL cargados exitosamente.")


if __name__ == '__main__':
    main()
