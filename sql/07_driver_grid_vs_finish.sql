-- Question: which drivers gain the most places between the start and the finish (2014 onwards)?
-- positions_gained = grid position - finishing position, so positive is good.
-- It is empty for retirements and pit-lane starts, which AVG skips.
-- Front-row starters have little room to gain, so read it next to avg_grid.
SELECT
    d.driver_name,
    COUNT(*)                          AS races_compared,
    ROUND(AVG(r.grid_position), 1)    AS avg_grid,
    ROUND(AVG(r.finish_position), 1)  AS avg_finish,
    ROUND(AVG(r.positions_gained), 2) AS avg_positions_gained
FROM results AS r
JOIN races   AS ra ON ra.race_id  = r.race_id
JOIN drivers AS d  ON d.driver_id = r.driver_id
WHERE ra.year >= 2014
  AND r.positions_gained IS NOT NULL
GROUP BY d.driver_id, d.driver_name
HAVING COUNT(*) >= 50                 -- ignore drivers with only a few races
ORDER BY avg_positions_gained DESC;
