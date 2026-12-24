-- Question: which constructors (teams) have the most wins and points of all time?
-- A team enters several cars, so races are counted once with DISTINCT.
-- Points are everything the team's drivers scored. Official team totals can be
-- lower because of penalties and older scoring rules (see README).
-- Points are not filtered by "started": a driver can score in the sprint and then miss the race.
SELECT
    c.constructor_name,
    COUNT(DISTINCT CASE WHEN r.started = 1 THEN r.race_id END)            AS races_started,
    COUNT(DISTINCT CASE WHEN r.finish_position = 1 THEN r.race_id END)    AS wins,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN r.finish_position = 1 THEN r.race_id END)
          / COUNT(DISTINCT CASE WHEN r.started = 1 THEN r.race_id END), 1)  AS win_rate_pct,
    ROUND(SUM(r.total_points), 2)                                         AS points
FROM results AS r
JOIN constructors AS c ON c.constructor_id = r.constructor_id
GROUP BY c.constructor_id, c.constructor_name
HAVING races_started > 0   -- leave out entries that never started a race
ORDER BY wins DESC, points DESC;
