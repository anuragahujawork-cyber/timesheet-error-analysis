-- Q1. Rejection and missing-hours rate by portal
SELECT portal,
       COUNT(*) AS timesheets,
       ROUND(100.0 * SUM(status = 'Rejected') / COUNT(*), 1) AS rejected_pct,
       ROUND(100.0 * SUM(flag_missing_hours) / COUNT(*), 1) AS missing_hours_pct
FROM timesheets
GROUP BY portal
ORDER BY rejected_pct DESC;

-- Q2. Rejection reasons, share of all rejections
SELECT rejection_reason, COUNT(*) AS cnt,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_rejections
FROM timesheets
WHERE status = 'Rejected'
GROUP BY rejection_reason
ORDER BY cnt DESC;

-- Q3. Top 10 workers by total overtime hours (RANK window function)
SELECT * FROM (
  SELECT worker_id, client, SUM(ot_hours) AS total_ot,
         RANK() OVER (ORDER BY SUM(ot_hours) DESC) AS ot_rank
  FROM timesheets
  GROUP BY worker_id, client
)
WHERE ot_rank <= 10;

-- Q4. Week-over-week change in rejections (LAG, CTE)
WITH weekly AS (
  SELECT week_ending, SUM(status = 'Rejected') AS rejected
  FROM timesheets
  GROUP BY week_ending
)
SELECT week_ending, rejected,
       LAG(rejected) OVER (ORDER BY week_ending) AS prev_week,
       rejected - LAG(rejected) OVER (ORDER BY week_ending) AS change
FROM weekly
ORDER BY week_ending
LIMIT 10;

-- Q5. Clients with slower-than-average approval (CTE + subquery)
WITH client_tat AS (
  SELECT client, ROUND(AVG(turnaround_days), 2) AS avg_tat, COUNT(*) AS n
  FROM timesheets
  WHERE turnaround_days IS NOT NULL
  GROUP BY client
)
SELECT client, avg_tat, n
FROM client_tat
WHERE avg_tat > (SELECT AVG(turnaround_days) FROM timesheets)
ORDER BY avg_tat DESC;

-- Q6. Does late submission lead to more rejections?
SELECT CASE WHEN flag_late = 1 THEN 'Late' ELSE 'On time' END AS submission,
       COUNT(*) AS timesheets,
       ROUND(100.0 * SUM(status = 'Rejected') / COUNT(*), 1) AS rejected_pct
FROM timesheets
GROUP BY flag_late;

-- Q7. Monthly billed amount and overtime share
SELECT SUBSTR(week_ending, 1, 7) AS month,
       ROUND(SUM(billed_amount)) AS billed,
       ROUND(100.0 * SUM(ot_hours) / SUM(total_hours), 1) AS ot_share_pct
FROM timesheets
GROUP BY month
ORDER BY month;
