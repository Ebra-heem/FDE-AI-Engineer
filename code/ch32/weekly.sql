SELECT date_trunc('week', asked_at)::date AS week,
       count(*) FILTER (WHERE level <> 'down') AS answered_or_declined,
       round(100.0 * count(*) FILTER (WHERE level = 'absent')
             / nullif(count(*) FILTER (WHERE level <> 'down'), 0), 1) AS absent_pct,
       round(100.0 * count(*) FILTER (WHERE level = 'inferred')
             / nullif(count(*) FILTER (WHERE level <> 'down'), 0), 1) AS inferred_pct,
       count(*) FILTER (WHERE level = 'down') AS down
FROM answers
GROUP BY 1
ORDER BY 1;
