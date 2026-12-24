-- Question: how much does the starting position matter?
-- All starters count here, including those who did not finish.
-- Shared cars are left out because two drivers have one grid slot.
SELECT
    grid_position,
    COUNT(*)                                                              AS starts,
    SUM(CASE WHEN finish_position = 1  THEN 1 ELSE 0 END)                 AS wins,
    ROUND(100.0 * SUM(CASE WHEN finish_position = 1  THEN 1 ELSE 0 END)
          / COUNT(*), 1)                                                  AS win_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN finish_position <= 3 THEN 1 ELSE 0 END)
          / COUNT(*), 1)                                                  AS podium_rate_pct,
    -- AVG ignores empty finishing positions, so this covers classified finishers only.
    ROUND(AVG(finish_position), 1)                                        AS avg_finish_if_classified
FROM results
WHERE started = 1
  AND shared_car = 0
  AND grid_position IS NOT NULL
GROUP BY grid_position
ORDER BY grid_position;
