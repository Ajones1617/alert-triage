-- Questions a team lead might ask of the decision log.
-- Run with: python3 -m sqlite3 results/decisions.db "$(cat report.sql)"

-- Which sources create the most high alerts?
SELECT source,
       COUNT(*) AS alerts,
       SUM(level = 'high') AS high,
       ROUND(100.0 * SUM(level = 'high') / COUNT(*), 1) AS high_percent
FROM decisions
GROUP BY source
ORDER BY high DESC;
