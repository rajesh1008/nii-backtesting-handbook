WITH ids AS (SELECT entry FROM expected UNION SELECT entry FROM packet),
hits AS (SELECT entry,count(*) AS copies FROM packet GROUP BY entry)
SELECT i.entry, p.seq, p.amount, e.amount AS wanted,
 CASE WHEN e.entry IS NULL THEN 'unexpected'
      WHEN h.copies IS NULL THEN 'missing'
      WHEN h.copies>1 THEN 'duplicate'
      WHEN p.office<>e.office OR p.party<>e.party OR p.role<>e.role OR p.link<>e.link
      THEN 'identity'
      WHEN p.amount<>e.amount THEN 'amount'
      WHEN p.role='service' THEN 'excluded'
      WHEN :basis='branch' AND p.office='Treasury' THEN 'outside'
      WHEN :basis='group' AND p.role='allocation' THEN 'internal'
      ELSE 'included' END AS status
FROM ids i LEFT JOIN packet p USING(entry) LEFT JOIN expected e USING(entry)
LEFT JOIN hits h USING(entry)
ORDER BY i.entry,p.seq
