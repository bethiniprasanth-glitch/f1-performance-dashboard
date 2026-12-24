-- Question: how often did each starting position win, season by season? (used by the web page)
SELECT
    ra.year,
    r.grid_position,
    COUNT(*)                                               AS starts,
    SUM(CASE WHEN r.finish_position = 1 THEN 1 ELSE 0 END) AS wins
FROM results AS r
JOIN races   AS ra ON ra.race_id = r.race_id
WHERE r.started = 1
  AND r.shared_car = 0
  AND r.grid_position IS NOT NULL
GROUP BY ra.year, r.grid_position
ORDER BY ra.year, r.grid_position;
