-- Question: which drivers have the most wins and points of all time?
-- COUNT(DISTINCT race_id) is used because in the 1950s one driver could appear
-- twice in the same race after swapping cars.
-- Points are not filtered by "started": a driver can score in the sprint and then miss the race.
SELECT
    d.driver_name,
    d.driver_country,
    COUNT(DISTINCT CASE WHEN r.started = 1 THEN r.race_id END)            AS starts,
    COUNT(DISTINCT CASE WHEN r.finish_position = 1  THEN r.race_id END)   AS wins,
    COUNT(DISTINCT CASE WHEN r.finish_position <= 3 THEN r.race_id END)   AS podiums,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN r.finish_position = 1 THEN r.race_id END)
          / COUNT(DISTINCT CASE WHEN r.started = 1 THEN r.race_id END), 1)  AS win_rate_pct,
    ROUND(SUM(r.total_points), 2)                                         AS points
FROM results AS r
JOIN drivers AS d ON d.driver_id = r.driver_id
GROUP BY d.driver_id, d.driver_name, d.driver_country
HAVING starts > 0   -- leave out entries that never started a race
ORDER BY wins DESC, points DESC;
