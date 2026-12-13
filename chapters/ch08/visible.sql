WITH received AS (
 SELECT ref, min(arrived) AS first_copy
 FROM receipt WHERE arrived<=:when AND result IN ('stored','copy')
 GROUP BY ref
), contested AS (
 SELECT DISTINCT ref FROM receipt WHERE arrived<=:when AND result='conflict'
)
SELECT i.ref, i.origin, i.target, i.h, i.purpose, i.parent, r.first_copy,
       sum(p.signed) AS net, count(p.product) AS parts, c.ref IS NOT NULL AS disputed
FROM issue i JOIN received r ON i.ref=r.ref
LEFT JOIN piece p ON p.ref=i.ref
LEFT JOIN contested c ON c.ref=i.ref
WHERE i.target=:target
GROUP BY i.ref ORDER BY i.origin,i.ref
