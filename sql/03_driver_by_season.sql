-- Question: how did each driver do in each season, and where did they rank?
-- Step 1 (the CTE) adds up each driver's season. Step 2 ranks drivers within the year.
-- Points are not filtered by "started": a driver can score in the sprint and then miss the race.
WITH season_totals AS (
    SELECT
        ra.year,
        d.driver_name,
        COUNT(DISTINCT CASE WHEN r.started = 1 THEN r.race_id END)         AS starts,
        COUNT(DISTINCT CASE WHEN r.finish_position = 1 THEN r.race_id END) AS wins,
        COUNT(DISTINCT CASE WHEN r.finish_position <= 3 THEN r.race_id END) AS podiums,
        GROUP_CONCAT(DISTINCT c.constructor_name)                          AS teams,
        ROUND(SUM(r.total_points), 2)                                      AS points
    FROM results AS r
    JOIN races   AS ra ON ra.race_id  = r.race_id
    JOIN drivers AS d  ON d.driver_id = r.driver_id
    JOIN constructors AS c ON c.constructor_id = r.constructor_id
    GROUP BY ra.year, d.driver_id, d.driver_name
    HAVING MAX(r.started) = 1 OR SUM(r.total_points) > 0   -- leave out entries that never took part
)
SELECT
    year,
    driver_name,
    starts,
    teams,
    wins,
    podiums,
    points,
    RANK() OVER (PARTITION BY year ORDER BY points DESC) AS points_rank
FROM season_totals
ORDER BY year DESC, points_rank, wins DESC, driver_name;
