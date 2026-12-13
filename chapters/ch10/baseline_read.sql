SELECT origin,target,CASE WHEN actual IS NULL OR model IS NULL OR last IS NULL
 OR year IS NULL OR budget IS NULL THEN 0 ELSE 1 END AS complete,
 abs(actual-model),abs(actual-last),abs(actual-year),abs(actual-budget)
FROM required LEFT JOIN received USING(origin,target)
WHERE :h=0 OR CAST(substr(target,6,2) AS INTEGER)-CAST(substr(origin,6,2) AS INTEGER)=:h
ORDER BY origin,target
