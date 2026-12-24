-- Question: how has Formula 1 changed from season to season?
-- Each winners row is one winning entry, so different winners show how open a season was.
WITH winners AS (
    SELECT ra.year, r.race_id, r.driver_id, r.constructor_id, r.grid_position
    FROM results AS r
    JOIN races   AS ra ON ra.race_id = r.race_id
    WHERE r.finish_position = 1
)
SELECT
    s.year,
    s.race_count,
    COUNT(DISTINCT w.driver_id)                                           AS different_winning_drivers,
    COUNT(DISTINCT w.constructor_id)                                      AS different_winning_constructors,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN w.grid_position = 1 THEN w.race_id END)
          / s.race_count, 1)                                              AS wins_from_first_on_grid_pct,
    s.driver_champion,
    s.constructor_champion
FROM seasons AS s
JOIN winners AS w ON w.year = s.year
GROUP BY s.year, s.race_count, s.driver_champion, s.constructor_champion
ORDER BY s.year;
