WITH eligible AS (
 SELECT f.*,r.actual_release,r.control,r.lines,r.known_at AS released,r.status
 FROM forecast f JOIN releases r USING(cohort_id,target_start,target_end)
 WHERE f.forecast_id=:forecast AND f.origin_at<=:cut AND r.known_at<=:cut
 AND ((:purpose='historical' AND r.status='certified')
 OR (:purpose='flash' AND r.status='preliminary')
 OR (:purpose='retrospective' AND r.status IN ('certified','restated')))
 ORDER BY CASE WHEN :purpose='retrospective' THEN r.known_at END DESC,r.known_at ASC LIMIT 1
)
SELECT e.*,j.entry_id,j.period_day,j.amount,j.account,m.bucket
FROM eligible e LEFT JOIN journal j USING(actual_release)
LEFT JOIN mapping m ON m.account=j.account AND m.mapping_version=e.mapping_version
 AND m.valid_from<=j.period_day AND j.period_day<m.valid_to AND m.known_at<=e.origin_at
ORDER BY j.entry_id;
