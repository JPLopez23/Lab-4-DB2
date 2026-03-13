-- ============================================================
-- DDL: Data Warehouse (SQLite)
-- Lab 04 - SQL + NoSQL | CC3089 Base de Datos 2
-- ============================================================

CREATE TABLE IF NOT EXISTS pais_integrado (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_pais         TEXT NOT NULL,
    capital             TEXT,
    continente          TEXT,
    region              TEXT,
    poblacion           REAL,

    -- Datos de envejecimiento (fuente SQL)
    tasa_de_envejecimiento REAL,

    -- Costos turísticos básicos (fuente SQL)
    costo_bajo_hospedaje_sql           REAL,
    costo_promedio_comida_sql          REAL,
    costo_bajo_transporte_sql          REAL,
    costo_promedio_entretenimiento_sql REAL,

    -- Costos turísticos detallados (fuente NoSQL)
    hospedaje_bajo_usd      REAL,
    hospedaje_promedio_usd  REAL,
    hospedaje_alto_usd      REAL,
    comida_bajo_usd         REAL,
    comida_promedio_usd     REAL,
    comida_alto_usd         REAL,
    transporte_bajo_usd     REAL,
    transporte_promedio_usd REAL,
    transporte_alto_usd     REAL,
    entretenimiento_bajo_usd      REAL,
    entretenimiento_promedio_usd  REAL,
    entretenimiento_alto_usd      REAL,

    -- Big Mac Index (fuente NoSQL)
    precio_big_mac_usd  REAL,

    -- Metadatos ETL
    fuente_sql          INTEGER DEFAULT 0,
    fuente_mongo        INTEGER DEFAULT 0,
    fecha_carga         TEXT DEFAULT (datetime('now')),

    UNIQUE(nombre_pais)
);

CREATE INDEX IF NOT EXISTS idx_pais_continente ON pais_integrado(continente);
CREATE INDEX IF NOT EXISTS idx_pais_region ON pais_integrado(region);
