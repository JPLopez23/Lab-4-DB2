-- ============================================================
-- DDL: Base de datos fuente (relacional - SQLite)
-- Lab 04 - SQL + NoSQL | CC3089 Base de Datos 2
-- ============================================================

-- Tabla: pais_envejecimiento
CREATE TABLE IF NOT EXISTS pais_envejecimiento (
    id_pais         INTEGER PRIMARY KEY,
    nombre_pais     TEXT NOT NULL,
    capital         TEXT,
    continente      TEXT,
    region          TEXT,
    poblacion       REAL,
    tasa_de_envejecimiento REAL
);

-- Tabla: pais_poblacion
CREATE TABLE IF NOT EXISTS pais_poblacion (
    _id             TEXT PRIMARY KEY,
    continente      TEXT,
    pais            TEXT NOT NULL,
    poblacion       REAL,
    costo_bajo_hospedaje           REAL,
    costo_promedio_comida          REAL,
    costo_bajo_transporte          REAL,
    costo_promedio_entretenimiento REAL
);
