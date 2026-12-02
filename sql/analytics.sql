-- 1. Top 10 pharmaceutical companies by number of registered drugs
SELECT
    t.titulaire,
    COUNT(DISTINCT t.cis) AS drug_count
FROM drug_titulaires t
GROUP BY t.titulaire
ORDER BY drug_count DESC
LIMIT 10;

-- 2. Average and max price by pharmaceutical form (forms with >= 20 priced packs)
SELECT
    d.forme_pharmaceutique,
    COUNT(*) AS pack_count,
    ROUND(AVG(p.prix_avec_honoraire), 2) AS avg_price_eur,
    ROUND(MAX(p.prix_avec_honoraire), 2) AS max_price_eur
FROM drugs d
JOIN presentations p ON d.cis = p.cis
WHERE p.prix_avec_honoraire IS NOT NULL
GROUP BY d.forme_pharmaceutique
HAVING COUNT(*) >= 20
ORDER BY avg_price_eur DESC
LIMIT 10;

-- 3. Top 3 most expensive drugs within each pharmaceutical form (window function)
WITH ranked_drugs AS (
    SELECT
        d.forme_pharmaceutique,
        d.denomination,
        p.prix_avec_honoraire,
        DENSE_RANK() OVER (
            PARTITION BY d.forme_pharmaceutique
            ORDER BY p.prix_avec_honoraire DESC
        ) AS price_rank
    FROM drugs d
    JOIN presentations p ON d.cis = p.cis
    WHERE p.prix_avec_honoraire IS NOT NULL
)
SELECT
    forme_pharmaceutique,
    price_rank,
    denomination,
    prix_avec_honoraire
FROM ranked_drugs
WHERE price_rank <= 3
ORDER BY forme_pharmaceutique, price_rank
LIMIT 15;

-- 4. Top 10 most frequent active substances (SA = Substance Active)
SELECT
    c.denomination_substance,
    COUNT(DISTINCT c.cis) AS drug_count
FROM compositions c
WHERE c.nature_composant = 'SA'
GROUP BY c.denomination_substance
ORDER BY drug_count DESC
LIMIT 10;

-- 5. Pipeline observability: recent ETL runs and reject breakdown
SELECT
    r.run_id,
    r.started_at,
    r.status,
    r.rows_read,
    r.rows_loaded,
    r.rows_rejected
FROM etl_runs r
ORDER BY r.run_id DESC
LIMIT 5;