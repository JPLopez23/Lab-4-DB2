-- ============================================================
-- Script de Queries utilizadas
-- Lab 04 - SQL + NoSQL | CC3089 Base de Datos 2
-- ============================================================

-- ========================
-- QUERIES FUENTE SQL
-- ========================

-- Ver todos los países con datos de envejecimiento
SELECT * FROM pais_envejecimiento ORDER BY tasa_de_envejecimiento DESC;

-- Ver países con datos incompletos (limpieza necesaria)
SELECT id_pais, nombre_pais, tasa_de_envejecimiento
FROM pais_envejecimiento
WHERE capital IS NULL OR continente IS NULL
ORDER BY nombre_pais;

-- Ver todos los países con costos turísticos (tabla poblacion)
SELECT * FROM pais_poblacion ORDER BY costo_bajo_hospedaje ASC;

-- Resumen por continente de la tabla pais_poblacion
SELECT
    continente,
    COUNT(*) AS num_paises,
    AVG(costo_bajo_hospedaje) AS avg_hospedaje,
    AVG(costo_promedio_comida) AS avg_comida,
    AVG(costo_bajo_transporte) AS avg_transporte,
    AVG(costo_promedio_entretenimiento) AS avg_entretenimiento
FROM pais_poblacion
GROUP BY continente
ORDER BY continente;


-- ========================
-- QUERIES DATA WAREHOUSE
-- ========================
-- (ejecutar en la base de datos lab04_warehouse)

-- Ver datos integrados completos
SELECT * FROM pais_integrado ORDER BY nombre_pais;

-- Países con datos de ambas fuentes
SELECT nombre_pais, continente, tasa_de_envejecimiento, precio_big_mac_usd,
       hospedaje_promedio_usd, comida_promedio_usd
FROM pais_integrado
WHERE fuente_sql = TRUE AND fuente_mongo = TRUE
ORDER BY nombre_pais;

-- Resumen de integración por continente
SELECT
    continente,
    COUNT(*) AS total_paises,
    SUM(CASE WHEN fuente_sql AND fuente_mongo THEN 1 ELSE 0 END) AS ambas_fuentes,
    SUM(CASE WHEN fuente_sql AND NOT fuente_mongo THEN 1 ELSE 0 END) AS solo_sql,
    SUM(CASE WHEN NOT fuente_sql AND fuente_mongo THEN 1 ELSE 0 END) AS solo_mongo,
    ROUND(AVG(tasa_de_envejecimiento), 2) AS avg_envejecimiento,
    ROUND(AVG(precio_big_mac_usd), 2) AS avg_big_mac
FROM pais_integrado
GROUP BY continente
ORDER BY continente;

-- Insight 1: Big Mac vs Costo turístico
SELECT
    nombre_pais,
    continente,
    precio_big_mac_usd,
    COALESCE(hospedaje_promedio_usd, 0) +
    COALESCE(comida_promedio_usd, 0) +
    COALESCE(transporte_promedio_usd, 0) +
    COALESCE(entretenimiento_promedio_usd, 0) AS costo_turistico_total
FROM pais_integrado
WHERE precio_big_mac_usd IS NOT NULL
  AND hospedaje_promedio_usd IS NOT NULL
ORDER BY costo_turistico_total DESC;

-- Insight 2: Envejecimiento por continente
SELECT
    continente,
    ROUND(AVG(tasa_de_envejecimiento), 2) AS avg_envejecimiento,
    ROUND(AVG(COALESCE(hospedaje_promedio_usd, 0) +
              COALESCE(comida_promedio_usd, 0) +
              COALESCE(transporte_promedio_usd, 0) +
              COALESCE(entretenimiento_promedio_usd, 0)), 2) AS avg_costo_turistico,
    COUNT(*) AS num_paises
FROM pais_integrado
WHERE tasa_de_envejecimiento IS NOT NULL
  AND continente IS NOT NULL
GROUP BY continente
ORDER BY avg_envejecimiento DESC;

-- Insight 3: Destinos más accesibles
SELECT
    nombre_pais,
    continente,
    COALESCE(hospedaje_bajo_usd, 0) +
    COALESCE(comida_bajo_usd, 0) +
    COALESCE(transporte_bajo_usd, 0) +
    COALESCE(entretenimiento_bajo_usd, 0) AS presupuesto_minimo_diario,
    COALESCE(hospedaje_alto_usd, 0) +
    COALESCE(comida_alto_usd, 0) +
    COALESCE(transporte_alto_usd, 0) +
    COALESCE(entretenimiento_alto_usd, 0) AS presupuesto_alto_diario
FROM pais_integrado
WHERE hospedaje_bajo_usd IS NOT NULL
ORDER BY presupuesto_minimo_diario ASC
LIMIT 20;
