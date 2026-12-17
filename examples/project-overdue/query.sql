SELECT COUNT(*) AS overdue_count
FROM project_daily
WHERE snapshot_date = :day
  AND dept_id = :dept
  AND status = 'ACTIVE'
  AND planned_end_date < :day
