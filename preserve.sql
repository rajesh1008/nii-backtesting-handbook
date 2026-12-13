SELECT j.line,j.role,j.amount,m.ref,m.product
FROM item AS j
LEFT JOIN rule AS m
 ON m.entity=j.entity AND m.account=j.account
 AND m.starts<=j.earned AND j.earned<m.stops
 AND m.received<=:cut
 AND NOT EXISTS (SELECT 1 FROM retirement AS t
                 WHERE t.ref=m.ref AND t.retired<=:cut)
ORDER BY j.line,m.ref;
