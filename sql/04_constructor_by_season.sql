-- Question: how did each constructor do in each season, and what share of races did it win?
-- Points are not filtered by "started": a driver can score in the sprint and then miss the race.
SELECT
    ra.year,
    c.constructor_name,
    COUNT(DISTINCT CASE WHEN r.started = 1 THEN r.race_id END)            AS races_started,
    COUNT(DISTINCT CASE WHEN r.finish_position = 1 THEN r.race_id END)    AS wins,
    s.race_count,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN r.finish_position = 1 THEN r.race_id END)
          / s.race_count, 1)                                              AS win_share_pct,
    ROUND(SUM(r.total_points), 2)                                         AS points
FROM results      AS r
JOIN races        AS ra ON ra.race_id       = r.race_id
JOIN seasons      AS s  ON s.year           = ra.year
JOIN constructors AS c  ON c.constructor_id = r.constructor_id
GROUP BY ra.year, c.constructor_id, c.constructor_name, s.race_count
HAVING MAX(r.started) = 1 OR SUM(r.total_points) > 0   -- leave out entries that never took part
ORDER BY ra.year DESC, points DESC, wins DESC, c.constructor_name;
